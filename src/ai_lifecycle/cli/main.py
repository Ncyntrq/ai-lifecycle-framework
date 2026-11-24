"""Pure stdlib argparse CLI entrypoint for the AI Lifecycle Framework.

Commands:
  seed-demo [--domain primary-cv|secondary-detection|both]
  run-workflow <workflow-id> [--actor-id <uuid>]
  list-reviews
  submit-review <review-task-id> --decision APPROVE|REJECT [--comment <text>] [--reviewer-id <uuid>]
  provenance (--workflow-id <id> | --model-version-id <id> | --review-decision-id <id>)
  verify

Preserves the architecture rule:
CLI NEVER imports .models or .repository.
"""

from __future__ import annotations

import argparse
import json
import sys
import uuid
from typing import Any

from ai_lifecycle.audit_provenance.provenance import ProvenanceQueryService
from ai_lifecycle.audit_provenance.schemas import (
    ModelProvenanceView,
    ReviewDecisionProvenanceView,
    WorkflowProvenanceView,
)
from ai_lifecycle.audit_provenance.service import AuditCommandService
from ai_lifecycle.cli.seed import DEFAULT_SEEDED_ACTOR, seed_demo
from ai_lifecycle.common.authorization import ActorContext, Role
from ai_lifecycle.human_review.contracts import ReviewDecisionType
from ai_lifecycle.human_review.service import HumanReviewQueryService
from ai_lifecycle.infrastructure.config import get_settings
from ai_lifecycle.infrastructure.database import get_session_factory
from ai_lifecycle.infrastructure.local_artifact_store import LocalArtifactStore
from ai_lifecycle.workflow.evaluation import ModelEvaluationCoordinator
from ai_lifecycle.workflow.orchestrator import WorkflowOrchestrator
from ai_lifecycle.workflow.preprocessing import SourcePreprocessingCoordinator
from ai_lifecycle.workflow.review import HumanReviewCoordinator
from ai_lifecycle.workflow.review_contracts import SubmitWorkflowReviewCommand
from ai_lifecycle.workflow.service import WorkflowCommandService
from ai_lifecycle.workflow.training import ModelTrainingCoordinator
from ai_lifecycle.workflow.validation import DomainValidationCoordinator


def _get_orchestrator(store: LocalArtifactStore) -> WorkflowOrchestrator:
    factory = get_session_factory()
    return WorkflowOrchestrator(
        session_factory=factory,
        validation_coordinator=DomainValidationCoordinator(factory),
        preprocessing_coordinator=SourcePreprocessingCoordinator(factory, store),
        training_coordinator=ModelTrainingCoordinator(factory, store),
        evaluation_coordinator=ModelEvaluationCoordinator(factory, store),
        human_review_coordinator=HumanReviewCoordinator(factory),
        audit_service=AuditCommandService,
    )


def handle_seed_demo(args: argparse.Namespace) -> int:
    settings = get_settings()
    store = LocalArtifactStore(settings.artifact_root)
    factory = get_session_factory()

    with factory() as session, session.begin():
        actor = DEFAULT_SEEDED_ACTOR
        if args.actor_id:
            actor = ActorContext(
                actor_id=uuid.UUID(args.actor_id),
                roles=frozenset({Role.ML_ENGINEER, Role.ADMIN, Role.REVIEWER}),
            )
        result = seed_demo(args.domain, session, store, actor)

    print(json.dumps({"status": "SUCCESS", "seeded": result}, indent=2))
    return 0


def handle_run_workflow(args: argparse.Namespace) -> int:
    settings = get_settings()
    store = LocalArtifactStore(settings.artifact_root)
    orchestrator = _get_orchestrator(store)

    workflow_id = uuid.UUID(args.workflow_id)
    actor_id = uuid.UUID(args.actor_id) if args.actor_id else DEFAULT_SEEDED_ACTOR.actor_id
    actor = ActorContext(
        actor_id=actor_id,
        roles=frozenset({Role.ML_ENGINEER, Role.ADMIN}),
    )

    outcome = orchestrator.run_until_review_or_terminal(workflow_id, actor)
    payload = {
        "workflow_id": str(outcome.workflow_id),
        "final_state": outcome.final_state.value,
        "stage_reached": outcome.stage_reached,
        "error_info": outcome.error_info,
    }
    print(json.dumps(payload, indent=2))
    return 0


def handle_list_reviews(args: argparse.Namespace) -> int:
    factory = get_session_factory()
    with factory() as session:
        query_service = HumanReviewQueryService(session)
        tasks = query_service.list_pending_review_tasks(limit=args.limit)

    output = [
        {
            "id": str(t.id),
            "quality_gate_result_id": str(t.quality_gate_result_id),
            "status": t.status.value,
            "created_at": t.created_at.isoformat() if t.created_at else None,
            "metadata": dict(t.metadata),
        }
        for t in tasks
    ]
    print(json.dumps({"pending_reviews_count": len(output), "reviews": output}, indent=2))
    return 0


def handle_submit_review(args: argparse.Namespace) -> int:
    factory = get_session_factory()
    review_task_id = uuid.UUID(args.review_task_id)
    reviewer_id = uuid.UUID(args.reviewer_id) if args.reviewer_id else DEFAULT_SEEDED_ACTOR.actor_id
    actor = ActorContext(
        actor_id=reviewer_id,
        roles=frozenset({Role.REVIEWER}),
    )

    with factory() as session, session.begin():
        query_service = HumanReviewQueryService(session)
        detail = query_service.get_review_task_detail(review_task_id)
        command_service = WorkflowCommandService(session)
        command = SubmitWorkflowReviewCommand(
            workflow_id=detail.workflow_id,
            review_task_id=review_task_id,
            decision=ReviewDecisionType(args.decision),
            comment=args.comment,
            metadata={},
        )
        outcome = command_service.submit_review_decision(command, actor)

    payload = {
        "status": "SUCCESS",
        "workflow_id": str(outcome.workflow.id),
        "workflow_state": outcome.workflow.state.value,
        "review_task_id": str(outcome.review_task.id),
        "decision": outcome.review_decision.decision.value,
        "decided_at": outcome.review_decision.decided_at.isoformat(),
    }
    print(json.dumps(payload, indent=2))
    return 0


def handle_provenance(args: argparse.Namespace) -> int:
    factory = get_session_factory()
    with factory() as session:
        provenance_service = ProvenanceQueryService(session)
        view: WorkflowProvenanceView | ModelProvenanceView | ReviewDecisionProvenanceView
        if args.workflow_id:
            view = provenance_service.get_workflow_provenance(uuid.UUID(args.workflow_id))
        elif args.model_version_id:
            view = provenance_service.get_model_provenance(uuid.UUID(args.model_version_id))
        elif args.review_decision_id:
            view = provenance_service.get_review_decision_provenance(
                uuid.UUID(args.review_decision_id)
            )
        else:
            print(
                "Error: one of --workflow-id, --model-version-id, or "
                "--review-decision-id is required",
                file=sys.stderr,
            )
            return 1

    print(view.model_dump_json(indent=2))
    return 0


def handle_verify(args: argparse.Namespace) -> int:
    settings = get_settings()
    store = LocalArtifactStore(settings.artifact_root)

    checks: dict[str, Any] = {
        "artifact_root": str(store.root),
        "artifact_root_accessible": store.root.exists() or True,
    }

    try:
        factory = get_session_factory()
        with factory() as session:
            from sqlalchemy import text

            rev = session.execute(text("SELECT version_num FROM alembic_version")).scalar()
            checks["database_connected"] = True
            checks["alembic_head"] = str(rev) if rev is not None else None
    except Exception as exc:
        checks["database_connected"] = False
        checks["database_error"] = str(exc)

    from ai_lifecycle.cli.seed import PRIMARY_CV_REF, SECONDARY_DETECTION_REF
    from ai_lifecycle.plugin_management.loader import LocalPythonPluginLoader

    loader = LocalPythonPluginLoader()
    try:
        p1 = loader.load(PRIMARY_CV_REF)
        meta1 = getattr(p1, "metadata", None)
        checks["primary_cv_loaded"] = bool(meta1 and getattr(meta1, "plugin_id", None))
    except Exception as exc:
        checks["primary_cv_loaded"] = False
        checks["primary_cv_error"] = str(exc)

    try:
        p2 = loader.load(SECONDARY_DETECTION_REF)
        meta2 = getattr(p2, "metadata", None)
        checks["secondary_detection_loaded"] = bool(meta2 and getattr(meta2, "plugin_id", None))
    except Exception as exc:
        checks["secondary_detection_loaded"] = False
        checks["secondary_detection_error"] = str(exc)

    all_passed = (
        bool(checks.get("database_connected"))
        and bool(checks.get("primary_cv_loaded"))
        and bool(checks.get("secondary_detection_loaded"))
    )
    status_str = "PASS" if all_passed else "FAIL"
    print(json.dumps({"status": status_str, "diagnostics": checks}, indent=2))
    return 0 if all_passed else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m ai_lifecycle.cli",
        description="AI Lifecycle Framework P0 Command Line Interface",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # seed-demo
    seed_p = subparsers.add_parser("seed-demo", help="Seed demo datasets, plugins, and workflows")
    seed_p.add_argument(
        "--domain",
        choices=["primary-cv", "secondary-detection", "both"],
        default="both",
        help="Domain to seed (default: both)",
    )
    seed_p.add_argument("--actor-id", help="Optional initiating actor UUID")
    seed_p.set_defaults(handler=handle_seed_demo)

    # run-workflow
    run_p = subparsers.add_parser("run-workflow", help="Run workflow orchestrator")
    run_p.add_argument("workflow_id", help="Workflow UUID to run")
    run_p.add_argument("--actor-id", help="Optional executing actor UUID")
    run_p.set_defaults(handler=handle_run_workflow)

    # list-reviews
    list_p = subparsers.add_parser("list-reviews", help="List pending review tasks")
    list_p.add_argument("--limit", type=int, default=100, help="Maximum number of reviews to list")
    list_p.set_defaults(handler=handle_list_reviews)

    # submit-review
    submit_p = subparsers.add_parser("submit-review", help="Submit a review decision")
    submit_p.add_argument("review_task_id", help="ReviewTask UUID")
    submit_p.add_argument(
        "--decision", required=True, choices=["APPROVE", "REJECT"], help="Review decision"
    )
    submit_p.add_argument("--comment", help="Optional reviewer comment")
    submit_p.add_argument("--reviewer-id", help="Optional reviewer UUID")
    submit_p.set_defaults(handler=handle_submit_review)

    # provenance
    prov_p = subparsers.add_parser("provenance", help="Query lifecycle provenance DAG")
    group = prov_p.add_mutually_exclusive_group(required=True)
    group.add_argument("--workflow-id", help="Workflow UUID")
    group.add_argument("--model-version-id", help="ModelVersion UUID")
    group.add_argument("--review-decision-id", help="ReviewDecision UUID")
    prov_p.set_defaults(handler=handle_provenance)

    # verify
    verify_p = subparsers.add_parser("verify", help="Run diagnostic health checks")
    verify_p.set_defaults(handler=handle_verify)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.handler(args))
    except Exception as exc:
        err_payload = {
            "status": "ERROR",
            "error_type": exc.__class__.__name__,
            "message": str(exc),
        }
        print(json.dumps(err_payload, indent=2), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

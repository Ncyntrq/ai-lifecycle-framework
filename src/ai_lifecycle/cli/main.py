"""Pure stdlib argparse CLI entrypoint for the AI Lifecycle Framework.

Commands:
  seed-demo [--domain primary-cv|secondary-detection|both] [--new-workflow]
  run-workflow <workflow-id> [--actor-id <uuid>]
  list-reviews [--limit <1..1000>]
  submit-review <review-task-id> --decision APPROVE|REJECT [--comment <text>] [--reviewer-id <uuid>]
  provenance (--workflow-id <id> | --model-version-id <id> | --review-decision-id <id>)
  verify

Preserves the architecture rule:
CLI NEVER imports .models, .repository, or sqlalchemy.
"""

from __future__ import annotations

import argparse
import json
import os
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
from ai_lifecycle.auth import AuthCommandService, DuplicateUserError
from ai_lifecycle.cli.seed import DEFAULT_SEEDED_ACTOR, seed_demo
from ai_lifecycle.common.authorization import ActorContext, Role
from ai_lifecycle.common.immutable_json import json_object_value
from ai_lifecycle.human_review.contracts import ReviewDecisionType
from ai_lifecycle.human_review.service import HumanReviewQueryService
from ai_lifecycle.infrastructure.config import get_settings
from ai_lifecycle.infrastructure.database import check_database_readiness, get_session_factory
from ai_lifecycle.infrastructure.local_artifact_store import LocalArtifactStore
from ai_lifecycle.workflow.evaluation import ModelEvaluationCoordinator
from ai_lifecycle.workflow.orchestrator import WorkflowOrchestrator
from ai_lifecycle.workflow.preprocessing import SourcePreprocessingCoordinator
from ai_lifecycle.workflow.review import HumanReviewCoordinator
from ai_lifecycle.workflow.review_contracts import SubmitWorkflowReviewCommand
from ai_lifecycle.workflow.service import WorkflowCommandService
from ai_lifecycle.workflow.state import WorkflowState
from ai_lifecycle.workflow.training import ModelTrainingCoordinator
from ai_lifecycle.workflow.validation import DomainValidationCoordinator

DEFAULT_REVIEWER_ACTOR_ID = uuid.UUID("22222222-2222-2222-2222-222222222222")


def _bounded_limit(raw: str) -> int:
    try:
        value = int(raw)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("limit must be an integer between 1 and 1000") from exc
    if not (1 <= value <= 1000):
        raise argparse.ArgumentTypeError("limit must be an integer between 1 and 1000")
    return value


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
        result = seed_demo(
            args.domain,
            session,
            store,
            actor,
            create_new_workflow=bool(getattr(args, "new_workflow", False)),
        )

    print(json.dumps({"status": "SUCCESS", "seeded": result}, indent=2, ensure_ascii=True))
    return 0


def handle_run_workflow(args: argparse.Namespace) -> int:
    settings = get_settings()
    store = LocalArtifactStore(settings.artifact_root)
    orchestrator = _get_orchestrator(store)

    workflow_id = uuid.UUID(args.workflow_id)
    actor_id = uuid.UUID(args.actor_id) if args.actor_id else DEFAULT_SEEDED_ACTOR.actor_id
    actor = ActorContext(
        actor_id=actor_id,
        roles=frozenset({Role.ML_ENGINEER}),
    )

    outcome = orchestrator.run_until_review_or_terminal(workflow_id, actor)
    payload = {
        "workflow_id": str(outcome.workflow_id),
        "final_state": outcome.final_state.value,
        "stage_reached": outcome.stage_reached,
        "error_info": outcome.error_info,
    }
    print(json.dumps(payload, indent=2, ensure_ascii=True))
    return 1 if outcome.final_state is WorkflowState.FAILED else 0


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
            "metadata": json_object_value(t.metadata),
        }
        for t in tasks
    ]
    print(
        json.dumps(
            {"pending_reviews_count": len(output), "reviews": output},
            indent=2,
            ensure_ascii=True,
        )
    )
    return 0


def handle_submit_review(args: argparse.Namespace) -> int:
    factory = get_session_factory()
    review_task_id = uuid.UUID(args.review_task_id)
    reviewer_id = uuid.UUID(args.reviewer_id) if args.reviewer_id else DEFAULT_REVIEWER_ACTOR_ID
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
    print(json.dumps(payload, indent=2, ensure_ascii=True))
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
            raise ValueError(
                "one of --workflow-id, --model-version-id, or --review-decision-id is required"
            )

    print(json.dumps(view.model_dump(mode="json"), indent=2, ensure_ascii=True))
    return 0


def handle_verify(args: argparse.Namespace) -> int:
    settings = get_settings()
    store = LocalArtifactStore(settings.artifact_root)

    checks: dict[str, Any] = {
        "artifact_root": str(store.root),
    }
    try:
        store.verify_root_accessible()
        checks["artifact_root_accessible"] = True
    except Exception as exc:
        checks["artifact_root_accessible"] = False
        checks["artifact_root_error"] = str(exc)

    readiness = check_database_readiness()
    checks["database_connected"] = readiness.database_connected
    checks["alembic_current"] = list(readiness.alembic_current)
    checks["alembic_expected_heads"] = list(readiness.alembic_expected_heads)
    checks["alembic_head"] = (
        readiness.alembic_current[0] if len(readiness.alembic_current) == 1 else None
    )
    checks["schema_current"] = readiness.schema_current
    if readiness.error is not None:
        checks["database_error"] = readiness.error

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
        bool(checks.get("artifact_root_accessible"))
        and bool(checks.get("database_connected"))
        and bool(checks.get("schema_current"))
        and bool(checks.get("primary_cv_loaded"))
        and bool(checks.get("secondary_detection_loaded"))
    )
    status_str = "PASS" if all_passed else "FAIL"
    print(json.dumps({"status": status_str, "diagnostics": checks}, indent=2, ensure_ascii=True))
    return 0 if all_passed else 1


def handle_bootstrap_admin(args: argparse.Namespace) -> int:
    password = args.password or os.environ.get("ADMIN_PASSWORD", "")
    if not password:
        raise ValueError("Password must be provided via --password or ADMIN_PASSWORD")

    factory = get_session_factory()
    try:
        with factory() as session, session.begin():
            user = AuthCommandService(session).bootstrap_admin(
                username=args.username,
                email=args.email,
                display_name=args.display_name,
                password=password,
            )
    except DuplicateUserError:
        if not args.if_missing:
            raise
        print(
            json.dumps(
                {"status": "EXISTS", "username": args.username},
                indent=2,
                ensure_ascii=True,
            )
        )
        return 0

    print(
        json.dumps(
            {
                "status": "CREATED",
                "user_id": str(user.id),
                "username": user.username,
                "email": user.email,
                "roles": sorted(r.value for r in user.roles),
            },
            indent=2,
            ensure_ascii=True,
        )
    )
    return 0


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
    seed_p.add_argument(
        "--new-workflow",
        action="store_true",
        default=False,
        help="Create a new CREATED workflow instead of reusing an existing matching workflow",
    )
    seed_p.set_defaults(handler=handle_seed_demo)

    # run-workflow
    run_p = subparsers.add_parser("run-workflow", help="Run workflow orchestrator")
    run_p.add_argument("workflow_id", help="Workflow UUID to run")
    run_p.add_argument("--actor-id", help="Optional executing actor UUID")
    run_p.set_defaults(handler=handle_run_workflow)

    # list-reviews
    list_p = subparsers.add_parser("list-reviews", help="List pending review tasks")
    list_p.add_argument(
        "--limit",
        type=_bounded_limit,
        default=100,
        help="Maximum number of reviews to list (1..1000)",
    )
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

    # bootstrap-admin
    admin_p = subparsers.add_parser("bootstrap-admin", help="Create initial ADMIN user account")
    admin_p.add_argument("--username", default="admin", help="Admin username (default: admin)")
    admin_p.add_argument(
        "--email", default="admin@local.test", help="Admin email (default: admin@local.test)"
    )
    admin_p.add_argument(
        "--display-name", default="System Admin", help="Display name (default: System Admin)"
    )
    admin_p.add_argument("--password", help="Admin password (or set ADMIN_PASSWORD env var)")
    admin_p.add_argument(
        "--if-missing",
        action="store_true",
        default=False,
        help="Exit 0 with status=EXISTS if the username/email already exists",
    )
    admin_p.set_defaults(handler=handle_bootstrap_admin)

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
        print(json.dumps(err_payload, indent=2, ensure_ascii=True), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

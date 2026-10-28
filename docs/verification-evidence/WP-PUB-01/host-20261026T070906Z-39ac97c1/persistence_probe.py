"""Seven-code DB durability probe; only fixture-owned rows are cleaned."""
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import uuid

from pytest import MonkeyPatch
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path.cwd() / 'tests/integration'))
import test_workflow_service as fixture
from database_target_guard import get_test_engine
from ai_lifecycle.dataset.errors import DatasetVersionNotFoundError
from ai_lifecycle.dataset.service import DatasetQueryService
from ai_lifecycle.plugin_management.errors import PluginArtifactLoadError, PluginRegistrationNotFoundError
from ai_lifecycle.plugin_management.service import PluginRegistryQueryService
from ai_lifecycle.plugin_management.resolver import PluginResolver
from ai_lifecycle.evaluation import QualityGatePolicyNotFoundError, QualityGatePolicyQueryService

messages = {
    'SOURCE_DATASET_UNAVAILABLE': 'Pinned source DatasetVersion is unavailable.',
    'EVALUATION_DATASET_UNAVAILABLE': 'Pinned evaluation DatasetVersion is unavailable.',
    'PLUGIN_UNAVAILABLE': 'Pinned plugin is unavailable.',
    'CAPABILITY_UNAVAILABLE': 'Pinned plugin capability is unavailable.',
    'POLICY_UNAVAILABLE': 'Pinned QualityGatePolicy is unavailable.',
    'CONFIGURATION_INVALID': 'Pinned lifecycle configuration is invalid.',
    'PINNED_CONTEXT_MISMATCH': 'Pinned lifecycle context identity does not match.',
}
marker = 'AUD03_PERSIST_SYNTHETIC password=synthetic-only C:/private/plugin.py'
engine = get_test_engine()
owned = []
current = None
completed = []
baseline = {}
status = {'status': 'FAIL'}

try:
    # Preserve pre-existing Workflow rows, including arbitrary historical reasons.
    with Session(engine) as session:
        baseline = {str(row.id): fixture.WorkflowSnapshot.model_validate(
            fixture.WorkflowQueryService(session).require_workflow(row.id).model_dump()).model_dump(mode='json')
            for row in session.scalars(select(fixture.Workflow)).all()}
    for current, message in messages.items():
        with Session(get_test_engine(), expire_on_commit=False) as session:
            with session.begin():
                case = fixture.prepare_case(session)
                created = fixture.WorkflowCommandService(session).create_workflow(case.command, case.actor)
                if current == 'CONFIGURATION_INVALID':
                    row = session.get(fixture.Workflow, created.id)
                    row.lifecycle_config = dict(row.lifecycle_config, training_config=marker)
            owned.append((case, created.id))
            with MonkeyPatch.context() as patch:
                if current in {'SOURCE_DATASET_UNAVAILABLE', 'EVALUATION_DATASET_UNAVAILABLE'}:
                    unavailable = (case.command.source_dataset_version_id if current.startswith('SOURCE')
                                   else case.command.evaluation_dataset_version_id)
                    original = DatasetQueryService.require_dataset_version
                    def dataset(query, version_id):
                        if version_id == unavailable:
                            error = DatasetVersionNotFoundError(version_id)
                            error.args = (marker,)
                            raise error
                        return original(query, version_id)
                    patch.setattr(DatasetQueryService, 'require_dataset_version', dataset)
                elif current == 'PLUGIN_UNAVAILABLE':
                    def plugin(query, registration_id):
                        error = PluginRegistrationNotFoundError(registration_id)
                        error.args = (marker,)
                        raise error
                    patch.setattr(PluginRegistryQueryService, 'require_registration', plugin)
                elif current == 'CAPABILITY_UNAVAILABLE':
                    def resolver(self, command):
                        raise PluginArtifactLoadError('synthetic.module:plugin', marker)
                    patch.setattr(PluginResolver, 'resolve_exact', resolver)
                elif current == 'POLICY_UNAVAILABLE':
                    def policy(query, policy_id):
                        error = QualityGatePolicyNotFoundError(policy_id)
                        error.args = (marker,)
                        raise error
                    patch.setattr(QualityGatePolicyQueryService, 'require_active_policy', policy)
                elif current == 'PINNED_CONTEXT_MISMATCH':
                    patch.setattr(DatasetQueryService, 'require_dataset_version',
                                  lambda query, version_id: SimpleNamespace(id=uuid.uuid4()))
                failed = fixture.WorkflowCommandService(session).start_workflow(created.id, case.actor)
                assert failed.state is fixture.WorkflowState.FAILED
                reason = failed.failure_reason.model_dump(mode='json')
                assert reason['code'] == current and reason['message'] == message
                assert reason['stage'] == 'PRE_EXECUTION'
                assert marker not in json.dumps(reason)
                session.commit()  # Caller owns durable commit.
            with Session(get_test_engine()) as reader:
                persisted = reader.execute(select(fixture.Workflow.failure_reason).where(
                    fixture.Workflow.id == created.id)).scalar_one()
                snapshot = fixture.WorkflowQueryService(reader).require_workflow(created.id)
                assert persisted == reason == snapshot.failure_reason.model_dump(mode='json')
                assert snapshot.state is fixture.WorkflowState.FAILED
                assert snapshot.completed_at is not None
            completed.append(current)
    status = {'status': 'PASS', 'completed_codes': completed, 'separate_session_read': True}
except Exception as error:
    status = {'status': 'FAIL', 'case': current, 'exception_type': type(error).__name__}
finally:
    try:
        for case, workflow_id in reversed(owned):
            with Session(get_test_engine()) as session, session.begin():
                session.execute(delete(fixture.Workflow).where(fixture.Workflow.id == workflow_id))
                session.execute(delete(fixture.QualityGatePolicy).where(
                    fixture.QualityGatePolicy.id == case.command.quality_gate_policy_id))
                session.execute(delete(fixture.PluginRegistration).where(
                    fixture.PluginRegistration.id == case.command.plugin_registration_id))
                session.execute(delete(fixture.DatasetVersion).where(fixture.DatasetVersion.dataset_id == case.dataset_id))
                session.execute(delete(fixture.Dataset).where(fixture.Dataset.id == case.dataset_id))
        with Session(get_test_engine()) as session:
            after = {str(row.id): fixture.WorkflowQueryService(session).require_workflow(row.id).model_dump(mode='json')
                     for row in session.scalars(select(fixture.Workflow)).all()}
        assert after == baseline
        status['fixture_cleanup'] = 'PASS'
        status['historical_workflow_rows_preserved'] = True
    except Exception as error:
        status.update(status='FAIL', cleanup_exception_type=type(error).__name__)
print(json.dumps(status, indent=2))
raise SystemExit(0 if status['status'] == 'PASS' else 2)

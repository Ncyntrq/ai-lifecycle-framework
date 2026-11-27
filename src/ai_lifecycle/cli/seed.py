"""Demo dataset and entity seeding for the CLI seed-demo command.

Generates real binary PGM datasets for primary-cv and secondary-detection,
registers datasets, versions, plugins, and policies, and creates workflows.

Preserves the architecture rule:
CLI NEVER imports .models, .repository, or sqlalchemy.
"""

from __future__ import annotations

import errno
import hashlib
import json
import os
import stat
import uuid
from pathlib import Path
from typing import Any

from ai_lifecycle.common.authorization import ActorContext, Role
from ai_lifecycle.dataset.schemas import (
    CreateDatasetVersionCommand,
    RegisterDatasetCommand,
)
from ai_lifecycle.dataset.service import DatasetCommandService, DatasetQueryService
from ai_lifecycle.domain_contract import DomainPlugin, QualityGatePolicyProvider
from ai_lifecycle.evaluation.schemas import (
    QualityGatePolicySnapshot,
    RegisterQualityGatePolicyCommand,
)
from ai_lifecycle.evaluation.service import (
    QualityGatePolicyCommandService,
    QualityGatePolicyQueryService,
)
from ai_lifecycle.infrastructure.database import DatabaseSession
from ai_lifecycle.infrastructure.local_artifact_store import (
    ArtifactConfinementError,
    ArtifactStorageIOError,
    LocalArtifactStore,
)
from ai_lifecycle.plugin_management.artifact_integrity import LocalPluginArtifactHasher
from ai_lifecycle.plugin_management.loader import LocalPythonPluginLoader
from ai_lifecycle.plugin_management.schemas import (
    PluginRegistrationSnapshot,
    RegisterPluginCommand,
)
from ai_lifecycle.plugin_management.service import (
    PluginRegistryCommandService,
    PluginRegistryQueryService,
)
from ai_lifecycle.workflow.schemas import CreateWorkflowCommand, LifecycleConfig
from ai_lifecycle.workflow.service import WorkflowCommandService, WorkflowQueryService

PRIMARY_CV_V1_0_0_REF = "python://ai_lifecycle_plugins.primary_cv:plugin"
PRIMARY_CV_REF = "python://ai_lifecycle_plugins.primary_cv_v1_0_1:plugin"
SECONDARY_DETECTION_V1_0_0_REF = "python://ai_lifecycle_plugins.secondary_detection:plugin"
SECONDARY_DETECTION_V1_0_1_REF = "python://ai_lifecycle_plugins.secondary_detection_v1_0_1:plugin"
SECONDARY_DETECTION_REF = "python://ai_lifecycle_plugins.secondary_detection_v1_0_2:plugin"

DEFAULT_SEEDED_ACTOR = ActorContext(
    actor_id=uuid.UUID("11111111-1111-1111-1111-111111111111"),
    roles=frozenset({Role.ML_ENGINEER, Role.ADMIN, Role.REVIEWER}),
)

_O_BINARY = getattr(os, "O_BINARY", 0)
_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_IO_REPARSE_TAG_SYMLINK = getattr(stat, "IO_REPARSE_TAG_SYMLINK", 0xA000000C)
_IO_REPARSE_TAG_MOUNT_POINT = getattr(stat, "IO_REPARSE_TAG_MOUNT_POINT", 0xA0000003)
_CHUNK_SIZE = 64 * 1024


def _is_link_or_junction_stat(info: os.stat_result) -> bool:
    if stat.S_ISLNK(info.st_mode):
        return True
    reparse_tag = getattr(info, "st_reparse_tag", 0)
    return reparse_tag in (_IO_REPARSE_TAG_SYMLINK, _IO_REPARSE_TAG_MOUNT_POINT)


def _stat_identity(info: os.stat_result) -> tuple[int, int, int, int, int]:
    return (info.st_mode, info.st_size, info.st_mtime_ns, info.st_ino, info.st_dev)


def _ensure_confined_demo_root(root: Path) -> Path:
    """Safely inspect/create demo root via direct os.lstat() without Path link helpers."""
    base = root if root.is_absolute() else Path.cwd() / root
    if ".." in base.parts:
        raise ArtifactConfinementError("Demo dataset root must not contain '..' segments")

    current = Path(base.anchor) if base.anchor else Path("/")
    segments = base.parts[1:] if base.anchor else base.parts
    for segment in segments:
        current = current / segment
        try:
            info = os.lstat(current)
        except FileNotFoundError:
            continue
        except OSError as exc:
            raise ArtifactStorageIOError("Failed to inspect demo root path via lstat") from exc
        if _is_link_or_junction_stat(info):
            raise ArtifactConfinementError(
                "Demo dataset root path must not traverse symlinks or junctions"
            )
        if not stat.S_ISDIR(info.st_mode):
            raise ArtifactConfinementError("Demo dataset root path collides with non-directory")

    try:
        base.mkdir(parents=True, exist_ok=True)
    except FileExistsError as exc:
        raise ArtifactConfinementError("Demo dataset root collides with non-directory") from exc
    except OSError as exc:
        raise ArtifactStorageIOError("Failed to prepare demo dataset root directory") from exc

    try:
        base_info = os.lstat(base)
    except OSError as exc:
        raise ArtifactStorageIOError("Failed to inspect demo root directory via lstat") from exc
    if _is_link_or_junction_stat(base_info) or not stat.S_ISDIR(base_info.st_mode):
        raise ArtifactConfinementError("Demo dataset root must be an ordinary directory")
    try:
        return base.resolve(strict=True)
    except OSError as exc:
        raise ArtifactStorageIOError("Failed to resolve demo dataset root directory") from exc


def _ensure_confined_dir(target_dir: Path, resolved_root: Path) -> Path:
    """Walk and create directory segments inside resolved_root using direct os.lstat()."""
    if ".." in target_dir.parts:
        raise ArtifactConfinementError("Demo directory path must not contain '..' segments")
    candidate = target_dir if target_dir.is_absolute() else resolved_root / target_dir
    try:
        rel_path = candidate.relative_to(resolved_root)
    except ValueError as exc:
        raise ArtifactConfinementError(
            "Demo dataset directory escapes configured artifact root"
        ) from exc

    current = resolved_root
    for segment in rel_path.parts:
        if segment in ("", ".", ".."):
            raise ArtifactConfinementError("Invalid demo dataset directory segment")
        current = current / segment
        try:
            pre_info = os.lstat(current)
        except FileNotFoundError:
            pre_info = None
        except OSError as exc:
            raise ArtifactStorageIOError("Failed to inspect demo directory via lstat") from exc

        if pre_info is not None:
            if _is_link_or_junction_stat(pre_info):
                raise ArtifactConfinementError(
                    "Demo dataset directory must not traverse symlinks or junctions"
                )
            if not stat.S_ISDIR(pre_info.st_mode):
                raise ArtifactConfinementError("Demo dataset directory collides with non-directory")
        else:
            try:
                current.mkdir(exist_ok=True)
            except FileExistsError as exc:
                raise ArtifactConfinementError(
                    "Demo dataset directory collides with non-directory"
                ) from exc
            except OSError as exc:
                raise ArtifactStorageIOError("Failed to create demo dataset directory") from exc

        try:
            post_info = os.lstat(current)
            resolved_current = current.resolve(strict=True)
        except OSError as exc:
            raise ArtifactStorageIOError("Failed to verify demo dataset directory") from exc
        if _is_link_or_junction_stat(post_info) or not stat.S_ISDIR(post_info.st_mode):
            raise ArtifactConfinementError("Demo dataset path must remain an ordinary directory")
        if not resolved_current.is_relative_to(resolved_root):
            raise ArtifactConfinementError("Demo dataset directory escaped artifact root")

    return current


def _atomic_write_bytes(target_path: Path, payload: bytes, resolved_root: Path) -> None:
    """Atomically write bytes to a confined target path with direct os.lstat() link rejection."""
    if ".." in target_path.parts or target_path.name in ("", ".", ".."):
        raise ArtifactConfinementError("Demo dataset target path must not contain '..' segments")

    confined_parent = _ensure_confined_dir(target_path.parent, resolved_root)
    confined_target = confined_parent / target_path.name
    expected_digest = hashlib.sha256(payload).hexdigest()

    # Inspect target_path itself via direct os.lstat() before any write or os.replace().
    try:
        existing_info = os.lstat(confined_target)
    except FileNotFoundError:
        existing_info = None
    except OSError as exc:
        raise ArtifactStorageIOError("Failed to inspect demo target file via lstat") from exc

    if existing_info is not None:
        if _is_link_or_junction_stat(existing_info):
            raise ArtifactConfinementError("Demo dataset target must not be a symlink or junction")
        if not stat.S_ISREG(existing_info.st_mode):
            raise ArtifactConfinementError("Demo dataset target must be an ordinary regular file")
        try:
            resolved_existing = confined_target.resolve(strict=True)
        except OSError as exc:
            raise ArtifactStorageIOError("Failed to resolve existing demo target file") from exc
        if not resolved_existing.is_relative_to(resolved_root):
            raise ArtifactConfinementError("Demo dataset target escapes configured artifact root")

        rfd: int | None = None
        try:
            rfd = os.open(confined_target, os.O_RDONLY | _O_BINARY | _O_NOFOLLOW)
            open_info = os.fstat(rfd)
            if not stat.S_ISREG(open_info.st_mode) or _stat_identity(open_info) != _stat_identity(
                existing_info
            ):
                raise ArtifactConfinementError("Demo dataset target changed during inspection")
            digest = hashlib.sha256()
            while True:
                chunk = os.read(rfd, _CHUNK_SIZE)
                if not chunk:
                    break
                digest.update(chunk)
            if digest.hexdigest() == expected_digest:
                return
        except ArtifactConfinementError:
            raise
        except OSError as exc:
            if exc.errno == errno.ELOOP:
                raise ArtifactConfinementError(
                    "Demo dataset target must not be a symlink or junction"
                ) from exc
            raise ArtifactStorageIOError("Failed to read existing demo target file") from exc
        finally:
            if rfd is not None:
                try:
                    os.close(rfd)
                except OSError:
                    pass

    # Pre-initialize rollback state strictly before try.
    fd: int | None = None
    created_tmp = False
    tmp_path = confined_parent / f".tmp.{uuid.uuid4().hex}"

    try:
        fd = os.open(
            tmp_path,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | _O_NOFOLLOW | _O_BINARY,
            0o600,
        )
        created_tmp = True
        tmp_stat = os.fstat(fd)
        if not stat.S_ISREG(tmp_stat.st_mode):
            raise ArtifactConfinementError("Temporary demo dataset file is not a regular file")

        view = memoryview(payload)
        written = 0
        while written < len(view):
            count = os.write(fd, view[written:])
            if count <= 0:
                raise ArtifactStorageIOError("Zero-byte write while writing demo dataset file")
            written += count

        os.fsync(fd)
        fd_to_close = fd
        fd = None
        os.close(fd_to_close)

        # Re-verify target_path right before atomic os.replace().
        try:
            recheck_info = os.lstat(confined_target)
        except FileNotFoundError:
            recheck_info = None
        if recheck_info is not None:
            if _is_link_or_junction_stat(recheck_info) or not stat.S_ISREG(recheck_info.st_mode):
                raise ArtifactConfinementError(
                    "Demo dataset target became a symlink, junction, or non-regular file"
                )
            if not confined_target.resolve(strict=True).is_relative_to(resolved_root):
                raise ArtifactConfinementError("Demo dataset target escaped artifact root")

        os.replace(tmp_path, confined_target)
        created_tmp = False
    except BaseException:
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                pass
        if created_tmp:
            try:
                tinfo = os.lstat(tmp_path)
                if (
                    not _is_link_or_junction_stat(tinfo)
                    and stat.S_ISREG(tinfo.st_mode)
                    and tmp_path.resolve(strict=True).is_relative_to(resolved_root)
                ):
                    os.unlink(tmp_path)
            except OSError:
                pass
        raise


def _write_primary_cv_dataset(
    base_dir: Path,
    resolved_root: Path | None = None,
) -> tuple[Path, str]:
    """Write binary PGM images and manifest atomically for primary_cv."""
    if resolved_root is None:
        root = _ensure_confined_demo_root(base_dir)
        effective_base = root
    else:
        root = resolved_root
        effective_base = _ensure_confined_dir(base_dir, root)
    images_dir = effective_base / "images"

    header = b"P5\n16 16\n255\n"
    # Dark raster (class_a)
    _atomic_write_bytes(images_dir / "img_a.pgm", header + b"\x10" * 256, root)
    # Light raster (class_b)
    _atomic_write_bytes(images_dir / "img_b.pgm", header + b"\xe0" * 256, root)

    manifest_data = {
        "schema": "primary-cv-v1",
        "classes": ["class_a", "class_b"],
        "samples": [
            {"sample_id": "s-0", "label": "class_a", "image_ref": "images/img_a.pgm"},
            {"sample_id": "s-1", "label": "class_b", "image_ref": "images/img_b.pgm"},
        ],
    }
    manifest_bytes = json.dumps(manifest_data, indent=2).encode("utf-8")
    manifest_path = effective_base / "manifest.json"
    _atomic_write_bytes(manifest_path, manifest_bytes, root)
    content_identity = hashlib.sha256(manifest_bytes).hexdigest()
    return manifest_path, content_identity


def _write_secondary_detection_dataset(
    base_dir: Path,
    resolved_root: Path | None = None,
) -> tuple[Path, str]:
    """Write binary PGM images with bounding boxes atomically for secondary_detection."""
    if resolved_root is None:
        root = _ensure_confined_demo_root(base_dir)
        effective_base = root
    else:
        root = resolved_root
        effective_base = _ensure_confined_dir(base_dir, root)
    images_dir = effective_base / "images"

    header = b"P5\n32 32\n255\n"
    raster1 = bytearray([20] * 1024)
    for y in range(4, 16):
        for x in range(4, 16):
            raster1[y * 32 + x] = 220
    _atomic_write_bytes(images_dir / "img_0.pgm", header + bytes(raster1), root)

    raster2 = bytearray([20] * 1024)
    for y in range(8, 24):
        for x in range(8, 24):
            raster2[y * 32 + x] = 220
    _atomic_write_bytes(images_dir / "img_1.pgm", header + bytes(raster2), root)

    manifest_data = {
        "schema": "secondary-detection-v1",
        "classes": ["target"],
        "samples": [
            {
                "sample_id": "s-0",
                "image_ref": "images/img_0.pgm",
                "boxes": [
                    {
                        "x_min": 4,
                        "y_min": 4,
                        "x_max": 16,
                        "y_max": 16,
                        "class_label": "target",
                    }
                ],
            },
            {
                "sample_id": "s-1",
                "image_ref": "images/img_1.pgm",
                "boxes": [
                    {
                        "x_min": 8,
                        "y_min": 8,
                        "x_max": 24,
                        "y_max": 24,
                        "class_label": "target",
                    }
                ],
            },
        ],
    }
    manifest_bytes = json.dumps(manifest_data, indent=2).encode("utf-8")
    manifest_path = effective_base / "manifest.json"
    _atomic_write_bytes(manifest_path, manifest_bytes, root)
    content_identity = hashlib.sha256(manifest_bytes).hexdigest()
    return manifest_path, content_identity


def _validate_and_ensure_plugin_and_policy(
    plugin_ref: str,
    plugin_commands: PluginRegistryCommandService,
    plugin_queries: PluginRegistryQueryService,
    policy_commands: QualityGatePolicyCommandService,
    policy_queries: QualityGatePolicyQueryService,
    actor: ActorContext,
) -> tuple[PluginRegistrationSnapshot, QualityGatePolicySnapshot, str]:
    """Load plugin, fail-closed validate existing reg/policy BEFORE any writes, then register."""
    hasher = LocalPluginArtifactHasher()
    loader = LocalPythonPluginLoader()
    plug = loader.load(plugin_ref)
    if not isinstance(plug, DomainPlugin) or not isinstance(plug, QualityGatePolicyProvider):
        raise TypeError(f"Loaded plugin does not implement required protocols: {plug}")
    expected_hash = hasher.hash_reference(plugin_ref)

    existing_reg = plugin_queries.find_exact(plug.metadata.plugin_id, plug.metadata.version)
    if existing_reg is not None:
        if existing_reg.status.value != "ACTIVE" or existing_reg.validation_status.value != "VALID":
            raise ValueError(
                f"Existing plugin registration {plug.metadata.plugin_id}@{plug.metadata.version} "
                f"must be ACTIVE and VALID (got status={existing_reg.status.value}, "
                f"validation_status={existing_reg.validation_status.value})"
            )
        if existing_reg.artifact_ref != plugin_ref or existing_reg.artifact_hash != expected_hash:
            raise ValueError(
                f"Existing plugin registration {plug.metadata.plugin_id}@{plug.metadata.version} "
                f"drifted from {plugin_ref} ({expected_hash})"
            )

    policy_spec = plug.get_policy()
    existing_policy = policy_queries.find_exact(policy_spec.policy_id, policy_spec.version)
    validated_existing_policy: QualityGatePolicySnapshot | None = None
    if existing_policy is not None:
        validated_existing_policy = policy_queries.require_active_policy(existing_policy.id)
        if existing_reg is None:
            raise ValueError(
                f"Existing policy {validated_existing_policy.policy_key}@"
                f"{validated_existing_policy.version} has no matching plugin registration "
                f"{plug.metadata.plugin_id}@{plug.metadata.version}"
            )
        if validated_existing_policy.source_plugin_registration_id != existing_reg.id:
            raise ValueError(
                f"Existing policy {validated_existing_policy.policy_key}@"
                f"{validated_existing_policy.version} has unexpected "
                f"source_plugin_registration_id="
                f"{validated_existing_policy.source_plugin_registration_id} "
                f"(expected {existing_reg.id})"
            )
        if (
            validated_existing_policy.conditions != policy_spec.conditions
            or validated_existing_policy.combination_rule != policy_spec.combination_rule
        ):
            raise ValueError(
                f"Existing policy {validated_existing_policy.policy_key}@"
                f"{validated_existing_policy.version} definition drifted from plugin default"
            )

    if existing_reg is None:
        reg = plugin_commands.register_plugin(
            RegisterPluginCommand(
                plugin_id=plug.metadata.plugin_id,
                version=plug.metadata.version,
                name=plug.metadata.name,
                domain_type=plug.metadata.domain_type,
                capabilities=plug.metadata.capabilities,
                artifact_ref=plugin_ref,
                artifact_hash=expected_hash,
                registration_metadata={"author": "AI Lifecycle Team"},
            ),
            actor,
        )
    else:
        reg = existing_reg

    if validated_existing_policy is None:
        policy = policy_commands.register_policy(
            RegisterQualityGatePolicyCommand(
                policy_key=policy_spec.policy_id,
                version=policy_spec.version,
                source_plugin_registration_id=reg.id,
                conditions=policy_spec.conditions,
                combination_rule=policy_spec.combination_rule,
                metadata={"default": True, "plugin_version": plug.metadata.version},
            ),
            actor,
        )
    else:
        policy = validated_existing_policy

    return reg, policy, plug.metadata.domain_type


def seed_primary_cv(
    session: DatabaseSession,
    store: LocalArtifactStore,
    actor: ActorContext = DEFAULT_SEEDED_ACTOR,
    *,
    create_new_workflow: bool = False,
) -> dict[str, Any]:
    """Seed demo dataset, plugin, policy, and workflow for primary CV (v1.0.1)."""
    dataset_commands = DatasetCommandService(session)
    dataset_queries = DatasetQueryService(session)
    plugin_commands = PluginRegistryCommandService(session)
    plugin_queries = PluginRegistryQueryService(session)
    policy_commands = QualityGatePolicyCommandService(session)
    policy_queries = QualityGatePolicyQueryService(session)
    workflow_commands = WorkflowCommandService(session)
    workflow_queries = WorkflowQueryService(session)

    # 1. Load Plugin & Fail-Closed Validate Existing Registration/Policy BEFORE Disk or DB Writes
    reg, policy, domain_type = _validate_and_ensure_plugin_and_policy(
        PRIMARY_CV_REF,
        plugin_commands,
        plugin_queries,
        policy_commands,
        policy_queries,
        actor,
    )

    # 2. Dataset & Version (isolated v1.0.1 directory; atomic confined writes; idempotent reuse)
    resolved_root = _ensure_confined_demo_root(store.root)
    dataset_dir = resolved_root / "datasets" / "primary_cv_v1_0_1"
    manifest_path, content_id = _write_primary_cv_dataset(dataset_dir, resolved_root)
    manifest_ref = str(manifest_path.resolve())

    dataset = dataset_queries.find_dataset_by_name("primary-cv-demo")
    if dataset is None:
        dataset = dataset_commands.register_dataset(
            RegisterDatasetCommand(
                name="primary-cv-demo",
                description="Primary Computer Vision demo dataset",
                metadata={"domain": domain_type},
            ),
            actor,
        )

    version = dataset_queries.find_dataset_version_by_content(
        dataset.id,
        manifest_ref,
        content_id,
    )
    if version is None:
        version = dataset_commands.create_dataset_version(
            CreateDatasetVersionCommand(
                dataset_id=dataset.id,
                manifest_ref=manifest_ref,
                content_identity=content_id,
                metadata={"samples_count": 2},
            ),
            actor,
        )

    # 3. Workflow (W2E-D4 Option A: reuse existing matching CREATED workflow unless opted out)
    wf = (
        None
        if create_new_workflow
        else workflow_queries.find_created_matching(
            source_dataset_version_id=version.id,
            evaluation_dataset_version_id=version.id,
            plugin_registration_id=reg.id,
            quality_gate_policy_id=policy.id,
            initiated_by=actor.actor_id,
        )
    )
    if wf is None:
        wf = workflow_commands.create_workflow(
            CreateWorkflowCommand(
                source_dataset_version_id=version.id,
                evaluation_dataset_version_id=version.id,
                plugin_registration_id=reg.id,
                quality_gate_policy_id=policy.id,
                lifecycle_config=LifecycleConfig(
                    validation_config={},
                    training_config={},
                    evaluation_config={},
                    preprocessing_config={},
                ),
                metadata={"demo": "primary-cv"},
            ),
            actor,
        )
    session.flush()

    return {
        "domain": "primary-cv",
        "dataset_id": str(dataset.id),
        "dataset_version_id": str(version.id),
        "plugin_registration_id": str(reg.id),
        "quality_gate_policy_id": str(policy.id),
        "workflow_id": str(wf.id),
    }


def seed_secondary_detection(
    session: DatabaseSession,
    store: LocalArtifactStore,
    actor: ActorContext = DEFAULT_SEEDED_ACTOR,
    *,
    create_new_workflow: bool = False,
) -> dict[str, Any]:
    """Seed demo dataset, plugin, policy, and workflow for secondary detection (v1.0.2)."""
    dataset_commands = DatasetCommandService(session)
    dataset_queries = DatasetQueryService(session)
    plugin_commands = PluginRegistryCommandService(session)
    plugin_queries = PluginRegistryQueryService(session)
    policy_commands = QualityGatePolicyCommandService(session)
    policy_queries = QualityGatePolicyQueryService(session)
    workflow_commands = WorkflowCommandService(session)
    workflow_queries = WorkflowQueryService(session)

    # 1. Load Plugin & Fail-Closed Validate Existing Registration/Policy BEFORE Disk or DB Writes
    reg, policy, domain_type = _validate_and_ensure_plugin_and_policy(
        SECONDARY_DETECTION_REF,
        plugin_commands,
        plugin_queries,
        policy_commands,
        policy_queries,
        actor,
    )

    # 2. Dataset & Version (isolated v1.0.2 dir; atomic confined writes; idempotent reuse)
    resolved_root = _ensure_confined_demo_root(store.root)
    dataset_dir = resolved_root / "datasets" / "secondary_detection_v1_0_2"
    manifest_path, content_id = _write_secondary_detection_dataset(dataset_dir, resolved_root)
    manifest_ref = str(manifest_path.resolve())

    dataset = dataset_queries.find_dataset_by_name("secondary-detection-demo")
    if dataset is None:
        dataset = dataset_commands.register_dataset(
            RegisterDatasetCommand(
                name="secondary-detection-demo",
                description="Secondary 2D Object Detection demo dataset",
                metadata={"domain": domain_type},
            ),
            actor,
        )

    version = dataset_queries.find_dataset_version_by_content(
        dataset.id,
        manifest_ref,
        content_id,
    )
    if version is None:
        version = dataset_commands.create_dataset_version(
            CreateDatasetVersionCommand(
                dataset_id=dataset.id,
                manifest_ref=manifest_ref,
                content_identity=content_id,
                metadata={"samples_count": 2},
            ),
            actor,
        )

    # 3. Workflow (W2E-D4 Option A: reuse existing matching CREATED workflow unless opted out)
    wf = (
        None
        if create_new_workflow
        else workflow_queries.find_created_matching(
            source_dataset_version_id=version.id,
            evaluation_dataset_version_id=version.id,
            plugin_registration_id=reg.id,
            quality_gate_policy_id=policy.id,
            initiated_by=actor.actor_id,
        )
    )
    if wf is None:
        wf = workflow_commands.create_workflow(
            CreateWorkflowCommand(
                source_dataset_version_id=version.id,
                evaluation_dataset_version_id=version.id,
                plugin_registration_id=reg.id,
                quality_gate_policy_id=policy.id,
                lifecycle_config=LifecycleConfig(
                    validation_config={},
                    training_config={},
                    evaluation_config={},
                    preprocessing_config={},
                ),
                metadata={"demo": "secondary-detection"},
            ),
            actor,
        )
    session.flush()

    return {
        "domain": "secondary-detection",
        "dataset_id": str(dataset.id),
        "dataset_version_id": str(version.id),
        "plugin_registration_id": str(reg.id),
        "quality_gate_policy_id": str(policy.id),
        "workflow_id": str(wf.id),
    }


def seed_demo(
    domain: str,
    session: DatabaseSession,
    store: LocalArtifactStore,
    actor: ActorContext = DEFAULT_SEEDED_ACTOR,
    *,
    create_new_workflow: bool = False,
) -> dict[str, Any]:
    """Seed demo data for the requested domain choice."""
    if domain not in ("primary-cv", "secondary-detection", "both"):
        raise ValueError(f"Unsupported demo domain: {domain!r}")
    results: dict[str, Any] = {}
    if domain in ("primary-cv", "both"):
        results["primary_cv"] = seed_primary_cv(
            session,
            store,
            actor,
            create_new_workflow=create_new_workflow,
        )
    if domain in ("secondary-detection", "both"):
        results["secondary_detection"] = seed_secondary_detection(
            session,
            store,
            actor,
            create_new_workflow=create_new_workflow,
        )
    return results

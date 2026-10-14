import hashlib
import importlib.util
from collections.abc import Iterable
from pathlib import Path

from ai_lifecycle.plugin_management.errors import PluginArtifactIntegrityError
from ai_lifecycle.plugin_management.loader import LocalPythonPluginLoader

_HASH_FORMAT_PREFIX = b"ai-lifecycle-plugin-artifact-v1\x00"


def compute_path_sha256(path: Path) -> str:
    root = path.resolve()

    if root.is_file():
        if root.suffix == ".pyc":
            raise ValueError("compiled Python files are not valid artifact roots")

        files = [root]
        relative_root = root.parent
    elif root.is_dir():
        files = sorted(
            (
                candidate
                for candidate in root.rglob("*")
                if candidate.is_file()
                and "__pycache__" not in candidate.relative_to(root).parts
                and candidate.suffix != ".pyc"
            ),
            key=lambda candidate: candidate.relative_to(root).as_posix(),
        )
        relative_root = root
    else:
        raise ValueError(f"artifact path does not exist: {root}")

    if not files:
        raise ValueError("artifact contains no hashable files")

    digest = hashlib.sha256()
    digest.update(_HASH_FORMAT_PREFIX)

    for file_path in files:
        relative_path = file_path.relative_to(relative_root).as_posix()
        relative_path_bytes = relative_path.encode("utf-8")
        content = file_path.read_bytes()

        digest.update(len(relative_path_bytes).to_bytes(8, byteorder="big"))
        digest.update(relative_path_bytes)
        digest.update(len(content).to_bytes(8, byteorder="big"))
        digest.update(content)

    return f"sha256:{digest.hexdigest()}"


class LocalPluginArtifactHasher:
    def __init__(
        self,
        loader: LocalPythonPluginLoader | None = None,
    ) -> None:
        self._loader = loader or LocalPythonPluginLoader()

    def hash_reference(self, artifact_ref: str) -> str:
        reference = self._loader.parse_reference(artifact_ref)

        try:
            spec = importlib.util.find_spec(reference.module_name)
        except (ImportError, AttributeError, ValueError) as exc:
            raise PluginArtifactIntegrityError(
                artifact_ref,
                f"module resolution failed: {exc}",
            ) from exc

        if spec is None:
            raise PluginArtifactIntegrityError(
                artifact_ref,
                "module could not be resolved",
            )

        artifact_path = self._resolve_artifact_path(
            artifact_ref,
            spec.origin,
            spec.submodule_search_locations,
        )

        try:
            return compute_path_sha256(artifact_path)
        except (OSError, ValueError) as exc:
            raise PluginArtifactIntegrityError(
                artifact_ref,
                str(exc),
            ) from exc

    @staticmethod
    def _resolve_artifact_path(
        artifact_ref: str,
        origin: str | None,
        search_locations: Iterable[str] | None,
    ) -> Path:
        if search_locations is not None:
            locations = list(search_locations)

            if len(locations) != 1:
                raise PluginArtifactIntegrityError(
                    artifact_ref,
                    "plugin package must resolve to exactly one local location",
                )

            return Path(locations[0])

        if origin is None:
            raise PluginArtifactIntegrityError(
                artifact_ref,
                "plugin module has no local source location",
            )

        return Path(origin)

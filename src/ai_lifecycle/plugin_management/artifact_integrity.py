import hashlib
import importlib
import importlib.machinery
import os
import stat
import sys
from pathlib import Path

from ai_lifecycle.plugin_management.errors import PluginArtifactIntegrityError
from ai_lifecycle.plugin_management.loader import (
    LocalPythonPluginLoader,
    _is_link_or_junction_stat,
)

_HASH_FORMAT_PREFIX = b"ai-lifecycle-plugin-artifact-v1\x00"
_CHUNK_SIZE = 64 * 1024
_O_BINARY = getattr(os, "O_BINARY", 0)
_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)


def _stat_identity(info: os.stat_result) -> tuple[int, int, int, int, int]:
    return (info.st_mode, info.st_size, info.st_mtime_ns, info.st_ino, info.st_dev)


def _norm_real_path(path: Path) -> str:
    return os.path.normcase(os.path.realpath(path))


def _read_regular_file_bytes(path: Path) -> bytes:
    pre_info = os.lstat(path)
    if _is_link_or_junction_stat(pre_info):
        raise ValueError("artifact file must not be a symlink or junction")
    if not stat.S_ISREG(pre_info.st_mode):
        raise ValueError("artifact entry is not a regular file")

    fd = os.open(path, os.O_RDONLY | _O_BINARY | _O_NOFOLLOW)
    try:
        open_info = os.fstat(fd)
        if not stat.S_ISREG(open_info.st_mode) or _stat_identity(open_info) != _stat_identity(
            pre_info
        ):
            raise ValueError("artifact file changed or is not a regular file during open")
        chunks: list[bytes] = []
        while True:
            chunk = os.read(fd, _CHUNK_SIZE)
            if not chunk:
                break
            chunks.append(chunk)
        post_fd_info = os.fstat(fd)
        post_path_info = os.lstat(path)
        if (
            _is_link_or_junction_stat(post_path_info)
            or _stat_identity(post_fd_info) != _stat_identity(open_info)
            or _stat_identity(post_path_info) != _stat_identity(open_info)
        ):
            raise ValueError("artifact file changed during hashing")
        return b"".join(chunks)
    finally:
        os.close(fd)


def compute_path_sha256(path: Path) -> str:
    root_info = os.lstat(path)
    if _is_link_or_junction_stat(root_info):
        raise ValueError("artifact path must not be a symlink or junction")

    entries: list[tuple[str, Path]] = []
    if stat.S_ISREG(root_info.st_mode):
        if path.suffix == ".pyc":
            raise ValueError("compiled Python files are not valid artifact roots")
        entries.append((path.name, path))
    elif stat.S_ISDIR(root_info.st_mode):
        resolved_root = path.resolve(strict=True)
        stack: list[Path] = [resolved_root]
        while stack:
            current_dir = stack.pop()
            with os.scandir(current_dir) as directory_entries:
                for entry in directory_entries:
                    entry_path = Path(entry.path)
                    entry_info = os.lstat(entry_path)
                    if _is_link_or_junction_stat(entry_info):
                        raise ValueError("artifact tree must not contain symlinks or junctions")
                    if stat.S_ISDIR(entry_info.st_mode):
                        if entry.name == "__pycache__":
                            continue
                        resolved_sub = entry_path.resolve(strict=True)
                        if not resolved_sub.is_relative_to(resolved_root):
                            raise ValueError("artifact subdirectory escapes artifact root")
                        stack.append(resolved_sub)
                    elif stat.S_ISREG(entry_info.st_mode):
                        if entry.name.endswith(".pyc"):
                            continue
                        rel_posix = entry_path.relative_to(resolved_root).as_posix()
                        entries.append((rel_posix, entry_path))
                    else:
                        raise ValueError("artifact tree contains unsupported non-regular entry")
        if not entries:
            raise ValueError(f"artifact path contains no hashable files: {path}")
        entries.sort(key=lambda item: item[0])
    else:
        raise ValueError(f"artifact path is neither a regular file nor directory: {path}")

    digest = hashlib.sha256()
    digest.update(_HASH_FORMAT_PREFIX)

    for relative_path, file_path in entries:
        relative_path_bytes = relative_path.encode("utf-8")
        content = _read_regular_file_bytes(file_path)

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
        artifact_path = self._resolve_artifact_path_without_import(
            artifact_ref,
            reference.module_name,
        )

        try:
            return compute_path_sha256(artifact_path)
        except (OSError, ValueError) as exc:
            raise PluginArtifactIntegrityError(
                artifact_ref,
                str(exc),
            ) from exc

    @staticmethod
    def _require_safe_dir(artifact_ref: str, path: Path, label: str) -> Path:
        try:
            info = os.lstat(path)
        except OSError as exc:
            raise PluginArtifactIntegrityError(
                artifact_ref,
                f"failed to inspect {label}: {exc}",
            ) from exc
        if _is_link_or_junction_stat(info) or not stat.S_ISDIR(info.st_mode):
            raise PluginArtifactIntegrityError(
                artifact_ref,
                f"{label} must be an ordinary directory",
            )
        try:
            return path.resolve(strict=True)
        except OSError as exc:
            raise PluginArtifactIntegrityError(
                artifact_ref,
                f"failed to resolve {label}: {exc}",
            ) from exc

    @staticmethod
    def _require_safe_py_file(artifact_ref: str, path: Path, label: str) -> Path:
        if path.suffix != ".py":
            raise PluginArtifactIntegrityError(
                artifact_ref,
                f"{label} must be a local Python .py source file",
            )
        try:
            info = os.lstat(path)
        except OSError as exc:
            raise PluginArtifactIntegrityError(
                artifact_ref,
                f"failed to inspect {label}: {exc}",
            ) from exc
        if _is_link_or_junction_stat(info) or not stat.S_ISREG(info.st_mode):
            raise PluginArtifactIntegrityError(
                artifact_ref,
                f"{label} must be an ordinary regular .py source file",
            )
        try:
            return path.resolve(strict=True)
        except OSError as exc:
            raise PluginArtifactIntegrityError(
                artifact_ref,
                f"failed to resolve {label}: {exc}",
            ) from exc

    @classmethod
    def _resolve_artifact_path_without_import(
        cls,
        artifact_ref: str,
        module_name: str,
    ) -> Path:
        importlib.invalidate_caches()
        parts = module_name.split(".")
        namespace_name = parts[0]
        pkg_segment = parts[1]
        pkg_fullname = f"{namespace_name}.{pkg_segment}"

        unique_sys_entries: list[str] = []
        seen_entries: set[str] = set()
        for raw_entry in sys.path:
            normalized_entry = raw_entry if raw_entry != "" else os.getcwd()
            key = os.path.normcase(normalized_entry)
            if key not in seen_entries:
                seen_entries.add(key)
                unique_sys_entries.append(normalized_entry)

        raw_ns_locations: list[str] = []
        for entry in unique_sys_entries:
            entry_spec = importlib.machinery.PathFinder.find_spec(namespace_name, [entry])
            if entry_spec is not None:
                if entry_spec.submodule_search_locations is None:
                    raise PluginArtifactIntegrityError(
                        artifact_ref,
                        "plugin namespace resolved to non-package module",
                    )
                raw_ns_locations.extend(entry_spec.submodule_search_locations)

        active_raw_locations: list[str]
        if namespace_name in sys.modules:
            ns_mod = sys.modules[namespace_name]
            mod_path = getattr(ns_mod, "__path__", None)
            if mod_path is None:
                raise PluginArtifactIntegrityError(
                    artifact_ref,
                    "cached plugin namespace in sys.modules has no __path__",
                )
            active_raw_locations = list(mod_path)
            raw_ns_locations.extend(active_raw_locations)
        else:
            first_spec = importlib.machinery.PathFinder.find_spec(namespace_name, sys.path)
            if first_spec is None:
                active_raw_locations = []
            elif first_spec.submodule_search_locations is None:
                raise PluginArtifactIntegrityError(
                    artifact_ref,
                    "plugin namespace resolved to non-package module",
                )
            else:
                active_raw_locations = list(first_spec.submodule_search_locations)

        active_ns_real_paths: set[str] = set()
        for loc in active_raw_locations:
            resolved_loc = cls._require_safe_dir(
                artifact_ref, Path(loc), "active plugin namespace directory"
            )
            active_ns_real_paths.add(_norm_real_path(resolved_loc))

        ns_locations: list[Path] = []
        seen_ns_real: set[str] = set()
        for loc in raw_ns_locations:
            resolved_loc = cls._require_safe_dir(
                artifact_ref, Path(loc), "plugin namespace directory"
            )
            norm = _norm_real_path(resolved_loc)
            if norm not in seen_ns_real:
                seen_ns_real.add(norm)
                ns_locations.append(resolved_loc)

        if not ns_locations:
            raise PluginArtifactIntegrityError(
                artifact_ref,
                "module could not be resolved",
            )

        matches: dict[str, tuple[Path, importlib.machinery.ModuleSpec]] = {}
        for ns_loc in ns_locations:
            candidate_spec = importlib.machinery.PathFinder.find_spec(pkg_fullname, [str(ns_loc)])
            if candidate_spec is None:
                continue
            if candidate_spec.origin is not None and candidate_spec.origin != "namespace":
                match_key = _norm_real_path(Path(candidate_spec.origin))
            elif candidate_spec.submodule_search_locations is not None:
                match_key = "|".join(
                    _norm_real_path(Path(item))
                    for item in candidate_spec.submodule_search_locations
                )
            else:
                match_key = f"nonlocal:{ns_loc}"
            matches.setdefault(match_key, (ns_loc, candidate_spec))

        if not matches:
            raise PluginArtifactIntegrityError(
                artifact_ref,
                "module could not be resolved",
            )

        if len(matches) > 1:
            raise PluginArtifactIntegrityError(
                artifact_ref,
                "plugin package resolved ambiguously across multiple sys.path locations",
            )

        winning_loc, pkg_spec = next(iter(matches.values()))
        if _norm_real_path(winning_loc) not in active_ns_real_paths:
            raise PluginArtifactIntegrityError(
                artifact_ref,
                "plugin package is shadowed by another plugin namespace location on sys.path",
            )

        if (
            not isinstance(pkg_spec.loader, importlib.machinery.SourceFileLoader)
            or not isinstance(pkg_spec.origin, str)
            or not pkg_spec.origin
        ):
            raise PluginArtifactIntegrityError(
                artifact_ref,
                "plugin package must use a local Python SourceFileLoader",
            )

        resolved_pkg_origin = cls._require_safe_py_file(
            artifact_ref, Path(pkg_spec.origin), "plugin package origin"
        )
        expected_origins: dict[str, Path] = {pkg_fullname: resolved_pkg_origin}
        expected_dirs: dict[str, Path] = {}

        if pkg_spec.submodule_search_locations is not None:
            pkg_locs = list(pkg_spec.submodule_search_locations)
            if len(pkg_locs) != 1:
                raise PluginArtifactIntegrityError(
                    artifact_ref,
                    "plugin package must resolve to exactly one local location",
                )
            artifact_root = cls._require_safe_dir(
                artifact_ref, Path(pkg_locs[0]), "plugin package directory"
            )
            if resolved_pkg_origin.parent != artifact_root:
                raise PluginArtifactIntegrityError(
                    artifact_ref,
                    "plugin package origin does not reside in its package directory",
                )
            expected_dirs[pkg_fullname] = artifact_root
        else:
            if len(parts) > 2:
                raise PluginArtifactIntegrityError(
                    artifact_ref,
                    "submodule reference requires a package directory",
                )
            artifact_root = resolved_pkg_origin

        if len(parts) > 2:
            cur_dir = artifact_root
            dotted = pkg_fullname
            for idx, segment in enumerate(parts[2:]):
                dotted = f"{dotted}.{segment}"
                sub_spec = importlib.machinery.PathFinder.find_spec(dotted, [str(cur_dir)])
                if sub_spec is None:
                    raise PluginArtifactIntegrityError(
                        artifact_ref,
                        f"submodule could not be resolved: {dotted}",
                    )
                if (
                    not isinstance(sub_spec.loader, importlib.machinery.SourceFileLoader)
                    or not isinstance(sub_spec.origin, str)
                    or not sub_spec.origin
                ):
                    raise PluginArtifactIntegrityError(
                        artifact_ref,
                        f"submodule must use a local Python SourceFileLoader: {dotted}",
                    )
                resolved_sub_origin = cls._require_safe_py_file(
                    artifact_ref, Path(sub_spec.origin), f"submodule origin ({dotted})"
                )
                if not resolved_sub_origin.is_relative_to(artifact_root):
                    raise PluginArtifactIntegrityError(
                        artifact_ref,
                        f"submodule origin escapes top-level plugin package: {dotted}",
                    )
                expected_origins[dotted] = resolved_sub_origin

                is_last = idx == len(parts) - 3
                if sub_spec.submodule_search_locations is not None:
                    sub_locs = list(sub_spec.submodule_search_locations)
                    if len(sub_locs) != 1:
                        raise PluginArtifactIntegrityError(
                            artifact_ref,
                            f"subpackage must resolve to exactly one local location: {dotted}",
                        )
                    sub_dir = cls._require_safe_dir(
                        artifact_ref, Path(sub_locs[0]), f"subpackage directory ({dotted})"
                    )
                    if (
                        not sub_dir.is_relative_to(artifact_root)
                        or resolved_sub_origin.parent != sub_dir
                    ):
                        raise PluginArtifactIntegrityError(
                            artifact_ref,
                            f"subpackage escapes top-level plugin package: {dotted}",
                        )
                    expected_dirs[dotted] = sub_dir
                    cur_dir = sub_dir
                elif not is_last:
                    raise PluginArtifactIntegrityError(
                        artifact_ref,
                        f"intermediate module is not a package: {dotted}",
                    )

        for dotted_prefix, expected_origin in expected_origins.items():
            if dotted_prefix in sys.modules:
                cached_mod = sys.modules[dotted_prefix]
                cached_file = getattr(cached_mod, "__file__", None)
                if not isinstance(cached_file, str) or not cached_file:
                    raise PluginArtifactIntegrityError(
                        artifact_ref,
                        "cached module in sys.modules does not match verified artifact root",
                    )
                resolved_cached = cls._require_safe_py_file(
                    artifact_ref, Path(cached_file), f"cached module ({dotted_prefix})"
                )
                if resolved_cached != expected_origin:
                    raise PluginArtifactIntegrityError(
                        artifact_ref,
                        "cached module in sys.modules does not match verified artifact root",
                    )
                if dotted_prefix in expected_dirs:
                    cached_paths = getattr(cached_mod, "__path__", None)
                    if cached_paths is None:
                        raise PluginArtifactIntegrityError(
                            artifact_ref,
                            "cached module in sys.modules does not match verified artifact root",
                        )
                    cached_path_list = list(cached_paths)
                    if (
                        len(cached_path_list) != 1
                        or cls._require_safe_dir(
                            artifact_ref,
                            Path(cached_path_list[0]),
                            f"cached package path ({dotted_prefix})",
                        )
                        != expected_dirs[dotted_prefix]
                    ):
                        raise PluginArtifactIntegrityError(
                            artifact_ref,
                            "cached module in sys.modules does not match verified artifact root",
                        )

        return artifact_root

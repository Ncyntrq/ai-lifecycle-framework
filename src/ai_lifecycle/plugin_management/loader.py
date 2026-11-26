import importlib
import importlib.machinery
import os
import stat
import sys
from dataclasses import dataclass
from pathlib import Path

from ai_lifecycle.plugin_management.errors import (
    InvalidPluginArtifactReferenceError,
    PluginArtifactLoadError,
)

_IO_REPARSE_TAG_SYMLINK = getattr(stat, "IO_REPARSE_TAG_SYMLINK", 0xA000000C)
_IO_REPARSE_TAG_MOUNT_POINT = getattr(stat, "IO_REPARSE_TAG_MOUNT_POINT", 0xA0000003)


def _is_link_or_junction_stat(info: os.stat_result) -> bool:
    if stat.S_ISLNK(info.st_mode):
        return True
    reparse_tag = getattr(info, "st_reparse_tag", 0)
    return reparse_tag in (_IO_REPARSE_TAG_SYMLINK, _IO_REPARSE_TAG_MOUNT_POINT)


@dataclass(frozen=True, slots=True)
class LocalPythonPluginReference:
    module_name: str
    attribute_name: str


class LocalPythonPluginLoader:
    _SCHEME = "python://"
    _ALLOWED_NAMESPACE = "ai_lifecycle_plugins"

    def parse_reference(
        self,
        artifact_ref: str,
    ) -> LocalPythonPluginReference:
        if not artifact_ref.startswith(self._SCHEME):
            raise InvalidPluginArtifactReferenceError(
                artifact_ref,
                "reference must use the python:// scheme",
            )

        target = artifact_ref[len(self._SCHEME) :]

        if target.count(":") != 1:
            raise InvalidPluginArtifactReferenceError(
                artifact_ref,
                "reference must have the form python://module:attribute",
            )

        module_name, attribute_name = target.split(":", maxsplit=1)

        if not module_name or not attribute_name:
            raise InvalidPluginArtifactReferenceError(
                artifact_ref,
                "module and attribute must both be present",
            )

        if not self._is_valid_module_name(module_name):
            raise InvalidPluginArtifactReferenceError(
                artifact_ref,
                "module name is not a valid Python module path",
            )

        if not attribute_name.isidentifier():
            raise InvalidPluginArtifactReferenceError(
                artifact_ref,
                "attribute name is not a valid Python identifier",
            )

        if not self._is_allowed_module(module_name):
            raise InvalidPluginArtifactReferenceError(
                artifact_ref,
                "module is outside the allowed plugin namespace",
            )

        return LocalPythonPluginReference(
            module_name=module_name,
            attribute_name=attribute_name,
        )

    def load(self, artifact_ref: str) -> object:
        reference = self.parse_reference(artifact_ref)

        try:
            module = importlib.import_module(reference.module_name)
        except Exception as exc:
            raise PluginArtifactLoadError(
                artifact_ref,
                f"module import failed: {exc}",
            ) from exc

        self._verify_loaded_module_origin(artifact_ref, reference.module_name, module)

        try:
            return getattr(module, reference.attribute_name)
        except AttributeError as exc:
            raise PluginArtifactLoadError(
                artifact_ref,
                (f"module does not expose attribute {reference.attribute_name!r}"),
            ) from exc

    @classmethod
    def _verify_loaded_module_origin(
        cls,
        artifact_ref: str,
        module_name: str,
        module: object,
    ) -> None:
        spec = getattr(module, "__spec__", None)
        if (
            spec is None
            or not isinstance(spec.loader, importlib.machinery.SourceFileLoader)
            or not isinstance(spec.origin, str)
            or not spec.origin
            or not spec.origin.endswith(".py")
        ):
            raise PluginArtifactLoadError(
                artifact_ref,
                "loaded plugin module must use a local Python SourceFileLoader",
            )

        module_file = getattr(module, "__file__", None)
        if not isinstance(module_file, str) or not module_file or not module_file.endswith(".py"):
            raise PluginArtifactLoadError(
                artifact_ref,
                "loaded plugin module must have a local .py source file",
            )

        try:
            file_info = os.lstat(module_file)
            if _is_link_or_junction_stat(file_info) or not stat.S_ISREG(file_info.st_mode):
                raise PluginArtifactLoadError(
                    artifact_ref,
                    "loaded plugin module source must be an ordinary regular file",
                )
            resolved_file = Path(module_file).resolve(strict=True)
            origin_info = os.lstat(spec.origin)
            if _is_link_or_junction_stat(origin_info) or not stat.S_ISREG(origin_info.st_mode):
                raise PluginArtifactLoadError(
                    artifact_ref,
                    "loaded plugin module __spec__.origin must be an ordinary regular file",
                )
            if Path(spec.origin).resolve(strict=True) != resolved_file:
                raise PluginArtifactLoadError(
                    artifact_ref,
                    "loaded plugin module __file__ does not match __spec__.origin",
                )

            parts = module_name.split(".")
            pkg_name = parts[1]
            top_pkg_name = f"{parts[0]}.{pkg_name}"
            top_pkg_mod = sys.modules.get(top_pkg_name)
            if top_pkg_mod is None:
                raise PluginArtifactLoadError(
                    artifact_ref,
                    "top-level plugin package is not loaded in sys.modules",
                )
            top_spec = getattr(top_pkg_mod, "__spec__", None)
            top_file = getattr(top_pkg_mod, "__file__", None)
            if (
                top_spec is None
                or not isinstance(top_spec.loader, importlib.machinery.SourceFileLoader)
                or not isinstance(top_spec.origin, str)
                or not top_spec.origin
                or not top_spec.origin.endswith(".py")
                or not isinstance(top_file, str)
                or not top_file
                or not top_file.endswith(".py")
            ):
                raise PluginArtifactLoadError(
                    artifact_ref,
                    "top-level plugin package must use a local Python SourceFileLoader",
                )
            top_file_info = os.lstat(top_file)
            if _is_link_or_junction_stat(top_file_info) or not stat.S_ISREG(top_file_info.st_mode):
                raise PluginArtifactLoadError(
                    artifact_ref,
                    "top-level plugin package source must be an ordinary regular file",
                )
            resolved_top_file = Path(top_file).resolve(strict=True)
            top_origin_info = os.lstat(top_spec.origin)
            if _is_link_or_junction_stat(top_origin_info) or not stat.S_ISREG(
                top_origin_info.st_mode
            ):
                raise PluginArtifactLoadError(
                    artifact_ref,
                    "top-level plugin package __spec__.origin must be an ordinary regular file",
                )
            if Path(top_spec.origin).resolve(strict=True) != resolved_top_file:
                raise PluginArtifactLoadError(
                    artifact_ref,
                    "top-level plugin package __file__ does not match __spec__.origin",
                )

            ns_mod = sys.modules.get(cls._ALLOWED_NAMESPACE)
            ns_raw_paths = list(getattr(ns_mod, "__path__", ())) if ns_mod is not None else []
            resolved_ns_roots: list[Path] = []
            for ns_loc in ns_raw_paths:
                ns_info = os.lstat(ns_loc)
                if _is_link_or_junction_stat(ns_info) or not stat.S_ISDIR(ns_info.st_mode):
                    raise PluginArtifactLoadError(
                        artifact_ref,
                        "plugin namespace directory must be an ordinary directory",
                    )
                resolved_ns_roots.append(Path(ns_loc).resolve(strict=True))
            if not resolved_ns_roots:
                raise PluginArtifactLoadError(
                    artifact_ref,
                    "loaded plugin module does not reside inside verified plugin namespace root",
                )

            if top_spec.submodule_search_locations is not None:
                matched_ns_root = next(
                    (
                        ns_root
                        for ns_root in resolved_ns_roots
                        if resolved_top_file == (ns_root / pkg_name / "__init__.py")
                    ),
                    None,
                )
                if matched_ns_root is None:
                    raise PluginArtifactLoadError(
                        artifact_ref,
                        (
                            "loaded plugin module does not reside inside "
                            "verified plugin namespace root"
                        ),
                    )
                matched_pkg_dir = matched_ns_root / pkg_name
                top_locs = list(top_spec.submodule_search_locations)
                if len(top_locs) != 1:
                    raise PluginArtifactLoadError(
                        artifact_ref,
                        "top-level plugin package must resolve to one local directory",
                    )
                for top_loc in top_locs:
                    top_dir_info = os.lstat(top_loc)
                    if _is_link_or_junction_stat(top_dir_info) or not stat.S_ISDIR(
                        top_dir_info.st_mode
                    ):
                        raise PluginArtifactLoadError(
                            artifact_ref,
                            "top-level plugin package directory must be an ordinary directory",
                        )
                    if Path(top_loc).resolve(strict=True) != matched_pkg_dir:
                        raise PluginArtifactLoadError(
                            artifact_ref,
                            (
                                "top-level plugin package directory does not match "
                                "verified plugin namespace root"
                            ),
                        )
                top_mod_paths = getattr(top_pkg_mod, "__path__", None)
                if top_mod_paths is None:
                    raise PluginArtifactLoadError(
                        artifact_ref,
                        "top-level plugin package must expose __path__",
                    )
                top_mod_path_list = list(top_mod_paths)
                if len(top_mod_path_list) != 1:
                    raise PluginArtifactLoadError(
                        artifact_ref,
                        "top-level plugin package must resolve to one local directory",
                    )
                for top_mod_loc in top_mod_path_list:
                    top_mod_dir_info = os.lstat(top_mod_loc)
                    if _is_link_or_junction_stat(top_mod_dir_info) or not stat.S_ISDIR(
                        top_mod_dir_info.st_mode
                    ):
                        raise PluginArtifactLoadError(
                            artifact_ref,
                            "top-level plugin package directory must be an ordinary directory",
                        )
                    if Path(top_mod_loc).resolve(strict=True) != matched_pkg_dir:
                        raise PluginArtifactLoadError(
                            artifact_ref,
                            (
                                "top-level plugin package directory does not match "
                                "verified plugin namespace root"
                            ),
                        )

                if len(parts) == 2:
                    if resolved_file != resolved_top_file:
                        raise PluginArtifactLoadError(
                            artifact_ref,
                            "loaded plugin module does not match top-level plugin source file",
                        )
                else:
                    if not resolved_file.is_relative_to(matched_pkg_dir):
                        raise PluginArtifactLoadError(
                            artifact_ref,
                            (
                                "loaded plugin module does not reside inside "
                                "verified plugin package root"
                            ),
                        )
                    if spec.submodule_search_locations is not None:
                        expected_sub_dir = matched_pkg_dir.joinpath(*parts[2:])
                        expected_sub_file = expected_sub_dir / "__init__.py"
                        sub_locs = list(spec.submodule_search_locations)
                        if len(sub_locs) != 1:
                            raise PluginArtifactLoadError(
                                artifact_ref,
                                "loaded plugin subpackage must resolve to one local directory",
                            )
                        for sub_loc in sub_locs:
                            sub_dir_info = os.lstat(sub_loc)
                            if _is_link_or_junction_stat(sub_dir_info) or not stat.S_ISDIR(
                                sub_dir_info.st_mode
                            ):
                                raise PluginArtifactLoadError(
                                    artifact_ref,
                                    (
                                        "loaded plugin subpackage directory must be "
                                        "an ordinary directory"
                                    ),
                                )
                            if Path(sub_loc).resolve(strict=True) != expected_sub_dir:
                                raise PluginArtifactLoadError(
                                    artifact_ref,
                                    (
                                        "loaded plugin subpackage does not match "
                                        "verified plugin package root"
                                    ),
                                )
                    else:
                        expected_sub_file = matched_pkg_dir.joinpath(
                            *parts[2:-1], f"{parts[-1]}.py"
                        )
                    if resolved_file != expected_sub_file:
                        raise PluginArtifactLoadError(
                            artifact_ref,
                            (
                                "loaded plugin submodule does not match expected path "
                                "inside verified plugin package root"
                            ),
                        )
            else:
                if len(parts) > 2:
                    raise PluginArtifactLoadError(
                        artifact_ref,
                        "submodule reference requires a package directory",
                    )
                if not any(
                    resolved_top_file == (ns_root / f"{pkg_name}.py")
                    for ns_root in resolved_ns_roots
                ):
                    raise PluginArtifactLoadError(
                        artifact_ref,
                        (
                            "loaded plugin module does not reside inside "
                            "verified plugin namespace root"
                        ),
                    )
                if resolved_file != resolved_top_file:
                    raise PluginArtifactLoadError(
                        artifact_ref,
                        "loaded plugin module does not match top-level plugin source file",
                    )
        except PluginArtifactLoadError:
            raise
        except OSError as exc:
            raise PluginArtifactLoadError(
                artifact_ref,
                f"loaded plugin module origin verification failed: {exc}",
            ) from exc

    def _is_allowed_module(self, module_name: str) -> bool:
        return module_name.startswith(f"{self._ALLOWED_NAMESPACE}.")

    @staticmethod
    def _is_valid_module_name(module_name: str) -> bool:
        return all(component.isidentifier() for component in module_name.split("."))

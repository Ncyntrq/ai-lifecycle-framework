import importlib
from dataclasses import dataclass

from ai_lifecycle.plugin_management.errors import (
    InvalidPluginArtifactReferenceError,
    PluginArtifactLoadError,
)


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

        try:
            return getattr(module, reference.attribute_name)
        except AttributeError as exc:
            raise PluginArtifactLoadError(
                artifact_ref,
                (f"module does not expose attribute {reference.attribute_name!r}"),
            ) from exc

    def _is_allowed_module(self, module_name: str) -> bool:
        return module_name == self._ALLOWED_NAMESPACE or module_name.startswith(
            f"{self._ALLOWED_NAMESPACE}."
        )

    @staticmethod
    def _is_valid_module_name(module_name: str) -> bool:
        return all(component.isidentifier() for component in module_name.split("."))

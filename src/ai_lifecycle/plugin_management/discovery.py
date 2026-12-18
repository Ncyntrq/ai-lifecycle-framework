"""Dynamic local plugin discovery and pre-registration inspection.

Uses importlib spec scanning (never statically importing concrete plugins)
to discover installed ``ai_lifecycle_plugins`` packages and compute their
exact metadata and SHA-256 package hashes for Admin inspection.
"""

from __future__ import annotations

import importlib.metadata
import importlib.util
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from ai_lifecycle.domain_contract import DomainPlugin, PluginCapability
from ai_lifecycle.plugin_management.artifact_integrity import LocalPluginArtifactHasher
from ai_lifecycle.plugin_management.errors import (
    InvalidPluginRegistrationError,
    PluginArtifactLoadError,
)
from ai_lifecycle.plugin_management.loader import LocalPythonPluginLoader

_PLUGIN_NAMESPACE = "ai_lifecycle_plugins"
_DEMO_DOMAIN_TYPES: frozenset[str] = frozenset({"test", "test-local"})


class AvailablePluginDescriptor(BaseModel):
    """Read-only descriptor of a discoverable local domain plugin."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    plugin_id: str
    version: str
    name: str
    domain_type: str
    capabilities: tuple[PluginCapability, ...]
    artifact_ref: str
    artifact_hash: str
    is_demo: bool
    already_registered: bool = False


class PluginDiscoveryService:
    """Discover and inspect installed domain plugins without static imports."""

    def __init__(
        self,
        loader: LocalPythonPluginLoader | None = None,
        artifact_hasher: LocalPluginArtifactHasher | None = None,
    ) -> None:
        self._loader = loader or LocalPythonPluginLoader()
        self._artifact_hasher = artifact_hasher or LocalPluginArtifactHasher(self._loader)

    @staticmethod
    def _is_demo_plugin(plugin_id: str, domain_type: str) -> bool:
        return domain_type in _DEMO_DOMAIN_TYPES or plugin_id.endswith("-demo")

    def inspect_reference(
        self,
        artifact_ref: str,
        *,
        registered_pairs: set[tuple[str, str]] | None = None,
    ) -> AvailablePluginDescriptor:
        """Load and inspect a single plugin reference, returning exact metadata and hash."""
        artifact_hash = self._artifact_hasher.hash_reference(artifact_ref)
        loaded = self._loader.load(artifact_ref)
        if not isinstance(loaded, DomainPlugin):
            raise InvalidPluginRegistrationError(
                f"Loaded object at {artifact_ref!r} does not implement DomainPlugin"
            )
        meta = loaded.metadata
        pair = (meta.plugin_id, meta.version)
        return AvailablePluginDescriptor(
            plugin_id=meta.plugin_id,
            version=meta.version,
            name=meta.name,
            domain_type=meta.domain_type,
            capabilities=tuple(sorted(meta.capabilities, key=lambda cap: cap.value)),
            artifact_ref=artifact_ref,
            artifact_hash=artifact_hash,
            is_demo=self._is_demo_plugin(meta.plugin_id, meta.domain_type),
            already_registered=(pair in registered_pairs) if registered_pairs else False,
        )

    def _candidate_references(self) -> list[str]:
        refs: list[str] = []
        seen: set[str] = set()

        spec = importlib.util.find_spec(_PLUGIN_NAMESPACE)
        if spec is not None and spec.submodule_search_locations is not None:
            for location in spec.submodule_search_locations:
                root = Path(location)
                if not root.is_dir():
                    continue
                for entry in sorted(root.iterdir(), key=lambda p: p.name):
                    if not entry.is_dir() or entry.name.startswith("_"):
                        continue
                    if not (entry / "__init__.py").is_file():
                        continue
                    ref = f"python://{_PLUGIN_NAMESPACE}.{entry.name}:plugin"
                    if ref not in seen:
                        seen.add(ref)
                        refs.append(ref)

        for ep in importlib.metadata.entry_points(group="ai_lifecycle.plugins"):
            value = ep.value.strip()
            ref = value if value.startswith("python://") else f"python://{value}"
            if ref not in seen:
                seen.add(ref)
                refs.append(ref)

        return refs

    def discover_available(
        self,
        *,
        include_demo: bool = False,
        registered_pairs: set[tuple[str, str]] | None = None,
    ) -> tuple[AvailablePluginDescriptor, ...]:
        """Scan installed plugin packages and return verified descriptors."""
        descriptors: list[AvailablePluginDescriptor] = []
        for ref in self._candidate_references():
            try:
                descriptor = self.inspect_reference(ref, registered_pairs=registered_pairs)
            except (InvalidPluginRegistrationError, PluginArtifactLoadError):
                continue
            if not include_demo and descriptor.is_demo:
                continue
            descriptors.append(descriptor)

        descriptors.sort(key=lambda d: (d.plugin_id, d.version, d.artifact_ref))
        return tuple(descriptors)

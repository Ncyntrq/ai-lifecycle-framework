"""Primary CV classification plugin package v1.0.1.

Entrypoint: ``python://ai_lifecycle_plugins.primary_cv_v1_0_1:plugin``
Plugin ID:  ``primary-cv-classifier``
Version:    ``1.0.1``
Domain:     ``computer_vision_classification``
"""

from .plugin import PrimaryCVPluginV101, plugin

__all__ = ["PrimaryCVPluginV101", "plugin"]

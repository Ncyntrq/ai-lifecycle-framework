"""Secondary 2D Bounding-Box Detection Plugin v1.0.2.

Entrypoint: ``python://ai_lifecycle_plugins.secondary_detection_v1_0_2:plugin``
Plugin ID:  ``secondary-bbox-detector``
Version:    ``1.0.2``
Domain:     ``object_detection_2d``
"""

from .plugin import SecondaryDetectionPluginV102, plugin

__all__ = ["SecondaryDetectionPluginV102", "plugin"]

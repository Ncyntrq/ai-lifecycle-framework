"""Secondary 2D Bounding-Box Detection Plugin v1.0.1.

Entrypoint: ``python://ai_lifecycle_plugins.secondary_detection_v1_0_1:plugin``
Plugin ID:  ``secondary-bbox-detector``
Version:    ``1.0.1``
Domain:     ``object_detection_2d``
"""

from .plugin import SecondaryDetectionPluginV101, plugin

__all__ = ["SecondaryDetectionPluginV101", "plugin"]

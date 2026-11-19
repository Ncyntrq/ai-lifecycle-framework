"""Secondary 2D Bounding-Box Detection Plugin — Phase XII.

Entrypoint: ``python://ai_lifecycle_plugins.secondary_detection:plugin``
Plugin ID:  ``secondary-bbox-detector``
Domain:     ``object_detection_2d``
"""

from .plugin import SecondaryDetectionPlugin

plugin = SecondaryDetectionPlugin()

__all__ = ["SecondaryDetectionPlugin", "plugin"]

"""Image feature extraction for the primary CV classification plugin v1.0.1.

All operations use Python 3.12 stdlib only (math). Every function is
deterministic and validates positive integer dimensions and maxval inputs.

Feature vector layout (all float, extracted from a grayscale raster):
  [spatial_grid_means...] + [spatial_grid_variances...] + [sobel_histogram...]

Default resize target: 16x16.
Default spatial grid: 4x4 (16 cells).
Default Sobel histogram: 8 bins.
"""

from __future__ import annotations

import math

_MAX_IMAGE_DIMENSION = 16_384


def _require_pos_int(value: int, name: str, *, max_value: int | None = None) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{name} must be a positive integer, got {value!r}")
    if max_value is not None and value > max_value:
        raise ValueError(f"{name} ({value}) exceeds maximum allowed ({max_value})")
    return value


# ---------------------------------------------------------------------------
# RGB -> luminance
# ---------------------------------------------------------------------------


def rgb_to_luminance(pixels: bytes, width: int, height: int) -> bytes:
    """Convert 8-bit RGB pixels to 8-bit grayscale luminance (ITU-R BT.601)."""
    w = _require_pos_int(width, "rgb_to_luminance.width", max_value=_MAX_IMAGE_DIMENSION)
    h = _require_pos_int(height, "rgb_to_luminance.height", max_value=_MAX_IMAGE_DIMENSION)
    expected = w * h * 3
    if len(pixels) != expected:
        raise ValueError(f"rgb_to_luminance: expected {expected} bytes, got {len(pixels)}")
    gray = bytearray(w * h)
    for i in range(w * h):
        r = pixels[i * 3]
        g = pixels[i * 3 + 1]
        b = pixels[i * 3 + 2]
        gray[i] = int(0.299 * r + 0.587 * g + 0.114 * b + 0.5)
    return bytes(gray)


# ---------------------------------------------------------------------------
# Deterministic bilinear resize
# ---------------------------------------------------------------------------


def bilinear_resize(
    pixels: bytes,
    src_width: int,
    src_height: int,
    dst_width: int,
    dst_height: int,
) -> bytes:
    """Resize a grayscale image using deterministic bilinear interpolation."""
    sw = _require_pos_int(src_width, "bilinear_resize.src_width", max_value=_MAX_IMAGE_DIMENSION)
    sh = _require_pos_int(src_height, "bilinear_resize.src_height", max_value=_MAX_IMAGE_DIMENSION)
    dw = _require_pos_int(dst_width, "bilinear_resize.dst_width", max_value=_MAX_IMAGE_DIMENSION)
    dh = _require_pos_int(dst_height, "bilinear_resize.dst_height", max_value=_MAX_IMAGE_DIMENSION)

    if len(pixels) != sw * sh:
        raise ValueError(f"bilinear_resize: expected {sw * sh} bytes, got {len(pixels)}")
    out = bytearray(dw * dh)
    x_ratio = sw / dw if dw > 1 else 0.0
    y_ratio = sh / dh if dh > 1 else 0.0

    for dy in range(dh):
        for dx in range(dw):
            sx = (dx + 0.5) * x_ratio - 0.5 if dw > 1 else (sw - 1) / 2
            sy = (dy + 0.5) * y_ratio - 0.5 if dh > 1 else (sh - 1) / 2

            x0 = int(math.floor(sx))
            y0 = int(math.floor(sy))
            x1 = x0 + 1
            y1 = y0 + 1

            x0 = max(0, min(sw - 1, x0))
            x1 = max(0, min(sw - 1, x1))
            y0 = max(0, min(sh - 1, y0))
            y1 = max(0, min(sh - 1, y1))

            wx = sx - math.floor(sx)
            wy = sy - math.floor(sy)
            wx = max(0.0, min(1.0, wx))
            wy = max(0.0, min(1.0, wy))

            p00 = pixels[y0 * sw + x0]
            p10 = pixels[y0 * sw + x1]
            p01 = pixels[y1 * sw + x0]
            p11 = pixels[y1 * sw + x1]

            val = (
                p00 * (1 - wx) * (1 - wy)
                + p10 * wx * (1 - wy)
                + p01 * (1 - wx) * wy
                + p11 * wx * wy
            )
            out[dy * dw + dx] = int(val + 0.5)
    return bytes(out)


# ---------------------------------------------------------------------------
# Pixel normalization
# ---------------------------------------------------------------------------


def normalize_pixels(pixels: bytes, maxval: int = 255) -> list[float]:
    """Normalize pixel bytes to [0.0, 1.0]."""
    mv = _require_pos_int(maxval, "normalize_pixels.maxval")
    scale = 1.0 / mv
    return [p * scale for p in pixels]


# ---------------------------------------------------------------------------
# Feature extraction
# ---------------------------------------------------------------------------


def extract_features(
    pixels: bytes,
    width: int,
    height: int,
    target_height: int = 16,
    target_width: int = 16,
    grid_rows: int = 4,
    grid_cols: int = 4,
    sobel_bins: int = 8,
) -> list[float]:
    """Extract a deterministic fixed-length feature vector from a grayscale image."""
    w = _require_pos_int(width, "extract_features.width", max_value=_MAX_IMAGE_DIMENSION)
    h = _require_pos_int(height, "extract_features.height", max_value=_MAX_IMAGE_DIMENSION)
    th = _require_pos_int(
        target_height, "extract_features.target_height", max_value=_MAX_IMAGE_DIMENSION
    )
    tw = _require_pos_int(
        target_width, "extract_features.target_width", max_value=_MAX_IMAGE_DIMENSION
    )
    gr_n = _require_pos_int(grid_rows, "extract_features.grid_rows")
    gc_n = _require_pos_int(grid_cols, "extract_features.grid_cols")
    sb_n = _require_pos_int(sobel_bins, "extract_features.sobel_bins")

    resized = bilinear_resize(pixels, w, h, tw, th)
    normed = normalize_pixels(resized)

    # --- Spatial grid mean + variance ---
    cell_h = th / gr_n
    cell_w = tw / gc_n
    grid_means: list[float] = []
    grid_vars: list[float] = []

    for gr in range(gr_n):
        for gc in range(gc_n):
            r0 = int(gr * cell_h)
            r1 = int((gr + 1) * cell_h)
            c0 = int(gc * cell_w)
            c1 = int((gc + 1) * cell_w)
            r0 = max(0, min(th - 1, r0))
            r1 = max(r0 + 1, min(th, r1))
            c0 = max(0, min(tw - 1, c0))
            c1 = max(c0 + 1, min(tw, c1))

            vals: list[float] = []
            for r in range(r0, r1):
                for c in range(c0, c1):
                    vals.append(normed[r * tw + c])
            if vals:
                mean = sum(vals) / len(vals)
                var = sum((v - mean) ** 2 for v in vals) / len(vals)
            else:
                mean = 0.0
                var = 0.0
            grid_means.append(mean)
            grid_vars.append(var)

    # --- Sobel gradient histogram ---
    hist = [0.0] * sb_n
    total_mag = 0.0

    for r in range(th):
        for c in range(tw):
            left = normed[r * tw + max(0, c - 1)]
            right = normed[r * tw + min(tw - 1, c + 1)]
            gx = right - left
            top = normed[max(0, r - 1) * tw + c]
            bottom = normed[min(th - 1, r + 1) * tw + c]
            gy = bottom - top

            mag = math.sqrt(gx * gx + gy * gy)
            angle = math.atan2(abs(gy), abs(gx))
            angle_norm = (2 * angle) / math.pi
            bin_idx = int(angle_norm * sb_n)
            bin_idx = min(sb_n - 1, bin_idx)
            hist[bin_idx] += mag
            total_mag += mag

    if total_mag > 0.0:
        hist = [h_val / total_mag for h_val in hist]

    return grid_means + grid_vars + hist

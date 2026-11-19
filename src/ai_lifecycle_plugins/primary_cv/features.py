"""Image feature extraction for the primary CV classification plugin.

All operations use Python 3.12 stdlib only (math, struct).  Every function is
deterministic: given identical inputs it always produces identical outputs.

Feature vector layout (all float, extracted from a grayscale raster):
  [spatial_grid_means...] + [spatial_grid_variances...] + [sobel_histogram...]

Default resize target: 16x16.
Default spatial grid: 4x4 (16 cells).
Default Sobel histogram: 8 bins.
"""

from __future__ import annotations

import math

# ---------------------------------------------------------------------------
# RGB -> luminance
# ---------------------------------------------------------------------------


def rgb_to_luminance(pixels: bytes, width: int, height: int) -> bytes:
    """Convert 8-bit RGB pixels to 8-bit grayscale luminance.

    Uses ITU-R BT.601 coefficients: 0.299 R + 0.587 G + 0.114 B.

    Args:
        pixels: width * height * 3 bytes (R,G,B interleaved).
        width: image width in pixels.
        height: image height in pixels.

    Returns:
        width * height bytes (grayscale).
    """
    if len(pixels) != width * height * 3:
        raise ValueError(
            f"rgb_to_luminance: expected {width * height * 3} bytes, got {len(pixels)}"
        )
    gray = bytearray(width * height)
    for i in range(width * height):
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
    """Resize a grayscale image using deterministic bilinear interpolation.

    Args:
        pixels: src_width * src_height bytes.
        src_width, src_height: source dimensions.
        dst_width, dst_height: target dimensions.

    Returns:
        dst_width * dst_height bytes.
    """
    if len(pixels) != src_width * src_height:
        raise ValueError(
            f"bilinear_resize: expected {src_width * src_height} bytes, got {len(pixels)}"
        )
    out = bytearray(dst_width * dst_height)
    x_ratio = src_width / dst_width if dst_width > 1 else 0.0
    y_ratio = src_height / dst_height if dst_height > 1 else 0.0

    for dy in range(dst_height):
        for dx in range(dst_width):
            # Map dst pixel centre to src coordinate
            sx = (dx + 0.5) * x_ratio - 0.5 if dst_width > 1 else (src_width - 1) / 2
            sy = (dy + 0.5) * y_ratio - 0.5 if dst_height > 1 else (src_height - 1) / 2

            x0 = int(math.floor(sx))
            y0 = int(math.floor(sy))
            x1 = x0 + 1
            y1 = y0 + 1

            x0 = max(0, min(src_width - 1, x0))
            x1 = max(0, min(src_width - 1, x1))
            y0 = max(0, min(src_height - 1, y0))
            y1 = max(0, min(src_height - 1, y1))

            wx = sx - math.floor(sx)
            wy = sy - math.floor(sy)
            wx = max(0.0, min(1.0, wx))
            wy = max(0.0, min(1.0, wy))

            p00 = pixels[y0 * src_width + x0]
            p10 = pixels[y0 * src_width + x1]
            p01 = pixels[y1 * src_width + x0]
            p11 = pixels[y1 * src_width + x1]

            val = (
                p00 * (1 - wx) * (1 - wy)
                + p10 * wx * (1 - wy)
                + p01 * (1 - wx) * wy
                + p11 * wx * wy
            )
            out[dy * dst_width + dx] = int(val + 0.5)
    return bytes(out)


# ---------------------------------------------------------------------------
# Pixel normalization
# ---------------------------------------------------------------------------


def normalize_pixels(pixels: bytes, maxval: int = 255) -> list[float]:
    """Normalize pixel bytes to [0.0, 1.0].

    Args:
        pixels: raw uint8 pixel bytes.
        maxval: denominator (default 255).

    Returns:
        List of float values in [0.0, 1.0].
    """
    scale = 1.0 / maxval if maxval > 0 else 1.0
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
    """Extract a deterministic fixed-length feature vector from a grayscale image.

    Pipeline:
      1. Bilinear resize to (target_height, target_width).
      2. Normalize to [0.0, 1.0].
      3. Compute spatial grid cell mean and variance (grid_rows x grid_cols).
      4. Compute horizontal/vertical Sobel-like gradient magnitudes and
         accumulate them into a histogram (sobel_bins bins, angle [0, pi)).

    Returns:
        Feature vector of length grid_rows*grid_cols*2 + sobel_bins.
    """
    # Resize
    resized = bilinear_resize(pixels, width, height, target_width, target_height)
    normed = normalize_pixels(resized)

    tw = target_width
    th = target_height

    # --- Spatial grid mean + variance ---
    cell_h = th / grid_rows
    cell_w = tw / grid_cols
    grid_means: list[float] = []
    grid_vars: list[float] = []

    for gr in range(grid_rows):
        for gc in range(grid_cols):
            r0 = int(gr * cell_h)
            r1 = int((gr + 1) * cell_h)
            c0 = int(gc * cell_w)
            c1 = int((gc + 1) * cell_w)
            # Clamp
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
    # Approximate Gx = right - left, Gy = bottom - top (1-pixel diff)
    hist = [0.0] * sobel_bins
    total_mag = 0.0

    for r in range(th):
        for c in range(tw):
            # Gx: horizontal gradient
            left = normed[r * tw + max(0, c - 1)]
            right = normed[r * tw + min(tw - 1, c + 1)]
            gx = right - left
            # Gy: vertical gradient
            top = normed[max(0, r - 1) * tw + c]
            bottom = normed[min(th - 1, r + 1) * tw + c]
            gy = bottom - top

            mag = math.sqrt(gx * gx + gy * gy)
            angle = math.atan2(abs(gy), abs(gx))  # [0, pi/2]
            # Map angle [0, pi/2] -> [0, pi) by doubling
            angle_norm = (2 * angle) / math.pi  # [0, 1]
            bin_idx = int(angle_norm * sobel_bins)
            bin_idx = min(sobel_bins - 1, bin_idx)
            hist[bin_idx] += mag
            total_mag += mag

    # Normalize histogram
    if total_mag > 0.0:
        hist = [h / total_mag for h in hist]

    return grid_means + grid_vars + hist

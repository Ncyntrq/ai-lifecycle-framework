"""Binary PGM (P5) and PNG image parser/writer — 100% Python 3.12 stdlib.

Supports:
- PGM P5: maxval 1..255, positive width/height, exact width*height raster.
- PNG: 8-bit grayscale (color_type=0) and 8-bit RGB (color_type=2),
  non-interlaced, scanline filters 0..4 (None, Sub, Up, Average, Paeth),
  per-chunk CRC-32 verification, IDAT zlib decompression.
"""

from __future__ import annotations

import struct
import zlib
from dataclasses import dataclass
from typing import NamedTuple


class ImageBuffer(NamedTuple):
    """Decoded image data."""

    width: int
    height: int
    channels: int  # 1=grayscale, 3=RGB
    pixels: bytes  # row-major, channel-interleaved, one byte per channel


# ---------------------------------------------------------------------------
# PGM (P5 — binary grayscale)
# ---------------------------------------------------------------------------


def _read_pgm_token(data: bytes, pos: int) -> tuple[bytes, int]:
    """Skip whitespace/comments, return next whitespace-delimited token."""
    while pos < len(data) and (data[pos : pos + 1] in (b" ", b"\t", b"\r", b"\n")):
        pos += 1
    if pos < len(data) and data[pos : pos + 1] == b"#":
        while pos < len(data) and data[pos : pos + 1] != b"\n":
            pos += 1
        return _read_pgm_token(data, pos)
    start = pos
    while pos < len(data) and data[pos : pos + 1] not in (
        b" ",
        b"\t",
        b"\r",
        b"\n",
    ):
        pos += 1
    if start == pos:
        raise ValueError("Unexpected end of PGM header")
    return data[start:pos], pos


def read_pgm(data: bytes) -> ImageBuffer:
    """Parse a binary PGM (P5) byte string into an ImageBuffer."""
    pos = 0
    magic, pos = _read_pgm_token(data, pos)
    if magic != b"P5":
        raise ValueError(f"Not a binary PGM (P5); got magic={magic!r}")
    w_tok, pos = _read_pgm_token(data, pos)
    h_tok, pos = _read_pgm_token(data, pos)
    mv_tok, pos = _read_pgm_token(data, pos)
    width, height, maxval = int(w_tok), int(h_tok), int(mv_tok)
    if width <= 0 or height <= 0:
        raise ValueError(f"PGM dimensions must be positive; got {width}x{height}")
    if not (1 <= maxval <= 255):
        raise ValueError(f"PGM maxval must be 1..255; got {maxval}")
    # Skip exactly one whitespace byte after maxval
    if pos >= len(data):
        raise ValueError("PGM raster missing")
    pos += 1  # single whitespace separator
    expected = width * height
    raster = data[pos : pos + expected]
    if len(raster) != expected:
        raise ValueError(f"PGM raster length mismatch: expected {expected}, got {len(raster)}")
    return ImageBuffer(width=width, height=height, channels=1, pixels=raster)


def write_pgm(img: ImageBuffer) -> bytes:
    """Encode an ImageBuffer to binary PGM (P5) bytes."""
    if img.channels != 1:
        raise ValueError(f"write_pgm requires grayscale (channels=1), got {img.channels}")
    header = f"P5\n{img.width} {img.height}\n255\n".encode("ascii")
    return header + img.pixels


# ---------------------------------------------------------------------------
# PNG (8-bit grayscale or RGB, non-interlaced)
# ---------------------------------------------------------------------------

_PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
_PNG_IHDR = b"IHDR"
_PNG_IDAT = b"IDAT"
_PNG_IEND = b"IEND"


def _read_png_chunk(data: bytes, pos: int) -> tuple[bytes, bytes, int]:
    """Return (chunk_type, chunk_data, next_pos) and verify CRC."""
    if pos + 8 > len(data):
        raise ValueError("Truncated PNG chunk header")
    (length,) = struct.unpack_from(">I", data, pos)
    pos += 4
    chunk_type = data[pos : pos + 4]
    pos += 4
    if pos + length + 4 > len(data):
        raise ValueError(f"Truncated PNG chunk data for type={chunk_type!r}")
    chunk_data = data[pos : pos + length]
    pos += length
    (expected_crc,) = struct.unpack_from(">I", data, pos)
    pos += 4
    actual_crc = zlib.crc32(chunk_type + chunk_data) & 0xFFFFFFFF
    if actual_crc != expected_crc:
        raise ValueError(
            f"PNG CRC mismatch for chunk {chunk_type!r}: "
            f"expected {expected_crc:#010x}, got {actual_crc:#010x}"
        )
    return chunk_type, chunk_data, pos


def _paeth(a: int, b: int, c: int) -> int:
    pa = abs(b - c)
    pb = abs(a - c)
    pc = abs(a + b - 2 * c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def _reconstruct_scanlines(raw: bytes, width: int, height: int, bpp: int) -> bytearray:
    """Reconstruct filtered scanlines; bpp = bytes per pixel."""
    stride = width * bpp
    out = bytearray(height * stride)
    row_len = stride + 1  # filter byte + pixel bytes
    for y in range(height):
        f = raw[y * row_len]
        row = bytearray(raw[y * row_len + 1 : y * row_len + 1 + stride])
        prev = out[(y - 1) * stride : y * stride] if y > 0 else bytearray(stride)
        if f == 0:  # None
            pass
        elif f == 1:  # Sub
            for i in range(bpp, stride):
                row[i] = (row[i] + row[i - bpp]) & 0xFF
        elif f == 2:  # Up
            for i in range(stride):
                row[i] = (row[i] + prev[i]) & 0xFF
        elif f == 3:  # Average
            for i in range(stride):
                a = row[i - bpp] if i >= bpp else 0
                row[i] = (row[i] + (a + prev[i]) // 2) & 0xFF
        elif f == 4:  # Paeth
            for i in range(stride):
                a = row[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                row[i] = (row[i] + _paeth(a, b, c)) & 0xFF
        else:
            raise ValueError(f"Unknown PNG filter type {f} at row {y}")
        out[y * stride : (y + 1) * stride] = row
    return out


def read_png(data: bytes) -> ImageBuffer:
    """Parse a PNG byte string into an ImageBuffer (8-bit grayscale or RGB)."""
    if data[:8] != _PNG_MAGIC:
        raise ValueError("Not a valid PNG file (magic mismatch)")
    pos = 8
    # IHDR must be first
    chunk_type, ihdr_data, pos = _read_png_chunk(data, pos)
    if chunk_type != _PNG_IHDR:
        raise ValueError(f"Expected IHDR chunk first; got {chunk_type!r}")
    if len(ihdr_data) != 13:
        raise ValueError(f"IHDR data length must be 13; got {len(ihdr_data)}")
    width, height, bit_depth, color_type, compression, filter_method, interlace = struct.unpack(
        ">IIBBBBB", ihdr_data
    )
    if bit_depth != 8:
        raise ValueError(f"Only 8-bit PNG supported; got bit_depth={bit_depth}")
    if color_type not in (0, 2):
        raise ValueError(
            f"Only grayscale (0) and RGB (2) PNG supported; got color_type={color_type}"
        )
    if interlace != 0:
        raise ValueError("Interlaced PNG not supported")
    channels = 1 if color_type == 0 else 3
    # Collect IDAT chunks
    idat_parts: list[bytes] = []
    while True:
        chunk_type, chunk_data, pos = _read_png_chunk(data, pos)
        if chunk_type == _PNG_IEND:
            break
        if chunk_type == _PNG_IDAT:
            idat_parts.append(chunk_data)
    raw_deflated = b"".join(idat_parts)
    raw = zlib.decompress(raw_deflated)
    expected_raw_len = height * (width * channels + 1)
    if len(raw) != expected_raw_len:
        raise ValueError(f"PNG decompressed data length {len(raw)} != expected {expected_raw_len}")
    pixels = bytes(_reconstruct_scanlines(raw, width, height, channels))
    return ImageBuffer(width=width, height=height, channels=channels, pixels=pixels)


def _write_png_chunk(chunk_type: bytes, data: bytes) -> bytes:
    """Encode one PNG chunk with length, type, data, CRC."""
    crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)


def write_png(img: ImageBuffer) -> bytes:
    """Encode an ImageBuffer to PNG bytes (8-bit grayscale or RGB, filter=None)."""
    if img.channels == 1:
        color_type = 0
    elif img.channels == 3:
        color_type = 2
    else:
        raise ValueError(f"write_png supports 1 or 3 channels; got {img.channels}")
    ihdr_data = struct.pack(">IIBBBBB", img.width, img.height, 8, color_type, 0, 0, 0)
    stride = img.width * img.channels
    raw_rows = bytearray()
    for y in range(img.height):
        raw_rows.append(0)  # filter type None
        raw_rows.extend(img.pixels[y * stride : (y + 1) * stride])
    compressed = zlib.compress(bytes(raw_rows), level=6)
    return (
        _PNG_MAGIC
        + _write_png_chunk(_PNG_IHDR, ihdr_data)
        + _write_png_chunk(_PNG_IDAT, compressed)
        + _write_png_chunk(_PNG_IEND, b"")
    )


# ---------------------------------------------------------------------------
# Resize (nearest-neighbour, greyscale or RGB)
# ---------------------------------------------------------------------------


@dataclass
class ResizeResult:
    image: ImageBuffer
    scale_x: float
    scale_y: float


def resize_image(img: ImageBuffer, target_width: int, target_height: int) -> ResizeResult:
    """Nearest-neighbour resize; returns the resized image and scale factors."""
    if target_width <= 0 or target_height <= 0:
        raise ValueError("Target dimensions must be positive")
    src_stride = img.width * img.channels
    dst_stride = target_width * img.channels
    out = bytearray(target_height * dst_stride)
    sx = img.width / target_width
    sy = img.height / target_height
    for dy in range(target_height):
        sy_idx = min(int(dy * sy), img.height - 1)
        for dx in range(target_width):
            sx_idx = min(int(dx * sx), img.width - 1)
            src_off = sy_idx * src_stride + sx_idx * img.channels
            dst_off = dy * dst_stride + dx * img.channels
            out[dst_off : dst_off + img.channels] = img.pixels[src_off : src_off + img.channels]
    return ResizeResult(
        image=ImageBuffer(
            width=target_width,
            height=target_height,
            channels=img.channels,
            pixels=bytes(out),
        ),
        scale_x=target_width / img.width,
        scale_y=target_height / img.height,
    )

"""Hardened binary PGM (P5) and PNG image parser/writer — 100% Python 3.12 stdlib.

Supports:
- PGM P5: maxval 1..255, positive bounded width/height, iterative comment
  parsing (zero recursion), whitespace separator validation, exact width*height
  raster length enforcement, and accurate scaling when maxval < 255.
- PNG: 8-bit grayscale (color_type=0) and 8-bit RGB (color_type=2),
  positive bounded dimensions, non-interlaced, scanline filters 0..4,
  per-chunk CRC-32 verification, strict chunk sequence validation, and
  flush-free bounded streaming zlib decompression.
"""

from __future__ import annotations

import struct
import zlib
from dataclasses import dataclass
from typing import NamedTuple

_PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
_PNG_IHDR = b"IHDR"
_PNG_IDAT = b"IDAT"
_PNG_IEND = b"IEND"

_MAX_IMAGE_DIMENSION = 16_384
_MAX_DECOMPRESSED_IMAGE_BYTES = 64 * 1024 * 1024  # 64 MiB
_MAX_COMPRESSED_IDAT_BYTES = 64 * 1024 * 1024  # 64 MiB


class ImageBuffer(NamedTuple):
    """Decoded image data."""

    width: int
    height: int
    channels: int  # 1=grayscale, 3=RGB
    pixels: bytes  # row-major, channel-interleaved, one byte per channel


def _require_pos_int(value: int, name: str, *, max_value: int = _MAX_IMAGE_DIMENSION) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{name} must be a positive integer, got {value!r}")
    if value > max_value:
        raise ValueError(f"{name} ({value}) exceeds maximum allowed ({max_value})")
    return value


def _validate_image_buffer(img: ImageBuffer, caller: str) -> None:
    _require_pos_int(img.width, f"{caller}.img.width")
    _require_pos_int(img.height, f"{caller}.img.height")
    if isinstance(img.channels, bool) or img.channels not in (1, 3):
        raise ValueError(f"{caller}: channels must be 1 or 3, got {img.channels!r}")
    expected = img.width * img.height * img.channels
    if expected > _MAX_DECOMPRESSED_IMAGE_BYTES:
        raise ValueError(f"{caller}: image size ({expected} bytes) exceeds limit")
    if len(img.pixels) != expected:
        raise ValueError(f"{caller}: expected {expected} pixel bytes, got {len(img.pixels)}")


# ---------------------------------------------------------------------------
# PGM (P5 — binary grayscale)
# ---------------------------------------------------------------------------


def _read_pgm_token(data: bytes, pos: int) -> tuple[bytes, int]:
    """Iteratively skip whitespace and '#' comments, then return the next token."""
    n = len(data)
    while pos < n:
        b = data[pos]
        if b in (0x20, 0x09, 0x0D, 0x0A):
            pos += 1
        elif b == 0x23:  # '#' comment to end of line
            nl = data.find(b"\n", pos)
            pos = n if nl == -1 else nl + 1
        else:
            break
    start = pos
    while pos < n and data[pos] not in (0x20, 0x09, 0x0D, 0x0A, 0x23):
        pos += 1
    if start == pos:
        raise ValueError("Unexpected end of PGM header")
    return data[start:pos], pos


def _parse_pgm_uint(token: bytes, field_name: str) -> int:
    if not token or not token.isascii() or not token.isdigit():
        raise ValueError(f"PGM invalid {field_name} token: {token!r}")
    return int(token)


def read_pgm(data: bytes) -> ImageBuffer:
    """Parse a binary PGM (P5) byte string into an ImageBuffer (8-bit [0, 255])."""
    pos = 0
    magic, pos = _read_pgm_token(data, pos)
    if magic != b"P5":
        raise ValueError(f"Not a binary PGM (P5); got magic={magic!r}")
    w_tok, pos = _read_pgm_token(data, pos)
    h_tok, pos = _read_pgm_token(data, pos)
    mv_tok, pos = _read_pgm_token(data, pos)
    width = _parse_pgm_uint(w_tok, "width")
    height = _parse_pgm_uint(h_tok, "height")
    maxval = _parse_pgm_uint(mv_tok, "maxval")

    if width <= 0 or height <= 0:
        raise ValueError(f"PGM dimensions must be positive; got {width}x{height}")
    if width > _MAX_IMAGE_DIMENSION or height > _MAX_IMAGE_DIMENSION:
        raise ValueError(f"PGM dimensions {width}x{height} exceed maximum {_MAX_IMAGE_DIMENSION}")
    if not (1 <= maxval <= 255):
        raise ValueError(f"PGM maxval must be 1..255; got {maxval}")

    expected = width * height
    if expected > _MAX_DECOMPRESSED_IMAGE_BYTES:
        raise ValueError(
            f"PGM raster size ({expected} bytes) exceeds limit "
            f"({_MAX_DECOMPRESSED_IMAGE_BYTES} bytes)"
        )

    if pos >= len(data):
        raise ValueError("PGM raster missing")
    if data[pos] not in (0x20, 0x09, 0x0D, 0x0A):
        raise ValueError(f"PGM expected whitespace after maxval, got {data[pos : pos + 1]!r}")
    pos += 1

    remaining = len(data) - pos
    if remaining != expected:
        raise ValueError(f"PGM raster length mismatch: expected {expected}, got {remaining}")

    raster = data[pos:]
    if maxval < 255:
        if max(raster) > maxval:
            raise ValueError(f"PGM pixel value exceeds maxval {maxval}")
        half = maxval // 2
        scaled = bytes((p * 255 + half) // maxval for p in raster)
        return ImageBuffer(width=width, height=height, channels=1, pixels=scaled)

    return ImageBuffer(width=width, height=height, channels=1, pixels=bytes(raster))


def write_pgm(img: ImageBuffer) -> bytes:
    """Encode an ImageBuffer to binary PGM (P5) bytes."""
    _validate_image_buffer(img, "write_pgm")
    if img.channels != 1:
        raise ValueError(f"write_pgm requires grayscale (channels=1), got {img.channels}")
    header = f"P5\n{img.width} {img.height}\n255\n".encode("ascii")
    return header + img.pixels


# ---------------------------------------------------------------------------
# PNG (8-bit grayscale or RGB, non-interlaced)
# ---------------------------------------------------------------------------


def _read_png_chunk(data: bytes, pos: int) -> tuple[bytes, bytes, int]:
    """Return (chunk_type, chunk_data, next_pos) and verify CRC."""
    if pos + 8 > len(data):
        raise ValueError("Truncated PNG chunk header")
    try:
        (length,) = struct.unpack_from(">I", data, pos)
    except struct.error as exc:
        raise ValueError(f"Invalid PNG chunk header: {exc}") from exc
    pos += 4
    chunk_type = data[pos : pos + 4]
    pos += 4
    if pos + length + 4 > len(data):
        raise ValueError(f"Truncated PNG chunk data for type={chunk_type!r}")
    chunk_data = data[pos : pos + length]
    pos += length
    try:
        (expected_crc,) = struct.unpack_from(">I", data, pos)
    except struct.error as exc:
        raise ValueError(f"Truncated PNG CRC for type={chunk_type!r}: {exc}") from exc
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
    row_len = stride + 1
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
    """Parse a PNG byte string with flush-free bounded streaming zlib decompression."""
    if data[:8] != _PNG_MAGIC:
        raise ValueError("Not a valid PNG file (magic mismatch)")
    pos = 8

    # IHDR must be first
    chunk_type, ihdr_data, pos = _read_png_chunk(data, pos)
    if chunk_type != _PNG_IHDR:
        raise ValueError(f"Expected IHDR chunk first; got {chunk_type!r}")
    if len(ihdr_data) != 13:
        raise ValueError(f"IHDR data length must be 13; got {len(ihdr_data)}")

    try:
        width, height, bit_depth, color_type, compression, filter_method, interlace = struct.unpack(
            ">IIBBBBB", ihdr_data
        )
    except struct.error as exc:
        raise ValueError(f"PNG: malformed IHDR payload: {exc}") from exc

    if width <= 0 or height <= 0:
        raise ValueError(f"PNG: dimensions must be positive; got {width}x{height}")
    if width > _MAX_IMAGE_DIMENSION or height > _MAX_IMAGE_DIMENSION:
        raise ValueError(f"PNG: dimensions {width}x{height} exceed maximum {_MAX_IMAGE_DIMENSION}")
    if bit_depth != 8:
        raise ValueError(f"Only 8-bit PNG supported; got bit_depth={bit_depth}")
    if color_type not in (0, 2):
        raise ValueError(
            f"Only grayscale (0) and RGB (2) PNG supported; got color_type={color_type}"
        )
    if compression != 0:
        raise ValueError(f"PNG: unsupported compression method {compression}")
    if filter_method != 0:
        raise ValueError(f"PNG: unsupported filter method {filter_method}")
    if interlace != 0:
        raise ValueError("Interlaced PNG not supported")

    channels = 1 if color_type == 0 else 3
    expected_raw = height * (1 + width * channels)
    if expected_raw > _MAX_DECOMPRESSED_IMAGE_BYTES:
        raise ValueError(
            f"PNG: expected decompressed size ({expected_raw} bytes) exceeds limit "
            f"({_MAX_DECOMPRESSED_IMAGE_BYTES} bytes)"
        )

    # Collect IDAT chunks with strict chunk-order validation
    idat_parts: list[bytes] = []
    total_compressed = 0
    seen_iend = False

    while pos < len(data):
        chunk_type, chunk_data, pos = _read_png_chunk(data, pos)
        if chunk_type == _PNG_IHDR:
            raise ValueError("PNG: duplicate IHDR chunk")
        if chunk_type == _PNG_IDAT:
            total_compressed += len(chunk_data)
            if total_compressed > _MAX_COMPRESSED_IDAT_BYTES:
                raise ValueError(
                    f"PNG: compressed IDAT size ({total_compressed} bytes) exceeds limit "
                    f"({_MAX_COMPRESSED_IDAT_BYTES} bytes)"
                )
            idat_parts.append(chunk_data)
        elif chunk_type == _PNG_IEND:
            if len(chunk_data) != 0:
                raise ValueError("PNG: IEND chunk must be empty")
            seen_iend = True
            break

    if not seen_iend:
        raise ValueError("PNG: missing IEND chunk")
    if pos != len(data):
        raise ValueError("PNG: unexpected trailing data after IEND chunk")
    if not idat_parts:
        raise ValueError("PNG: no IDAT chunks found")

    # Flush-free bounded streaming zlib decompression
    decompressor = zlib.decompressobj()
    out_chunks: list[bytes] = []
    total_out = 0
    limit = expected_raw + 1
    try:
        for chunk in idat_parts:
            if not chunk:
                continue
            if decompressor.eof:
                raise ValueError("PNG: unexpected IDAT data after end of zlib stream")
            buf = chunk
            while buf:
                remaining = limit - total_out
                if remaining <= 0:
                    raise ValueError(
                        f"PNG: decompressed data exceeds expected size ({expected_raw} bytes)"
                    )
                piece = decompressor.decompress(buf, remaining)
                if piece:
                    out_chunks.append(piece)
                    total_out += len(piece)
                if total_out > expected_raw:
                    raise ValueError(
                        f"PNG: decompressed data exceeds expected size ({expected_raw} bytes)"
                    )
                if decompressor.unconsumed_tail:
                    if total_out >= expected_raw:
                        raise ValueError(
                            f"PNG: decompressed data exceeds expected size ({expected_raw} bytes)"
                        )
                    buf = decompressor.unconsumed_tail
                else:
                    buf = b""
            if decompressor.unused_data:
                raise ValueError("PNG: unexpected trailing bytes after zlib stream")
    except zlib.error as exc:
        raise ValueError(f"PNG: zlib decompression failed: {exc}") from exc

    if not decompressor.eof:
        raise ValueError("PNG: incomplete/truncated zlib stream")
    if decompressor.unconsumed_tail or decompressor.unused_data:
        raise ValueError("PNG: unexpected trailing bytes after zlib stream")
    if total_out != expected_raw:
        raise ValueError(f"PNG: decompressed {total_out} bytes, expected {expected_raw}")

    raw = b"".join(out_chunks)
    pixels = bytes(_reconstruct_scanlines(raw, width, height, channels))
    return ImageBuffer(width=width, height=height, channels=channels, pixels=pixels)


def _write_png_chunk(chunk_type: bytes, data: bytes) -> bytes:
    """Encode one PNG chunk with length, type, data, CRC."""
    crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)


def write_png(img: ImageBuffer) -> bytes:
    """Encode an ImageBuffer to PNG bytes (8-bit grayscale or RGB, filter=None)."""
    _validate_image_buffer(img, "write_png")
    color_type = 0 if img.channels == 1 else 2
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
# Resize (nearest-neighbour, grayscale or RGB)
# ---------------------------------------------------------------------------


@dataclass
class ResizeResult:
    image: ImageBuffer
    scale_x: float
    scale_y: float


def resize_image(img: ImageBuffer, target_width: int, target_height: int) -> ResizeResult:
    """Nearest-neighbour resize; returns the resized image and scale factors."""
    _validate_image_buffer(img, "resize_image")
    tw = _require_pos_int(target_width, "resize_image.target_width")
    th = _require_pos_int(target_height, "resize_image.target_height")
    if tw * th * img.channels > _MAX_DECOMPRESSED_IMAGE_BYTES:
        raise ValueError(
            f"resize_image: target buffer ({tw * th * img.channels} bytes) exceeds limit"
        )
    src_stride = img.width * img.channels
    dst_stride = tw * img.channels
    out = bytearray(th * dst_stride)
    sx = img.width / tw
    sy = img.height / th
    for dy in range(th):
        sy_idx = min(int(dy * sy), img.height - 1)
        for dx in range(tw):
            sx_idx = min(int(dx * sx), img.width - 1)
            src_off = sy_idx * src_stride + sx_idx * img.channels
            dst_off = dy * dst_stride + dx * img.channels
            out[dst_off : dst_off + img.channels] = img.pixels[src_off : src_off + img.channels]
    return ResizeResult(
        image=ImageBuffer(
            width=tw,
            height=th,
            channels=img.channels,
            pixels=bytes(out),
        ),
        scale_x=tw / img.width,
        scale_y=th / img.height,
    )

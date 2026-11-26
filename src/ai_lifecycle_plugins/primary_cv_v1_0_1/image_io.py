"""Hardened binary PGM (P5) and PNG image I/O using Python 3.12 stdlib only.

Supports:
- PGM: P5 (binary), 8-bit grayscale, maxval 1-255, iterative comment parsing,
  exact raster length enforcement, and accurate scaling when maxval < 255.
- PNG: 8-bit grayscale (color_type=0) and 8-bit RGB (color_type=2),
  non-interlaced, scanline filters 0-4, flush-free bounded streaming zlib
  decompression, strict chunk sequence validation, and CRC-32 verification.
"""

from __future__ import annotations

import struct
import zlib

_PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
_PNG_IHDR = b"IHDR"
_PNG_IDAT = b"IDAT"
_PNG_IEND = b"IEND"

_MAX_IMAGE_DIMENSION = 16_384
_MAX_DECOMPRESSED_IMAGE_BYTES = 64 * 1024 * 1024  # 64 MiB
_MAX_COMPRESSED_IDAT_BYTES = 64 * 1024 * 1024  # 64 MiB


def _require_pos_int(value: int, name: str, *, max_value: int = _MAX_IMAGE_DIMENSION) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{name} must be a positive integer, got {value!r}")
    if value > max_value:
        raise ValueError(f"{name} ({value}) exceeds maximum allowed ({max_value})")
    return value


# ---------------------------------------------------------------------------
# PGM (P5 binary grayscale)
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
        raise ValueError("PGM: unexpected end of header")
    return data[start:pos], pos


def _parse_pgm_uint(token: bytes, field_name: str) -> int:
    if not token or not token.isascii() or not token.isdigit():
        raise ValueError(f"PGM: invalid {field_name} token {token!r}")
    return int(token)


def read_pgm(data: bytes) -> tuple[int, int, bytes]:
    """Parse a binary PGM (P5) file.

    Returns:
        (width, height, pixels) where pixels is ``width * height`` bytes scaled
        to 8-bit [0, 255].

    Raises:
        ValueError: on any format, range, or length violation.
    """
    pos = 0
    magic, pos = _read_pgm_token(data, pos)
    if magic != b"P5":
        raise ValueError(f"PGM: expected magic 'P5', got {magic!r}")

    w_tok, pos = _read_pgm_token(data, pos)
    h_tok, pos = _read_pgm_token(data, pos)
    mv_tok, pos = _read_pgm_token(data, pos)
    width = _parse_pgm_uint(w_tok, "width")
    height = _parse_pgm_uint(h_tok, "height")
    maxval = _parse_pgm_uint(mv_tok, "maxval")

    if width <= 0 or height <= 0:
        raise ValueError(f"PGM: width and height must be positive, got {width}x{height}")
    if width > _MAX_IMAGE_DIMENSION or height > _MAX_IMAGE_DIMENSION:
        raise ValueError(f"PGM: dimensions {width}x{height} exceed maximum {_MAX_IMAGE_DIMENSION}")
    if not (1 <= maxval <= 255):
        raise ValueError(f"PGM: maxval must be 1-255, got {maxval}")

    expected = width * height
    if expected > _MAX_DECOMPRESSED_IMAGE_BYTES:
        raise ValueError(
            f"PGM: raster size ({expected} bytes) exceeds limit "
            f"({_MAX_DECOMPRESSED_IMAGE_BYTES} bytes)"
        )

    # Exactly one whitespace byte separates header from raster
    if pos >= len(data):
        raise ValueError("PGM: missing whitespace after maxval")
    if data[pos] not in (0x20, 0x09, 0x0D, 0x0A):
        raise ValueError(f"PGM: expected whitespace after maxval, got {data[pos : pos + 1]!r}")
    pos += 1

    remaining = len(data) - pos
    if remaining != expected:
        raise ValueError(f"PGM: raster length mismatch: expected {expected}, got {remaining}")

    raster = data[pos:]
    if maxval < 255:
        if max(raster) > maxval:
            raise ValueError(f"PGM: pixel value exceeds maxval {maxval}")
        half = maxval // 2
        scaled = bytes((p * 255 + half) // maxval for p in raster)
        return width, height, scaled

    return width, height, bytes(raster)


def write_pgm(width: int, height: int, pixels: bytes) -> bytes:
    """Encode pixels as a binary PGM (P5) file with maxval=255."""
    w = _require_pos_int(width, "write_pgm.width")
    h = _require_pos_int(height, "write_pgm.height")
    expected = w * h
    if expected > _MAX_DECOMPRESSED_IMAGE_BYTES:
        raise ValueError(f"write_pgm: image size ({expected} bytes) exceeds limit")
    if len(pixels) != expected:
        raise ValueError(f"write_pgm: expected {expected} pixels, got {len(pixels)}")
    header = f"P5\n{w} {h}\n255\n".encode("ascii")
    return header + pixels


# ---------------------------------------------------------------------------
# PNG helpers
# ---------------------------------------------------------------------------


def _png_crc(chunk_type: bytes, chunk_data: bytes) -> int:
    return zlib.crc32(chunk_data, zlib.crc32(chunk_type)) & 0xFFFFFFFF


def _read_png_chunk(data: bytes, pos: int) -> tuple[bytes, bytes, int]:
    """Read one PNG chunk starting at *pos* and verify CRC-32."""
    if pos + 8 > len(data):
        raise ValueError("PNG: truncated chunk header")
    try:
        (length,) = struct.unpack_from(">I", data, pos)
    except struct.error as exc:
        raise ValueError(f"PNG: invalid chunk header: {exc}") from exc
    pos += 4
    chunk_type = data[pos : pos + 4]
    pos += 4
    if pos + length + 4 > len(data):
        raise ValueError(f"PNG: truncated chunk data for {chunk_type!r}")
    chunk_data = data[pos : pos + length]
    pos += length
    try:
        (crc_stored,) = struct.unpack_from(">I", data, pos)
    except struct.error as exc:
        raise ValueError(f"PNG: truncated CRC for {chunk_type!r}: {exc}") from exc
    pos += 4
    crc_computed = _png_crc(chunk_type, chunk_data)
    if crc_computed != crc_stored:
        raise ValueError(
            f"PNG: CRC mismatch in chunk {chunk_type!r}: "
            f"stored={crc_stored:#010x}, computed={crc_computed:#010x}"
        )
    return chunk_type, chunk_data, pos


def _write_png_chunk(chunk_type: bytes, chunk_data: bytes) -> bytes:
    length = struct.pack(">I", len(chunk_data))
    crc = struct.pack(">I", _png_crc(chunk_type, chunk_data))
    return length + chunk_type + chunk_data + crc


# ---------------------------------------------------------------------------
# PNG filter reconstruction
# ---------------------------------------------------------------------------


def _paeth(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa = abs(p - a)
    pb = abs(p - b)
    pc = abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def _reconstruct_scanlines(raw: bytes, width: int, height: int, bpp: int) -> bytearray:
    """Reconstruct image bytes from filtered PNG scanlines."""
    stride = width * bpp
    out = bytearray(height * stride)
    row_len = 1 + stride

    for row in range(height):
        f_byte = raw[row * row_len]
        src = raw[row * row_len + 1 : row * row_len + row_len]
        dst_start = row * stride

        if f_byte == 0:  # None
            out[dst_start : dst_start + stride] = src
        elif f_byte == 1:  # Sub
            for x in range(stride):
                a = out[dst_start + x - bpp] if x >= bpp else 0
                out[dst_start + x] = (src[x] + a) & 0xFF
        elif f_byte == 2:  # Up
            for x in range(stride):
                b = out[(row - 1) * stride + x] if row > 0 else 0
                out[dst_start + x] = (src[x] + b) & 0xFF
        elif f_byte == 3:  # Average
            for x in range(stride):
                a = out[dst_start + x - bpp] if x >= bpp else 0
                b = out[(row - 1) * stride + x] if row > 0 else 0
                out[dst_start + x] = (src[x] + (a + b) // 2) & 0xFF
        elif f_byte == 4:  # Paeth
            for x in range(stride):
                a = out[dst_start + x - bpp] if x >= bpp else 0
                b = out[(row - 1) * stride + x] if row > 0 else 0
                c = out[(row - 1) * stride + x - bpp] if (row > 0 and x >= bpp) else 0
                out[dst_start + x] = (src[x] + _paeth(a, b, c)) & 0xFF
        else:
            raise ValueError(f"PNG: unknown filter type {f_byte} at row {row}")

    return out


# ---------------------------------------------------------------------------
# Public PNG API
# ---------------------------------------------------------------------------


def read_png(data: bytes) -> tuple[int, int, int, bytes]:
    """Parse a PNG file with flush-free bounded streaming zlib decompression.

    Returns:
        (width, height, channels, pixels) where channels is 1 (grayscale)
        or 3 (RGB), and pixels is width*height*channels raw bytes.

    Raises:
        ValueError: on any format, chunk-order, size, or zlib violation.
    """
    if data[:8] != _PNG_MAGIC:
        raise ValueError("PNG: invalid magic bytes")
    pos = 8

    # --- IHDR must be first ---
    chunk_type, ihdr_data, pos = _read_png_chunk(data, pos)
    if chunk_type != _PNG_IHDR:
        raise ValueError(f"PNG: expected IHDR first, got {chunk_type!r}")
    if len(ihdr_data) != 13:
        raise ValueError(f"PNG: IHDR must be 13 bytes, got {len(ihdr_data)}")

    try:
        width, height, bit_depth, color_type, compression, filter_method, interlace = struct.unpack(
            ">IIBBBBB", ihdr_data
        )
    except struct.error as exc:
        raise ValueError(f"PNG: malformed IHDR payload: {exc}") from exc

    if width <= 0 or height <= 0:
        raise ValueError(f"PNG: dimensions must be positive, got {width}x{height}")
    if width > _MAX_IMAGE_DIMENSION or height > _MAX_IMAGE_DIMENSION:
        raise ValueError(f"PNG: dimensions {width}x{height} exceed maximum {_MAX_IMAGE_DIMENSION}")
    if bit_depth != 8:
        raise ValueError(f"PNG: only 8-bit depth supported, got {bit_depth}")
    if color_type not in (0, 2):
        raise ValueError(
            f"PNG: only grayscale (0) and RGB (2) supported, got color_type={color_type}"
        )
    if compression != 0:
        raise ValueError(f"PNG: unsupported compression method {compression}")
    if filter_method != 0:
        raise ValueError(f"PNG: unsupported filter method {filter_method}")
    if interlace != 0:
        raise ValueError("PNG: interlaced PNG not supported")

    channels = 1 if color_type == 0 else 3
    expected_raw = height * (1 + width * channels)
    if expected_raw > _MAX_DECOMPRESSED_IMAGE_BYTES:
        raise ValueError(
            f"PNG: expected decompressed size ({expected_raw} bytes) exceeds limit "
            f"({_MAX_DECOMPRESSED_IMAGE_BYTES} bytes)"
        )

    # --- Collect IDAT chunks with strict chunk-order guards ---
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

    # --- Flush-free bounded streaming zlib decompression ---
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
    return width, height, channels, pixels


def write_png_grayscale(width: int, height: int, pixels: bytes) -> bytes:
    """Encode *pixels* (width*height bytes, 8-bit grayscale) as a PNG file."""
    w = _require_pos_int(width, "write_png_grayscale.width")
    h = _require_pos_int(height, "write_png_grayscale.height")
    expected = w * h
    if expected > _MAX_DECOMPRESSED_IMAGE_BYTES:
        raise ValueError(f"write_png_grayscale: image size ({expected} bytes) exceeds limit")
    if len(pixels) != expected:
        raise ValueError(f"write_png_grayscale: expected {expected} pixels, got {len(pixels)}")

    stride = w
    raw_parts: list[bytes] = []
    for row in range(h):
        raw_parts.append(b"\x00")
        raw_parts.append(pixels[row * stride : row * stride + stride])
    raw = b"".join(raw_parts)
    compressed = zlib.compress(raw, level=6)

    ihdr_data = struct.pack(">IIBBBBB", w, h, 8, 0, 0, 0, 0)
    png = _PNG_MAGIC
    png += _write_png_chunk(_PNG_IHDR, ihdr_data)
    png += _write_png_chunk(_PNG_IDAT, compressed)
    png += _write_png_chunk(_PNG_IEND, b"")
    return png

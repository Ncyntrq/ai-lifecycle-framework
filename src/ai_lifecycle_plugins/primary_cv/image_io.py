"""Binary PGM (P5) and PNG image I/O using Python 3.12 stdlib only.

Supports:
- PGM: P5 (binary), 8-bit grayscale, maxval 1-255.
- PNG: 8-bit grayscale (color_type=0) and 8-bit RGB (color_type=2),
  non-interlaced, scanline filters 0-4, zlib DEFLATE, CRC-32, IEND.
"""

from __future__ import annotations

import struct
import zlib

_PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
_PNG_IHDR = b"IHDR"
_PNG_IDAT = b"IDAT"
_PNG_IEND = b"IEND"


# ---------------------------------------------------------------------------
# PGM (P5 binary grayscale)
# ---------------------------------------------------------------------------


def read_pgm(data: bytes) -> tuple[int, int, bytes]:
    """Parse a binary PGM (P5) file.

    Returns:
        (width, height, pixels) where pixels is ``width * height`` bytes,
        each byte in [0, maxval] mapped to 8-bit.

    Raises:
        ValueError: on any format violation.
    """
    pos = 0

    def _read_whitespace_and_comments() -> None:
        nonlocal pos
        while pos < len(data):
            ch = data[pos : pos + 1]
            if ch in (b" ", b"\t", b"\r", b"\n"):
                pos += 1
            elif ch == b"#":
                # skip to end of line
                while pos < len(data) and data[pos : pos + 1] != b"\n":
                    pos += 1
            else:
                break

    def _read_token() -> bytes:
        nonlocal pos
        _read_whitespace_and_comments()
        start = pos
        while pos < len(data) and data[pos : pos + 1] not in (
            b" ",
            b"\t",
            b"\r",
            b"\n",
        ):
            pos += 1
        if start == pos:
            raise ValueError("PGM: unexpected end of header")
        return data[start:pos]

    magic = _read_token()
    if magic != b"P5":
        raise ValueError(f"PGM: expected magic 'P5', got {magic!r}")

    try:
        width = int(_read_token())
        height = int(_read_token())
        maxval = int(_read_token())
    except ValueError as exc:
        raise ValueError(f"PGM: invalid header value: {exc}") from exc

    if width <= 0 or height <= 0:
        raise ValueError(f"PGM: width and height must be positive, got {width}x{height}")
    if not (1 <= maxval <= 255):
        raise ValueError(f"PGM: maxval must be 1-255, got {maxval}")

    # Exactly one whitespace byte separates header from raster
    if pos >= len(data):
        raise ValueError("PGM: missing whitespace after maxval")
    sep = data[pos : pos + 1]
    if sep not in (b" ", b"\t", b"\r", b"\n"):
        raise ValueError(f"PGM: expected whitespace after maxval, got {sep!r}")
    pos += 1

    expected = width * height
    raster = data[pos : pos + expected]
    if len(raster) != expected:
        raise ValueError(f"PGM: expected {expected} raster bytes, got {len(raster)}")
    return width, height, bytes(raster)


def write_pgm(width: int, height: int, pixels: bytes) -> bytes:
    """Encode pixels as a binary PGM (P5) file with maxval=255."""
    if len(pixels) != width * height:
        raise ValueError(f"write_pgm: expected {width * height} pixels, got {len(pixels)}")
    header = f"P5\n{width} {height}\n255\n".encode("ascii")
    return header + pixels


# ---------------------------------------------------------------------------
# PNG helpers
# ---------------------------------------------------------------------------


def _png_crc(chunk_type: bytes, chunk_data: bytes) -> int:
    return zlib.crc32(chunk_data, zlib.crc32(chunk_type)) & 0xFFFFFFFF


def _read_png_chunk(data: bytes, pos: int) -> tuple[bytes, bytes, int]:
    """Read one PNG chunk starting at *pos*.

    Returns:
        (chunk_type, chunk_data, next_pos)
    """
    if pos + 8 > len(data):
        raise ValueError("PNG: truncated chunk header")
    (length,) = struct.unpack_from(">I", data, pos)
    pos += 4
    chunk_type = data[pos : pos + 4]
    pos += 4
    if pos + length + 4 > len(data):
        raise ValueError(f"PNG: truncated chunk data for {chunk_type!r}")
    chunk_data = data[pos : pos + length]
    pos += length
    (crc_stored,) = struct.unpack_from(">I", data, pos)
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
    elif pb <= pc:
        return b
    return c


def _reconstruct_scanlines(raw: bytes, width: int, height: int, bpp: int) -> bytearray:
    """Reconstruct image bytes from filtered PNG scanlines.

    *raw* is the concatenation of all (1 + width*bpp) scanlines (filter byte
    plus raw sample bytes).  Returns width*height*bpp unfiltered pixel bytes.
    """
    stride = width * bpp
    out = bytearray(height * stride)
    row_len = 1 + stride  # filter byte + pixel bytes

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
    """Parse a PNG file.

    Returns:
        (width, height, channels, pixels) where channels is 1 (grayscale)
        or 3 (RGB), and pixels is width*height*channels raw bytes.

    Raises:
        ValueError: on any format violation.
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

    width, height = struct.unpack_from(">II", ihdr_data, 0)
    bit_depth = ihdr_data[8]
    color_type = ihdr_data[9]
    compression = ihdr_data[10]
    filter_method = ihdr_data[11]
    interlace = ihdr_data[12]

    if width <= 0 or height <= 0:
        raise ValueError(f"PNG: dimensions must be positive, got {width}x{height}")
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

    # --- Collect IDAT chunks ---
    idat_parts: list[bytes] = []
    seen_iend = False

    while pos < len(data):
        chunk_type, chunk_data, pos = _read_png_chunk(data, pos)
        if chunk_type == _PNG_IDAT:
            idat_parts.append(chunk_data)
        elif chunk_type == _PNG_IEND:
            seen_iend = True
            break
        # other ancillary chunks are silently ignored

    if not seen_iend:
        raise ValueError("PNG: missing IEND chunk")
    if not idat_parts:
        raise ValueError("PNG: no IDAT chunks found")

    compressed = b"".join(idat_parts)
    try:
        raw = zlib.decompress(compressed)
    except zlib.error as exc:
        raise ValueError(f"PNG: zlib decompression failed: {exc}") from exc

    expected_raw = height * (1 + width * channels)
    if len(raw) != expected_raw:
        raise ValueError(f"PNG: decompressed {len(raw)} bytes, expected {expected_raw}")

    pixels = bytes(_reconstruct_scanlines(raw, width, height, channels))
    return width, height, channels, pixels


def write_png_grayscale(width: int, height: int, pixels: bytes) -> bytes:
    """Encode *pixels* (width*height bytes, 8-bit grayscale) as a PNG file."""
    if len(pixels) != width * height:
        raise ValueError(
            f"write_png_grayscale: expected {width * height} pixels, got {len(pixels)}"
        )

    # Build raw scanlines with filter byte 0 (None)
    stride = width
    raw_parts: list[bytes] = []
    for row in range(height):
        raw_parts.append(b"\x00")
        raw_parts.append(pixels[row * stride : row * stride + stride])
    raw = b"".join(raw_parts)
    compressed = zlib.compress(raw, level=6)

    ihdr_data = struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0)
    png = _PNG_MAGIC
    png += _write_png_chunk(_PNG_IHDR, ihdr_data)
    png += _write_png_chunk(_PNG_IDAT, compressed)
    png += _write_png_chunk(_PNG_IEND, b"")
    return png

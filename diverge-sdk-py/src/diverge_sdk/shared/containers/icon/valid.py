"""What an icon's file must be.

One function per kind of file, used by whoever reads an icon out of an
image, so that every party agrees on what an icon is. Each is called on
a file already held to `info.MAX_BYTES`. Both read bytes alone (an XML
parser and a PNG reader over the standard library's `expat` and
`zlib`), never a file.
"""

from __future__ import annotations

import struct
import zlib
from typing import Literal
from xml.parsers import expat

__all__ = ["Invalid", "InvalidKind", "svg", "png"]

SVG = "http://www.w3.org/2000/svg"
"""The namespace an SVG image's elements are in."""

InvalidKind = Literal["utf8", "xml", "root", "script", "png", "size"]
"""Why a file is not the icon its name says:

- `utf8`: the file is not UTF-8, which an SVG icon is.
- `xml`: the file is not well-formed XML, or has a document type
  declaration; `detail` is the parser's message.
- `root`: the outermost element is not `svg` in the SVG namespace.
- `script`: the image has a `script` element, or an attribute whose
  name begins with `on`.
- `png`: the file is not a PNG image that decodes; `detail` is the
  decoder's message.
- `size`: the PNG image is not of the size its name says: `width` and
  `height` are what it is."""


class Invalid(ValueError):
    """Why a file is not the icon its name says."""

    kind: InvalidKind
    """Which."""
    detail: str | None
    """The parser's or the decoder's message, for `xml` and `png`."""
    width: int | None
    """Its width in pixels, for `size`."""
    height: int | None
    """Its height in pixels, for `size`."""

    def __init__(
        self,
        kind: InvalidKind,
        detail: str | None = None,
        width: int | None = None,
        height: int | None = None,
    ) -> None:
        super().__init__(
            "the icon is not UTF-8"
            if kind == "utf8"
            else f"the icon is not well-formed XML with no document type declaration: {detail}"
            if kind == "xml"
            else "the icon's outermost element is not `svg` in the SVG namespace"
            if kind == "root"
            else "the icon has a `script` element or an attribute whose name begins with `on`"
            if kind == "script"
            else f"the icon is not a PNG image: {detail}"
            if kind == "png"
            else f"the icon is {width} by {height} pixels"
        )
        self.kind = kind
        self.detail = detail
        self.width = width
        self.height = height


class _Doctype(Exception):
    """A document type declaration, which rule 2 refuses."""


def _local(name: str) -> tuple[str | None, str]:
    """A name as expat reports it with namespaces on: `uri local`, or
    `local` in no namespace."""
    uri, space, local = name.rpartition(" ")
    return (uri, local) if space else (None, name)


_ASCII_LOWER = str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz")


def _ascii_lower(text: str) -> str:
    """`text` with its ASCII capitals made small, and nothing else
    touched: a comparison without regard to ASCII case."""
    return text.translate(_ASCII_LOWER)


def svg(data: bytes) -> None:
    """Whether `data` are a valid SVG icon, raising the `Invalid` where
    they are not. The rules, in the order they are checked:

    1. The bytes are UTF-8. Otherwise `utf8`.
    2. The text is one well-formed XML document, with no document type
       declaration: a `<!DOCTYPE` is refused, whatever it declares.
       Otherwise `xml`.
    3. The document's outermost element is named `svg` and is in the
       namespace `http://www.w3.org/2000/svg`. Otherwise `root`.
    4. No element of the document, in whatever namespace, is named
       `script`, compared without regard to ASCII case; and no attribute
       of any element has a name that begins with `on`, compared without
       regard to ASCII case. Otherwise `script`.

    Nothing else is checked: not what the image draws, and not what it
    refers to."""
    # Rule 1.
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise Invalid("utf8") from None
    # Rule 2.
    elements: list[tuple[str | None, str, list[str]]] = []

    def start(name: str, attributes: dict[str, str]) -> None:
        uri, local = _local(name)
        elements.append((uri, local, [_local(attribute)[1] for attribute in attributes]))

    def doctype(*_: object) -> None:
        raise _Doctype

    parser = expat.ParserCreate(encoding="UTF-8", namespace_separator=" ")
    parser.StartElementHandler = start
    parser.StartDoctypeDeclHandler = doctype
    try:
        parser.Parse(text.encode("utf-8"), True)
    except _Doctype:
        raise Invalid("xml", "a document type declaration is not allowed") from None
    except expat.ExpatError as error:
        raise Invalid("xml", str(error)) from None
    # Rule 3.
    if not elements or elements[0][1] != "svg" or elements[0][0] != SVG:
        raise Invalid("root")
    # Rule 4.
    for _, local, attributes in elements:
        if _ascii_lower(local) == "script":
            raise Invalid("script")
        if any(_ascii_lower(attribute[:2]) == "on" for attribute in attributes):
            raise Invalid("script")


_SIGNATURE = b"\x89PNG\r\n\x1a\n"
"""The eight bytes every PNG image begins with."""

_COLOUR: dict[int, tuple[tuple[int, ...], int]] = {
    0: ((1, 2, 4, 8, 16), 1),
    2: ((8, 16), 3),
    3: ((1, 2, 4, 8), 1),
    4: ((8, 16), 2),
    6: ((8, 16), 4),
}
"""The bit depths each colour type allows, and its samples per pixel."""

_ADAM7 = ((0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8), (2, 0, 4, 4), (0, 2, 2, 4), (1, 0, 2, 2), (0, 1, 1, 2))
"""The seven Adam7 passes: where each starts and how far it steps,
across and down."""


def _chunk(data: bytes, at: int) -> tuple[bytes, bytes, int]:
    """The chunk at `at`: its type, its data, and where the next begins,
    its CRC checked."""
    if len(data) < at + 12:
        raise Invalid("png", "unexpected end of data")
    (length,) = struct.unpack_from(">I", data, at)
    if length > 0x7FFFFFFF or len(data) < at + 12 + length:
        raise Invalid("png", "unexpected end of data")
    typed = data[at + 4 : at + 8 + length]
    (crc,) = struct.unpack_from(">I", data, at + 8 + length)
    if zlib.crc32(typed) != crc:
        raise Invalid("png", "CRC error")
    kind = typed[:4]
    if not all(65 <= byte <= 90 or 97 <= byte <= 122 for byte in kind):
        raise Invalid("png", "invalid chunk type")
    return kind, typed[4:], at + 12 + length


def png(data: bytes, side: int) -> None:
    """Whether `data` are a valid PNG icon of `side` pixels by `side`,
    raising the `Invalid` where they are not. The rules, in the order
    they are checked:

    1. The bytes begin as a PNG image does: its signature, and a first
       chunk that is its header. Otherwise `png`.
    2. The header's width and height are each exactly `side`. Otherwise
       `size`. This is read before any pixel is, so no image larger than
       the icon is ever decoded.
    3. The image decodes: every chunk up to the end of the image's first
       frame is well-formed, its checksum is right, and the image's data
       inflates to exactly the pixels the header states. Otherwise
       `png`.

    Nothing else is checked: not what the image shows, not its colour
    type or bit depth, and not what follows its first frame."""
    # Rule 1.
    if not data.startswith(_SIGNATURE):
        raise Invalid("png", "invalid PNG signature")
    kind, header, after = _chunk(data, len(_SIGNATURE))
    if kind != b"IHDR" or len(header) != 13:
        raise Invalid("png", "the first chunk is not a header")
    width, height, depth, colour, compression, filtering, interlaced = struct.unpack(">IIBBBBB", header)
    if width == 0 or height == 0 or width > 0x7FFFFFFF or height > 0x7FFFFFFF:
        raise Invalid("png", "invalid image dimensions")
    known = _COLOUR.get(colour)
    if known is None or depth not in known[0]:
        raise Invalid("png", "invalid colour type or bit depth")
    if compression != 0 or filtering != 0 or interlaced > 1:
        raise Invalid("png", "invalid compression, filter or interlace method")
    # Every chunk up to the first frame's data, as the header is read.
    palette = False
    kind, piece, after = _chunk(data, after)
    while kind != b"IDAT":
        if kind == b"IEND":
            raise Invalid("png", "no image data")
        if kind == b"PLTE":
            palette = True
        kind, piece, after = _chunk(data, after)
    if colour == 3 and not palette:
        raise Invalid("png", "an indexed image with no palette")
    # Rule 2.
    if width != side or height != side:
        raise Invalid("size", width=width, height=height)
    # Rule 3: the first frame's data is every IDAT in one run.
    pieces: list[bytes] = []
    while kind == b"IDAT":
        pieces.append(piece)
        if after >= len(data):
            break
        kind, piece, after = _chunk(data, after)
    inflater = zlib.decompressobj()
    try:
        pixels = inflater.decompress(b"".join(pieces)) + inflater.flush()
    except zlib.error as error:
        raise Invalid("png", f"the image data does not inflate: {error}") from None
    if not inflater.eof:
        raise Invalid("png", "the image data does not inflate: it ends early")
    # The rows the header states: one filter byte, then the row's bytes.
    bits = depth * known[1]
    rows: list[int] = []
    for x, y, dx, dy in _ADAM7 if interlaced == 1 else ((0, 0, 1, 1),):
        across = -(-(width - x) // dx)
        down = -(-(height - y) // dy)
        if across <= 0 or down <= 0:
            continue
        rows.extend([1 + -(-(across * bits) // 8)] * down)
    expected = sum(rows)
    if len(pixels) != expected:
        raise Invalid("png", f"the image data is {len(pixels)} bytes, not the {expected} the header states")
    at = 0
    for length in rows:
        if pixels[at] > 4:
            raise Invalid("png", "an unknown filter method")
        at += length

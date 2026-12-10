"""PDF fictício escrito à mão para os testes (sem biblioteca de escrita)."""

import zlib
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

# Larguras das colunas (pt) de ``table_stream``.
COL_WIDTHS = [130, 100, 80, 90, 80, 60]


def _escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


@dataclass(frozen=True)
class PdfImageSpec:
    """Imagem em tons de cinza posta na página; posição e tamanho em pt."""

    image: Image.Image
    x: float
    y: float
    width: float
    height: float


@dataclass(frozen=True)
class PdfPageSpec:
    """Uma página: stream de conteúdo livre e, se houver, uma imagem."""

    stream: str = ""
    image: PdfImageSpec | None = None


def _stream_object(header: str, data: bytes) -> bytes:
    start = f"<< {header} /Length {len(data)} >>\nstream\n".encode()
    return start + data + b"\nendstream"


def write_pdf_raw(path: Path, pages: list[PdfPageSpec]) -> Path:
    """Grava um PDF A4 a partir dos streams e imagens de cada página."""
    # 1 catálogo, 2 árvore, 3 fonte; depois página, conteúdo e imagem.
    bodies: list[bytes] = []
    page_ids: list[int] = []
    next_id = 4
    for spec in pages:
        page_id, content_id = next_id, next_id + 1
        next_id += 2
        page_ids.append(page_id)
        resources = "/Font << /F1 3 0 R >>"
        stream = spec.stream.encode("latin-1")
        picture = None
        if spec.image is not None:
            place = spec.image
            gray = place.image.convert("L")
            resources += f" /XObject << /Im1 {next_id} 0 R >>"
            next_id += 1
            draw = (
                f"q {place.width} 0 0 {place.height} {place.x} {place.y} cm /Im1 Do Q"
            )
            stream = draw.encode() + b"\n" + stream
            picture = _stream_object(
                f"/Type /XObject /Subtype /Image /Width {gray.width} "
                f"/Height {gray.height} /ColorSpace /DeviceGray "
                "/BitsPerComponent 8 /Filter /FlateDecode",
                zlib.compress(gray.tobytes()),
            )
        bodies.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
            f"/Resources << {resources} >> /Contents {content_id} 0 R >>".encode()
        )
        bodies.append(_stream_object("", stream))
        if picture is not None:
            bodies.append(picture)
    kids = " ".join(f"{pid} 0 R" for pid in page_ids)
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        f"<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>".encode(),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica "
        b"/Encoding /WinAnsiEncoding >>",
        *bodies,
    ]

    output = bytearray(b"%PDF-1.4\n")
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(output))
        output += b"%d 0 obj\n" % number + body + b"\nendobj\n"
    xref = len(output)
    output += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    for offset in offsets:
        output += b"%010d 00000 n \n" % offset
    output += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (
        len(objects) + 1,
        xref,
    )
    path.write_bytes(bytes(output))
    return path


def write_pdf(path: Path, pages: list[str | None]) -> Path:
    """Grava um PDF com uma página por item; ``None`` vira página sem texto.

    Cada linha do texto vira uma linha do PDF (Helvetica 10, entrelinha 14),
    o que basta para o PDFium devolver as quebras de linha.
    """
    specs: list[PdfPageSpec] = []
    for text in pages:
        if text is None:
            specs.append(PdfPageSpec("0 0 1 rg 50 50 100 100 re f"))
        else:
            lines = " T* ".join(f"({_escape(line)}) Tj" for line in text.split("\n"))
            specs.append(PdfPageSpec(f"BT /F1 10 Tf 14 TL 40 800 Td {lines} ET"))
    return write_pdf_raw(path, specs)


def table_stream(
    rows: Sequence[Sequence[str]],
    *,
    title: str = "",
    note: str = "",
    footer: str = "",
    page_label: str = "",
    borders: bool = True,
) -> str:
    """Conteúdo de uma página com tabela: um ``Td`` por célula (até 6 colunas)."""

    def text(x: float, y: float, size: int, value: str) -> str:
        return f"BT /F1 {size} Tf {x} {y} Td ({_escape(value)}) Tj ET"

    parts: list[str] = []
    if title:
        parts.append(text(50, 790, 14, title))
    y = 740
    for row in rows:
        x = 50
        for cell, width in zip(row, COL_WIDTHS, strict=False):
            if borders:
                parts.append(f"0.6 G {x} {y - 6} {width} 20 re S")
            parts.append(text(x + 5, y, 10, cell))
            x += width
        y -= 20
    if note:
        parts.append(text(50, y - 20, 9, note))
    if footer:
        parts.append(text(50, 45, 9, footer))
    if page_label:
        parts.append(text(270, 25, 9, page_label))
    return "\n".join(parts)

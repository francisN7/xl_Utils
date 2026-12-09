"""Leitura pura do texto de PDF, página a página, sem OCR.

Entrada: caminho de um PDF com texto selecionável.
Saída: ``PdfPage`` por página, com o texto já limpo de emojis e com ``\\n``
como quebra de linha.
Erros: ``PdfReadError`` quando o PDF não abre (corrompido ou com senha).
"""

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import pypdfium2 as pdfium

from xl_utils.core.text import remove_emojis


class PdfReadError(Exception):
    """Indica que o PDF não pôde ser aberto."""


@dataclass(frozen=True, slots=True)
class PdfPage:
    """Texto de uma página; ``number`` começa em 1."""

    number: int
    text: str

    @property
    def has_text(self) -> bool:
        """Indica se a página tem algum caractere além de espaço."""
        return bool(self.text.strip())


def pdf_page_count(path: Path) -> int:
    """Conta as páginas sem extrair texto."""
    document = _open(path)
    try:
        return len(document)
    finally:
        document.close()


def iter_pdf_pages(path: Path) -> Iterator[PdfPage]:
    """Devolve o texto de cada página, na ordem, fechando o PDF no fim.

    Uma página de cada vez fica em memória, o que mantém PDFs grandes
    (milhares de páginas) leves e permite cancelar entre páginas.
    """
    document = _open(path)
    try:
        for index in range(len(document)):
            page = document[index]
            try:
                textpage = page.get_textpage()
                try:
                    raw = textpage.get_text_range()
                finally:
                    textpage.close()
            finally:
                page.close()
            yield PdfPage(number=index + 1, text=clean_text(raw))
    finally:
        document.close()


def _open(path: Path) -> pdfium.PdfDocument:
    try:
        return pdfium.PdfDocument(path)
    except pdfium.PdfiumError as error:
        raise PdfReadError(
            f"Não foi possível abrir o PDF {path.name}: {error}. "
            "Confira se o arquivo não está corrompido ou protegido por senha."
        ) from error


def clean_text(text: str) -> str:
    """Uniformiza as quebras e passa pelo mesmo filtro de emojis do all_str."""
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\x00", "")
    cleaned = remove_emojis(text)
    return cleaned if isinstance(cleaned, str) else text

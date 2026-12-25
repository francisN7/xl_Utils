"""OCR puro de PDF escaneado e imagem, página a página.

Entrada: caminho de PDF ou imagem (PNG, JPEG, TIFF multipágina, BMP).
Saída: ``OcrPage`` por página, com o texto já limpo de emojis e com ``\\n``
como quebra de linha (mesmo filtro do ``all_str``).
Erros: ``OcrError`` quando o arquivo não abre ou o motor não inicia.
"""

from collections.abc import Generator, Iterator
from dataclasses import dataclass
from pathlib import Path

import pypdfium2 as pdfium
import tesserocr
from PIL import Image, ImageSequence, UnidentifiedImageError

from xl_utils.core.mime import PDF_SUFFIX
from xl_utils.core.pdf import clean_text

LANGUAGE = "por"
DEFAULT_DPI = 300
_PDF_BASE_DPI = 72


class OcrError(Exception):
    """Indica que o arquivo não pôde ser lido ou reconhecido."""


@dataclass(frozen=True, slots=True)
class OcrPage:
    """Texto reconhecido de uma página; ``number`` começa em 1."""

    number: int
    text: str

    @property
    def has_text(self) -> bool:
        """Indica se a página tem algum caractere além de espaço."""
        return bool(self.text.strip())


def tessdata_dir() -> Path:
    """Pasta do pacote com o ``por.traineddata``."""
    return Path(__file__).resolve().parent.parent / "ocr_data"


def iter_ocr_pages(path: Path, *, dpi: int = DEFAULT_DPI) -> Iterator[OcrPage]:
    """Reconhece o texto de cada página, na ordem.

    Uma página de cada vez fica em memória (A4 a 300 dpi ≈ 25 MB), o que
    permite cancelar entre páginas. O motor abre uma vez por arquivo.
    """
    if path.suffix.lower() == PDF_SUFFIX:
        images = _pdf_images(path, dpi)
    else:
        images = image_frames(path)
    try:
        with _engine() as api:
            for number, image in enumerate(images, start=1):
                try:
                    api.SetImage(image)
                    raw = api.GetUTF8Text()
                finally:
                    image.close()
                yield OcrPage(number=number, text=clean_text(raw))
    finally:
        images.close()


def _engine() -> tesserocr.PyTessBaseAPI:
    try:
        return tesserocr.PyTessBaseAPI(path=str(tessdata_dir()), lang=LANGUAGE)
    except RuntimeError as error:
        raise OcrError(f"Não foi possível iniciar o OCR: {error}.") from error


def _pdf_images(path: Path, dpi: int) -> Generator[Image.Image]:
    try:
        document = pdfium.PdfDocument(path)
    except pdfium.PdfiumError as error:
        raise OcrError(
            f"Não foi possível abrir o PDF {path.name}: {error}. "
            "Confira se o arquivo não está corrompido ou protegido por senha."
        ) from error
    try:
        for index in range(len(document)):
            page = document[index]
            try:
                scale = dpi / _PDF_BASE_DPI
                # O stub do pdfium tipa ``scale`` como int; em runtime aceita float.
                bitmap = page.render(scale=scale)  # pyright: ignore[reportArgumentType]
                yield bitmap.to_pil().convert("L")
            finally:
                page.close()
    finally:
        document.close()


def image_error(path: Path) -> OcrError:
    """Aviso de imagem que não abre: só o nome; o erro original vai na cadeia."""
    return OcrError(
        f"Não foi possível abrir a imagem {path.name}. "
        "Confira se o arquivo não está corrompido."
    )


def image_frames(path: Path) -> Generator[Image.Image]:
    """Quadros da imagem em tons de cinza (TIFF multipágina dá vários)."""
    try:
        source = Image.open(path)
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as error:
        raise image_error(path) from error
    try:
        frames = ImageSequence.Iterator(source)
        while True:
            # Imagem cortada abre, mas falha só ao decodificar o quadro.
            try:
                frame = next(frames, None)
                gray = None if frame is None else frame.convert("L")
            except (OSError, SyntaxError, ValueError) as error:
                raise image_error(path) from error
            if gray is None:
                break
            yield gray
    finally:
        source.close()

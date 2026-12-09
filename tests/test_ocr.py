"""Testes do OCR: imagens fictícias desenhadas com Pillow (sem dados reais)."""

from pathlib import Path

import pytest
from PIL import Image, ImageDraw, ImageFont

from xl_utils.core.mime import IMAGE_SUFFIXES, OCR_ACCEPTED, check_format
from xl_utils.core.ocr import OcrError, iter_ocr_pages, tessdata_dir


def _drawn(text: str) -> Image.Image:
    image = Image.new("RGB", (1000, 200), "white")
    font = ImageFont.load_default(size=48)
    ImageDraw.Draw(image).text((20, 50), text, font=font, fill="black")
    return image


def _texts(path: Path) -> list[str]:
    return [page.text for page in iter_ocr_pages(path)]


def test_tessdata_tem_portugues() -> None:
    assert (tessdata_dir() / "por.traineddata").is_file()


def test_png_vira_uma_pagina(tmp_path: Path) -> None:
    path = tmp_path / "foto.png"
    _drawn("Processo Teste").save(path)
    pages = list(iter_ocr_pages(path))
    assert [page.number for page in pages] == [1]
    assert "Processo" in pages[0].text
    assert pages[0].has_text


def test_tiff_multipagina_le_cada_quadro(tmp_path: Path) -> None:
    path = tmp_path / "duas.tif"
    first, second = _drawn("Alfa Primeira"), _drawn("Beta Segunda")
    first.save(path, save_all=True, append_images=[second])
    texts = _texts(path)
    assert len(texts) == 2
    assert "Primeira" in texts[0]
    assert "Segunda" in texts[1]


def test_pdf_so_imagem(tmp_path: Path) -> None:
    path = tmp_path / "escaneado.pdf"
    _drawn("Documento Fictício").save(path)
    texts = _texts(path)
    assert len(texts) == 1
    assert "Documento" in texts[0]


def test_pagina_em_branco_nao_tem_texto(tmp_path: Path) -> None:
    path = tmp_path / "branco.png"
    Image.new("RGB", (400, 200), "white").save(path)
    (page,) = iter_ocr_pages(path)
    assert not page.has_text


def test_arquivo_corrompido_vira_ocr_error(tmp_path: Path) -> None:
    path = tmp_path / "ruim.png"
    path.write_bytes(b"isto nao e uma imagem")
    with pytest.raises(OcrError):
        _texts(path)


def test_pdf_corrompido_vira_ocr_error(tmp_path: Path) -> None:
    path = tmp_path / "ruim.pdf"
    path.write_bytes(b"%PDF-quebrado")
    with pytest.raises(OcrError):
        _texts(path)


@pytest.mark.parametrize("name", ["a.png", "a.jpg", "a.jpeg", "a.tif", "a.tiff"])
def test_imagem_e_aceita_pelo_formato_real(tmp_path: Path, name: str) -> None:
    path = tmp_path / name
    fmt = {"png": "PNG", "jpg": "JPEG", "jpeg": "JPEG", "tif": "TIFF", "tiff": "TIFF"}
    _drawn("x").save(path, fmt[name.split(".")[1]])
    check = check_format(path, OCR_ACCEPTED)
    assert check.identified
    assert not check.diverges


def test_conjuntos_de_sufixo() -> None:
    assert ".pdf" in OCR_ACCEPTED
    assert IMAGE_SUFFIXES < OCR_ACCEPTED
    assert ".xlsx" not in OCR_ACCEPTED

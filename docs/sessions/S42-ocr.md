# S42 — OCR de PDF escaneado ou imagem para planilha

> **Ciclo 0012:** item 11 do roadmap. Antes: S41k. Depois: S43 (0.5.0).
> **Porte:** G, dividida: **S42a** motor e núcleo · **S42b** ferramenta na UI,
> imagem no Drive, saída · **S42c** instalador, AppImage, ADR e docs. Só a S42a
> está detalhada.

## Objetivo

Ferramenta nova: PDF escaneado ou imagem → OCR → planilha. S42a: motor,
dependência no `uv.lock` e `core/ocr.py` puro e testado, sem UI.

## Fora de escopo

Reescrever as ferramentas; OCR de manuscrito; contrato de plugins. S42a: UI,
Drive, build e instalador.

## Decisões

- **D1 motor (dono, fechada): `tesserocr`** 2.13 (wheel `cp315` win/linux com a
  libtesseract dentro; manylinux_2_28 cabe no piso glibc 2.39). Descartados:
  RapidOCR (`onnxruntime` sem wheel `cp315`), EasyOCR (`torch` 120 MB+),
  `pytesseract` (exige `tesseract.exe` à parte), OCR do Windows (sem Linux).
- **D2 peso (dono, fechada): `por.traineddata` do `tessdata_best`** dentro do
  pacote (`src/xl_utils/ocr_data/`, entra no wheel pelo `uv_build`; ~12 MB).
- **D3 saída:** formato das linhas e se há `.csv` (hoje só `.xlsx`,
  `core/save.py:154`). Só afeta a S42b; a S42a devolve linhas cruas.

## Tarefas (S42a)

Lote 1 (dependência e dados; 1→2):
1. [x] Dono respondeu D1 (tesserocr) e D2 (tessdata_best)
2. [ ] `uv add tesserocr`; `por.traineddata` (D2) em `src/xl_utils/ocr_data/`
   com a `LICENSE` Apache-2.0 e um `README` de origem e versão —
   `pyproject.toml:12` · verificar: `tesserocr.tesseract_version()` · direto

Lote 2 (núcleo; 4 e 5 independentes, 3 usa o 4):
3. [ ] Criar `core/ocr.py`: `OcrPage(number, text)`, `OcrError`,
   `iter_ocr_pages(path, *, dpi=300)` (PDF: `pdfium` `page.render(scale=dpi/72)
   .to_pil()`, uma página por vez como `core/pdf.py:44`; imagem: Pillow, TIFF
   multipágina por `ImageSequence`), `tessdata_dir()` por `Path(__file__)`;
   API `PyTessBaseAPI(path=..., lang="por")` aberta uma vez por arquivo · direto
4. [ ] Filtro do `all_str` no texto: `_clean` vira `clean_text` público, sem
   mudar o comportamento — `core/pdf.py:62,77` · direto
5. [ ] `core/mime.py:20`: `IMAGE_SUFFIXES` (`.png .jpg .jpeg .tif .tiff .bmp`)
   e `OCR_ACCEPTED = IMAGE_SUFFIXES | {PDF_SUFFIX}`; conferir que o `puremagic`
   devolve esses sufixos (`.jpeg`×`.jpg`, `.tif`×`.tiff` em
   `_EQUIVALENT_SUFFIXES`, `core/mime.py:37`) · direto

Lote 3 (testes e docs):
6. [ ] `tests/test_ocr.py`: texto fictício desenhado com Pillow
   (`ImageFont.load_default(size=48)`) salvo em PNG, TIFF de 2 páginas e PDF só
   imagem (`Image.save("x.pdf")`); asserção “contém a palavra”, nunca igualdade;
   corrompido → `OcrError` · verificar: `uv run pytest tests/test_ocr.py` · direto
7. [ ] Linha de `core/ocr.py` em `docs/reference/architecture.md:63` (o
   `check_docs.py` exige) · verificar: `scripts/check_docs.py` · direto
Fim de cada lote: `verificador`; um commit `S42a:` por lote.

## Aceite (S42a)

- [ ] `iter_ocr_pages` lê PNG, TIFF multipágina e PDF escaneado fictícios, com
  emojis removidos e `\n` preservado; `core/` segue sem Flet (`test_layers`).
- [ ] Lint, formato, pyright, testes e docs verdes; dados só fictícios.
- [ ] S42 inteira: `ESCANEADO.pdf` (spike S28) vira planilha pelo `all_str` (S42b).

## Orçamento de contexto (~200 linhas)

`core/pdf.py` (81), `core/mime.py:1-60`, `tests/pdf_helpers.py`, linha 63 de
`architecture.md`; S42b: `controllers/cnj.py`, `ui/pages/{cnj,registry}.py`.

## Arquivos prováveis

S42a: `pyproject.toml`, `uv.lock`, `src/xl_utils/core/{ocr,pdf,mime}.py`,
`src/xl_utils/ocr_data/`, `tests/test_ocr.py`, `docs/reference/architecture.md`.
S42b: `controllers/ocr.py`, `ui/pages/{ocr,registry}.py`,
`ui/components/{file_input,tool_inputs}.py` (`accepts_pdf: bool` vira conjunto
aceito), `shared/drive.py:47-64` (MIMEs de imagem), `core/save.py` se houver CSV.
S42c: `scripts/build_{linux.sh,windows.ps1}` (`--add-data` do `ocr_data`,
`--collect-binaries tesserocr`), `installer/xl_utils.iss`, ADR novo, `ajuda.html`.

## Riscos

- `flet pack` pode não coletar as DLLs do `tesserocr` (S42c: testar o executável).
- A4 a 300 dpi ≈ 25 MB de bitmap: fechar página e imagem a cada volta.
- OCR leva segundos por página: S42b fora da UI thread, cancelável e com
  progresso como o CNJ (`controllers/cnj.py:100`). `core/` sem Flet.

## Próximo depois desta

S42b, S42c e S43 (release 0.5.0).
# S42c2 — Converter PDF para XLSX: documento inteiro em `core/tools/pdf_xlsx.py`

## Objetivo

Função pura que lê PDF ou imagem página a página e devolve duas tabelas `str`: a reconstruída
(páginas emendadas, cabeçalho repetido fora) e a aba `TEXTO` (`TEXTO`, `PÁGINA`, `TIPO PRESUMIDO`).

## Ponto de partida

S42c1 (`core/table/`, `PageTable`, `open_word_engine`: um motor por arquivo, quem chama fecha). Spike
fora do Git: `artifacts/spike_s42b/medir.py:20` (`merge`), `table.py:69` (`classify`), `gabarito/`.

## Tarefas

Lote 1 (base em `core/table/`, `core/ocr.py` e helpers; tarefas 1–3 independentes):
1. [x] Página sem tabela não perde o texto: `layout.text_only(words)` → `PageTable([], outside)` com
   `top=bottom=0`; `page.py:41,51` termina em `... or position_table(words) or text_only(words)`
   (`None` só sem palavras); `_outside` (`layout.py:110`) segue privado · verificar: teste novo em
   `tests/test_table_layout.py` · direto
2. [x] `PageTable.word_height: float = 0.0` (`layout.py:49`), preenchido em `page.py` com a mediana
   de `w.h` (coordenada da imagem recebida, não ampliada) · verificar: assert em `test_table_image.py` · direto
3. [x] `ocr._image_frames` → público `image_frames` (`ocr.py:56,99`, único chamador) · direto
4. [x] `tests/pdf_helpers.py`: `write_pdf_raw(path, pages: list[PdfPageSpec])` com stream livre e
   imagem opcional (XObject `/DeviceGray` 8 bits, `/FlateDecode` com `zlib`, posição e tamanho em pt);
   `write_pdf` passa a delegar; `table_stream(rows, title, note, footer, page_label, borders)` porta
   `fixtures.py:65` (Td por célula, `re S` na borda) · verificar: `pdfium` lê palavras e
   `get_objects(filter=[FPDF_PAGEOBJ_IMAGE])` acha 1 imagem · direto
Fim do lote 1: `verificador` e commit `S42c2: lote 1 (...)`.
Lote 2 (`src/xl_utils/core/tools/pdf_xlsx.py`, novo; depende do lote 1):
5. [x] `PageResult(number, table: PageTable | None, height: float, source: "texto"|"ocr")` e
   `iter_page_tables(path) -> Iterator[PageResult]`: PDF por `pdfium.PdfDocument` (erro → `OcrError`
   com a mensagem de `ocr.py:80`); imagem/TIFF por `image_frames`. Motor aberto **só no 1º OCR**
   (preguiçoso), fechado no `finally`; uma página em memória por vez · direto
6. [x] D4 por página: `pdf_words(page, TEXT_SCALE=150/72)` + render na mesma escala →
   `table_from_words`. Vai para OCR (render `OCR_DPI=200`) se não há palavras, **ou** se há imagem
   com área ≥ `IMAGE_AREA=0.25` da página (`PdfImage.get_bounds`) e `table_from_words` deu `rows`
   vazio. Logotipo pequeno nunca dispara OCR · direto
7. [x] Escala do OCR: 1ª passada `DEFAULT_SCALE` (2); se `word_height < SMALL_WORD_PX=12`, refaz
   com `scale=4` · verificar: script fora do Git (scratchpad) mede `print_excel.png` contra
   `gabarito/print_excel.json` (11×14, ≥ 97%) e o tempo · direto · ⚠ conselheiro (limiar e custo
   da 2ª passada)
8. [x] Testes `tests/test_pdf_xlsx.py` (D4): PDF textual → `source="texto"` sem abrir motor
   (monkeypatch em `pdf_xlsx.open_word_engine`, o nome importado, que falha); página só com imagem de `draw_table` → `ocr`;
   texto + logotipo 40×40 pt → `texto`; PNG e TIFF de 2 quadros → 2 `PageResult` · direto
Fim do lote 2: `verificador` e commit.
Lote 3 (emenda e aba `TEXTO`, mesmo arquivo; depende do lote 2):
9. [ ] `PdfTableCollector` (molde: `PdfCnjCollector`, `cnj.py:236`): `add(result)`; contadores
   `total_pages`, `ocr_pages`, `empty_pages` (sem palavras). Emenda: cabeçalho = 1ª linha da 1ª
   página com `rows`; em página ≥ 2 só a **1ª linha** sai se igual ao cabeçalho (chave: espaço
   colapsado + `casefold`, vazios à direita ignorados); dado igual no meio fica · direto
10. [ ] `table_frame()`: largura = máximo de colunas, linhas curtas completadas com `""` à direita;
   colunas = cabeçalho (vazio → `COLUNA N`, repetido → `NOME (2)`); `clean_text` (`core/pdf.py:77`)
   em cada célula; tudo `str` · direto
11. [ ] `text_frame()`: `TEXTO`, `PÁGINA` (str), `TIPO PRESUMIDO`; `classify` do spike: regex de
   numeração → `numeração de página`; `cy < top` → `título`; `cy > 0.92·height` → `rodapé`; senão
   `nota` (página sem tabela: `top=0`, logo nunca título) · direto
12. [ ] `pdf_to_tables(path) -> tuple[DataFrame, DataFrame]` (a S42d usa o iterador: progresso) · direto
13. [ ] Testes: PDF textual 2 páginas com e sem borda (título, nota, rodapé, "Página 1 de 2") →
   tabela igual ao gabarito, cabeçalho uma vez, 4 tipos na `TEXTO`; misto (pág. 1 texto, pág. 2
   imagem com o mesmo cabeçalho) → mesma tabela; coluna a mais na pág. 2 → completada · direto
14. [ ] `docs/reference/architecture.md:77`: linha de `core/tools/pdf_xlsx.py` (`iter_page_tables`,
   `PageResult`, `PdfTableCollector`, `pdf_to_tables`); a linha de `layout.py` (`:66`) ganha `text_only` · verificar:
   `uv run python scripts/check_docs.py` · direto
Fim do lote 3: `verificador` (inclui pyright) e commit; depois protocolo de fechamento.

## Fora de escopo

UI, controller e registro (S42d); build (S42e); teste completo com arquivo real (S42f).

## Aceite

- [ ] PDF textual, escaneado e misto viram a mesma forma de tabela; cabeçalho repetido some.
- [ ] Aba `TEXTO` com título, nota, rodapé e numeração nos PDFs de teste.
- [ ] PDF só de texto não abre o motor de OCR; logotipo não desvia página para OCR.
- [ ] Print do dono segue 11×14 e ≥ 97%; `pdf_xlsx.py` sem Flet; lint, pyright, testes e docs verdes.

## Arquivos prováveis

`core/tools/pdf_xlsx.py` (novo), `core/table/{layout,page}.py`, `core/ocr.py`, `tests/{pdf_helpers,
test_pdf_xlsx,test_table_layout,test_table_image}.py`, `docs/reference/architecture.md`.

## Riscos

- Imagem embutida no teste: se o OCR a 200 dpi falhar, embutir maior (palavra ≥ 20 px no render).
- 2ª passada a 4× dobra o tempo; cabeçalho lido diferente pelo OCR em cada página fica repetido.

## Próximo depois desta

S42d — ferramenta na UI (controller, página, registro, aviso do CNJ).

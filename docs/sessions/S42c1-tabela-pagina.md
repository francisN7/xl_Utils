# S42c1 — Converter PDF para XLSX: uma página vira tabela em `core/table/`

> Depende da S42b (modo e números do spike). **Porte: G** → dividida: **S42c1** (esta spec: uma
> página vira tabela) e **S42c2** (documento inteiro: D4, emenda, aba `TEXTO`). Renomear arquivo e
> roadmap ao abrir.

## Objetivo

S42c1: pacote `core/table/` que transforma **uma página** (imagem ou palavras do PDF) em `PageTable`
(células `str` + linhas fora da tabela), com grade, recuo para posição, deskew e linhas apagadas.
S42c2: `core/tools/pdf_xlsx.py` lê PDF/imagem por página (D4) e devolve a tabela emendada e a aba
`TEXTO` (`TEXTO`, `PÁGINA`, `TIPO PRESUMIDO`, Q3).

## Ponto de partida (do spike S42b)

[`../reference/spike-s42b-tabela.md`](../reference/spike-s42b-tabela.md); código em
`artifacts/spike_s42b/{words,table,medir}.py` (fora do Git; reescrever, nunca importar). Junção só de
linha com uma palavra encostada na borda; ampliação 4× para fonte pequena. Falta cobrir: PDF misto
(S42c2) e tabela sem borda com célula multilinha (S42c1).

## Fora de escopo

S42c1: D4, emenda de páginas, Q3, escala automática, `DataFrame` (S42c2). UI, controller e registro
(S42d); build (S42e). Tabela mesclada, rotação de 90°, colunas vazias sem borda.

## Tarefas (S42c1)

Lote 1: tarefas 1–4 (sem OCR nos testes). Lote 2: tarefas 5–8. 1 é pré-requisito; 2 e 3 independentes.

1. [ ] `uv add numpy` (já vem pelo pandas; o core passa a importá-lo) — `pyproject.toml:12-27` · verificar: `uv.lock` muda só o pacote raiz · direto
2. [ ] `core/table/__init__.py` (vazio) e `core/table/words.py`: `Word` (frozen, slots; `x0 y0 x1 y1 text conf`; `cx cy h`), `pdf_words(page, scale)` (charbox → palavra, corte em vão > 0,6× altura ou recuo; ignora espaço e `\x02\x03`; y de cima para baixo), `ocr_words(api, image, scale)` (`RIL.WORD`, caixa volta à escala original), `open_word_engine()` com `PSM.SINGLE_BLOCK` — reusar `LANGUAGE`, `OcrError`, `tessdata_dir` de `core/ocr.py:19,24,42`; motor aberto pelo chamador, um por arquivo (sem o cache global `_APIS` do spike) · direto
3. [ ] `core/table/layout.py`: `PageTable` (`rows`, `outside: list[OutsideLine(text, cy, h)]`, `top`, `bottom`, `mode` `"grade"|"posicao"`), `cluster_lines`, `join_cell`, `grid_table(ys, xs, words)`, `position_table(words)`, `drop_excel_band` — base `table.py:24-62,141-247` do spike; `grid_table` recebe as linhas prontas (sem numpy de imagem aqui). Constantes nomeadas no topo (0,6; 0,8; 60%) · direto
4. [ ] `tests/test_table_layout.py` com `Word` falsos: junção sem espaço só com 1 palavra encostada e herda caixa alta; 2 palavras não juntam; `—`/`|`/parênteses saem; continuação sem borda (1ª coluna vazia) cai na linha de cima; faixa A, B, C e coluna 1, 2, 3 do Excel somem; título acima vira `outside` · verificar: `uv run pytest tests/test_table_layout.py` · direto
5. [ ] `core/table/image.py`: `deskew` (±3°, passo 0,25, ignora < 0,2°), `grid_lines` (limiar 240; linha ≥ 70% da largura; vertical ≥ 75% da faixa; funde < 8 px; faixa grossa conta pela borda interna), `erase_lines` — base `table.py:83-138,272-285`; manter os valores do código, não os do texto da referência · direto
6. [ ] `core/table/page.py`: `table_from_image(image, api, *, scale=2.0)` = deskew → `grid_lines` → `erase_lines` → `ocr_words` → `grid_table` com `_bounds` (borda implícita) ou recuo para `position_table`; `table_from_words(image, words)` para PDF textual (grade da página renderizada + palavras do PDF na mesma escala). Devolve `PageTable | None` · direto
7. [ ] `tests/table_helpers.py` (`draw_table(rows, *, borders, size=22)` com `ImageFont.load_default(size=...)`, como `tests/test_ocr.py:12-16`; sem fonte do sistema, o CI é ubuntu) e `tests/test_table_image.py`: 4 colunas × 4 linhas de dados fictícios do spike (`fixtures.py:15-26`) com borda, sem borda, multilinha com borda, **multilinha sem borda** (novo), inclinada 1,5° (falha sem deskew, passa com); `pdf_words` sobre `tests/pdf_helpers.write_pdf` (ordem e y crescente) · verificar: `uv run pytest tests/test_table_*.py` < 15 s · direto
8. [ ] Linhas de `core/table/{words,layout,image,page}.py` no Mapa do core após `core/ocr.py` — `docs/reference/architecture.md:64`; medir o print do dono com script no scratchpad (`artifacts/spike_s42b/print_excel.png` + `gabarito/print_excel.json`, `scale=4`), sem commitar · verificar: `uv run python scripts/check_docs.py` · direto

## Aceite (S42c1)

- [ ] Fixtures desenhadas nos testes: forma certa e 100% das células (inclinada só com deskew).
- [ ] Multilinha sem borda: célula de 2 linhas numa célula só, sem linha extra.
- [ ] Print do dono (manual, `scale=4`): forma 11×14 sem a faixa do Excel e ≥ 97% das células.
- [ ] `core/table/` sem Flet (`tests/test_layers.py`); lint, formato, pyright, testes e docs verdes.

## S42c2 (só o objetivo; planejar na abertura)

`core/tools/pdf_xlsx.py`: D4 por página (`get_objects(filter=[FPDF_PAGEOBJ_IMAGE])` ou sem texto →
OCR), iterador por página (progresso/cancelar da S42d), escala pela altura de palavra (⚠ conselheiro),
emenda sem cabeçalho repetido, Q3, `clean_text` em cada célula, `DataFrame` `str`; `pdf_helpers` com
imagem embutida para o PDF misto; PDF textual de 2 páginas com título, nota e rodapé.

## Orçamento de contexto (~450 linhas)

Spike `words.py` (100) e `table.py` (285), `core/ocr.py` (110), `tests/test_ocr.py:1-60`, referência (36).

## Arquivos prováveis

`src/xl_utils/core/table/{__init__,words,layout,image,page}.py`, `tests/table_helpers.py`,
`tests/test_table_{layout,image}.py`, `pyproject.toml`, `uv.lock`, `docs/reference/architecture.md`.

## Riscos

- Fonte padrão do Pillow ≠ Liberation do spike: se a multilinha sem borda falhar, aumentar `size` antes
  de mexer na heurística; a calha de x falha com coluna vazia ou multilinha na 1ª coluna (fora de escopo).
- `pdf_words` em PDF com espaço desenhado como vão (sem caractere): conferir no teste do `write_pdf`.
- pyright no `tesserocr` (`RIL`, `PSM`): `# pyright: ignore[regra]  # motivo`, como em `core/ocr.py`.

## Próximo depois desta

S42c2 — documento inteiro (D4, emenda, aba `TEXTO`); depois S42d (UI).

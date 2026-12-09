# S42c2 — Converter PDF para XLSX: documento inteiro em `core/tools/pdf_xlsx.py` (rascunho)

> Depende da S42c1 (`core/table/`: `table_from_image`, `table_from_words`, `PageTable`). Plano
> detalhado na abertura (`planejador`). Porte previsto: M.

## Objetivo

Função pura que lê PDF ou imagem página a página e devolve duas tabelas `str`: a reconstruída
(páginas emendadas, cabeçalho repetido fora) e a aba `TEXTO` (`TEXTO`, `PÁGINA`, `TIPO PRESUMIDO`).

## Ponto de partida

- S42c1 entregou uma página → `PageTable` (`rows`, `outside: list[OutsideLine(text, cy, h)]`, `top`,
  `bottom`, `mode`). Motor de OCR aberto pelo chamador (`open_word_engine`, um por arquivo).
- Referência: [`../reference/spike-s42b-tabela.md`](../reference/spike-s42b-tabela.md); no spike,
  `artifacts/spike_s42b/medir.py` tem `merge` (emenda) e `classify`/`outside_lines` (Q3), fora do Git.
- Limiares: célula multilinha da imagem sai junta por espaço (decisão do dono, S42c).

## Tarefas previstas (o planejador refina)

1. D4 por página: `get_objects(filter=[FPDF_PAGEOBJ_IMAGE])` ou página sem texto → OCR
   (`table_from_image`); com texto → `table_from_words` (PDF misto).
2. Iterador por página (progresso e cancelar da S42d); imagem multipágina (TIFF) igual.
3. Escala do OCR pela altura de palavra (ampliação 4× para fonte pequena; ⚠ conselheiro).
4. Emenda das páginas sem repetir o cabeçalho; coluna a mais ou a menos entre páginas.
5. Aba `TEXTO` com Q3 (título, nota, rodapé, numeração de página) a partir de `outside`;
   `clean_text` em cada célula; `DataFrame` de `str`.
6. Testes: `pdf_helpers` com imagem embutida (PDF misto); PDF textual de 2 páginas com título,
   nota e rodapé.

## Fora de escopo

UI, controller e registro (S42d); build (S42e); teste completo com arquivo real (S42f).

## Aceite

- [ ] PDF textual, escaneado e misto viram a mesma forma de tabela; cabeçalho repetido some.
- [ ] Aba `TEXTO` com os três tipos presumidos nos PDFs de teste.
- [ ] `core/tools/pdf_xlsx.py` sem Flet; lint, formato, pyright, testes e docs verdes.

## Arquivos prováveis

`src/xl_utils/core/tools/pdf_xlsx.py`, `tests/pdf_helpers.py`, `tests/test_pdf_xlsx.py`,
`docs/reference/architecture.md`.

## Riscos

- Detectar imagem embutida no pypdfium2 (`get_objects`) em PDF só de texto com logotipo.
- Tabela que muda de colunas entre páginas; tempo do OCR em PDF longo.

## Próximo depois desta

S42d — ferramenta na UI (controller, página, registro, aviso do CNJ).

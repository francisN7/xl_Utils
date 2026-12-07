# S35 — Prévia com largura de coluna limitada

> **Ciclo 0012:** item 4 de **Do ciclo, em ordem** (`docs/roadmap/main.md`).

## Objetivo

Na prévia, uma coluna de texto longo (ex.: `DESCRIÇÃO`) não estica a tabela:
cada célula tem largura máxima e termina em `…`; a planilha de saída não muda.

## Contexto

- `ui/components/preview_table.py`, `_build_table` (l. ~106): `ft.DataCell(ft.Text(...))`
  sem largura nem `max_lines`; `data_row_max_height=36`.
- Armadilha conhecida (CURRENT): o Flutter só põe `…` com `max_lines`; sem
  limite, texto em caixa fixa corta ao meio.

## Fora de escopo

- Prévia expansível e 15 linhas (S36), embora seja a mesma tabela.
- Qualquer mudança no conteúdo gravado (`core/`).

## Tarefas

1. Constante de largura máxima da célula (ex.: `CELL_MAX_WIDTH` em
   `preview_table.py` ou `theme`), aplicada às células e ao cabeçalho:
   `ft.Text(..., max_lines=1, overflow=ft.TextOverflow.ELLIPSIS)` dentro de um
   `ft.Container(width=...)` ou com `DataColumn` limitado (medir o que o Flet 1.x aceita).
2. Texto completo acessível: `tooltip` na célula cortada (só quando passa do limite).
3. Testes headless em `tests/` (procure `grep -rn "PreviewTable\|_build_table" tests`):
   célula longa tem limite e `…`; valor curto intacto; `_cell` inalterado.
4. `verificador-visual` no `--web` (spike `artifacts/spike_s28/`, porta 8558,
   ficha com coluna longa) a 800/1440 px, dois temas: tabela legível, rolagem
   horizontal ok, console limpo.
5. `docs/reference/ui.md` (prévia) e `CHANGELOG.md` (Fixed).

## Aceite

- [ ] Coluna longa não passa da largura máxima e termina em `…`.
- [ ] Valor completo visível no tooltip; arquivo salvo idêntico.
- [ ] Testes novos; `ruff`/`pytest`/`check_docs` verdes.

## Orçamento de contexto (~200 linhas, ponto de partida)

`preview_table.py` inteiro (162 linhas), testes da prévia, seção da prévia em
`docs/reference/ui.md`.

## Arquivos prováveis

`src/xl_utils/ui/components/preview_table.py`, `src/xl_utils/ui/theme.py`,
testes da prévia, `docs/reference/ui.md`, `CHANGELOG.md`.

## Riscos

- `DataTable` do Flet pode ignorar largura do `Container`; conferir no `--web` cedo.
- Tooltip em 100 linhas × N colunas pode pesar: limitar ao texto cortado.

## Próximo depois desta

S36 — Prévia do resultado expansível e com 15 linhas (conferir `docs/roadmap/main.md`).

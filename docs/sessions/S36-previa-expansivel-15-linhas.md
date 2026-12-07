# S36 — Prévia do resultado expansível e com 15 linhas

> **Ciclo 0012:** item 5 de **Do ciclo, em ordem** (`docs/roadmap/main.md`).

## Objetivo

Em toda ferramenta que usa o `ResultPanel`, a prévia ganha um botão de expandir
(tela cheia, como o alinhamento do Mesclar) e mostra só as 15 primeiras linhas.

## Contexto

- `ui/components/preview_table.py`: `MAX_ROWS = 100`, vista fixa de 240 px
  (`set_frames`), células limitadas a `CELL_MAX_WIDTH` desde a S35.
- Modelo do botão: `ui/pages/merge.py` (`_maximize_button` com
  `ft.Icons.FULLSCREEN`, `_restore_button` com `FULLSCREEN_EXIT`,
  `OverlayHost.mount/show/hide`, l. ~45–135 e 219–229).
- `ResultPanel` (`ui/components/result_panel.py`, l. 44 e 210) é montado por
  `ToolLayout` e pelas páginas `cut`, `all_str`, `cnj`, `batch`, `merge`,
  `plugin_tool`: conferir se todas têm acesso a um `OverlayHost`.

## Fora de escopo

- Largura de célula (feita na S35).
- Mudar o que é gravado (`core/`) ou o número de linhas do arquivo salvo.

## Tarefas

1. `MAX_ROWS = 15`; texto da prévia em `docs/reference/ui.md` (“primeiras 15 linhas”).
2. Botão **Expandir** ao lado do título “Prévia” (visível só com frames); abre a
   mesma tabela (mesma aba selecionada) num painel de tela cheia via
   `OverlayHost`, com **Restaurar** (`FULLSCREEN_EXIT`) e Esc se o Flet permitir.
3. Trocar de aba no Dropdown dentro e fora do modo expandido fica em sincronia.
4. Testes headless: 15 linhas no máximo; botão invisível sem frames; expandir e
   restaurar mostram/escondem o painel; aba escolhida preservada.
5. `verificador-visual` no `--web` (`s28-plugins`, porta 8558,
   `artifacts/spike_s28/ficticias/DESCRICOES.xlsx`, 20 linhas) a 800/1440 px,
   dois temas, em uma ferramenta nativa e num plugin: expandir/restaurar ok,
   console limpo.
6. `docs/reference/ui.md` e `CHANGELOG.md` (Changed).

## Aceite

- [ ] Prévia mostra 15 linhas; arquivo salvo com todas.
- [ ] Expandir/restaurar em todas as ferramentas com `ResultPanel`.
- [ ] Testes novos; `ruff`/`pytest`/`check_docs` verdes.

## Orçamento de contexto (~300 linhas, ponto de partida)

`preview_table.py` (~190), `merge.py` l. 30–230 (padrão de maximizar),
`OverlayHost` (`grep -rn "class OverlayHost" src`), `result_panel.py` l. 29–60
e 200–215, `tests/test_preview_table.py`.

## Arquivos prováveis

`src/xl_utils/ui/components/{preview_table,result_panel,tool_layout}.py`,
`ui/pages/merge.py` (referência), `tests/test_preview_table.py`,
`docs/reference/ui.md`, `CHANGELOG.md`.

## Riscos

- Páginas sem `OverlayHost` à mão: pode ser preciso passá-lo pelo `ToolLayout`.
- Montar a tabela duas vezes (normal e expandida) dobra controles; preferir
  mover o mesmo controle ou reconstruir só ao expandir.

## Próximo depois desta

S37 — Aviso de “Lendo as abas...” que não some (conferir `docs/roadmap/main.md`).

# S33 — Rótulos longos das opções de plugin sem corte

> **Ciclo 0012:** item 2 de **Do ciclo, em ordem** (`docs/roadmap/main.md`).

## Objetivo

No cartão de Opções de um plugin, todo rótulo (caixa de seleção, campo de texto,
número e lista) aparece inteiro, quebrando linha, sem passar da borda direita.

## Contexto

- Visto na S28a (`--web`, 800×600, tema escuro): no Vínculo, “Manter apenas um
  campo vinculante — AGENDA” e “— FINANCEIRO” cortam na borda do cartão, sem
  quebra nem `…`. Já acontecia antes dos chips.
- Os controles saem de `ui/pages/plugin_tool.py:_control` (l. ~108–143):
  `ft.Checkbox(label=...)` não quebra o rótulo; `TextField`/`Dropdown` usam
  `label` flutuante, que também corta em largura estreita.
- O painel é `_options_panel` (l. ~91), uma `ft.Column` dentro do cartão de
  Opções do `ToolLayout`.
- Lição da S31: o Flutter só põe `…` com `max_lines`; texto sem limite em caixa
  fixa corta ao meio. Aqui a meta é quebrar, não cortar.

## Fora de escopo

- Opções das ferramentas nativas (só se o `grep` mostrar o mesmo padrão; aí
  anotar no backlog, não corrigir).
- Mudar o manifesto ou a API de plugin.

## Tarefas

1. `bool`: trocar o `label` do `ft.Checkbox` por uma `ft.Row` com o checkbox
   sem rótulo e um `ft.Text` que quebra (`expand=True`), com clique no texto
   alternando o valor; manter `controls[option.key]` apontando para o
   `ft.Checkbox` (o `_run` lê `.value`).
2. `text`/`int`/`dropdown`: conferir no `--web` se o rótulo corta; se cortar,
   rótulo como `ft.Text` acima do campo (quebrando) e campo sem `label`.
3. Testes em `tests/test_plugins_ui.py` (há `_find(layout.control, ft.Checkbox)`
   na l. ~229): rótulo longo vira texto que quebra; valor continua lido.
4. `verificador-visual` em `--web` (~800 e ~1440 px, dois temas) com um plugin
   de rótulo longo (spike `artifacts/spike_s31/` ou `spike_s29/`).
5. `docs/reference/ui.md` (seção de plugins) e `CHANGELOG.md` (Fixed).

## Aceite

- [ ] Rótulo longo de opção inteiro, quebrando linha, nas duas larguras e temas.
- [ ] Clicar no texto do rótulo marca/desmarca a caixa.
- [ ] Valores das opções chegam ao plugin como antes.
- [ ] `ruff`/`pytest`/`check_docs` verdes.

## Orçamento de contexto (~250 linhas, ponto de partida)

`ui/pages/plugin_tool.py` l. 85–160, `tests/test_plugins_ui.py` l. 200–260,
seção de plugins de `docs/reference/ui.md`.

## Arquivos prováveis

`src/xl_utils/ui/pages/plugin_tool.py`, `tests/test_plugins_ui.py`,
`docs/reference/ui.md`, `CHANGELOG.md`.

## Riscos

- Trocar o rótulo pode quebrar o teste que procura `ft.Checkbox` por `label`.
- Flet não é thread-safe; nada aqui sai da UI thread.

## Próximo depois desta

S34 — Textos do painel de resultado fiéis ao estado (conferir `docs/roadmap/main.md`).

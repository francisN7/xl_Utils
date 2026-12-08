# S41e — Dividir `tool_layout.py` e tirar o `OverlayHost`

> **Ciclo 0012:** item 10 de **Do ciclo, em ordem** (`docs/roadmap/main.md`),
> quinta das sessões de correção da S41 (custo M: um commit por lote).

## Objetivo

O item **D-div** de `docs/reference/code-review-s41.md` (tabela de divisões):
`ui/components/tool_layout.py` (1216 linhas) vira composição de partes
menores, com o `OverlayHost` em `ui/components/overlay_host.py`, sem mudar o
comportamento visível.

## Fora de escopo

- Dividir `result_panel.py` (E2-17, S41h) e o contrato de plugins (S41f);
  E2-8 e B22 (S41g).
- Baixos, exceto um no mesmo trecho que saia de graça.

## Tarefas

1. **`overlay_host.py`:** mover `OverlayHost` (hoje em `tool_layout.py:67`);
   `result_panel.py`, `preview_table.py`, `pages/cut.py` e `pages/merge.py`
   importam de lá (desfaz o ciclo de tipos com `TYPE_CHECKING`).
2. **Controladores de tela:** `ToolLayout` só monta a tela e compõe
   `InputController` (entradas, formatos e abas), `RunController`
   (`_begin`, `_execute*`, `_show_final_log`, cancelamento), `SaveController`
   (gravação local) e `DriveSaveFlow` (pasta e gravação no Drive).
3. **Estado ocupado único:** `_busy`/`_set_busy` (S41c) e `_record` (S41d)
   ficam num ponto só, usado pelos quatro.
4. Marcar “S41e feito” na linha D-div do relatório.

## Aceite

- [ ] Comportamento igual: testes existentes verdes sem mudar asserções
      (imports e atributos privados nos testes podem mudar de lugar).
- [ ] Nenhum módulo novo com mais de ~400 linhas; `architecture.md` e o
      code tour citam cada um (o `check_docs` exige).
- [ ] `verificador-visual` no `--web` (spike S28, `s28-plugins`, fila em
      `picks.txt`): Tratar texto, CNJ com PDF, Recortar, Mesclar em tela
      cheia, salvar em `output/`, dois temas.
- [ ] `ruff`/`pytest`/`check_docs` verdes.

## Orçamento de contexto (~300 linhas, ponto de partida)

- Linha D-div do relatório (~5) e as Armadilhas do `CURRENT.md` sobre
  `OverlayHost`, `_refresh()` e log final no loop.
- `tool_layout.py` por blocos (`grep -n "def "` e `offset`/`limit`); um
  `Explore` para mapear quais métodos cada controlador leva.
- Testes que tocam privados do layout: `test_layout*.py`,
  `test_format_check.py`, `test_drive_write.py`, `test_result_panel_s41c.py`,
  `test_cnj_pdf.py`.

## Arquivos prováveis

`ui/components/{tool_layout,result_panel,preview_table}.py`,
`ui/pages/{cut,merge}.py`, novos em `ui/components/`,
`docs/reference/{architecture,ui}.md`, `docs/guide/code-tour.md`.

## Riscos

- Flet não é thread-safe: o que roda em `to_thread` não pode passar a tocar
  controles ao mudar de classe; o log final segue entrando pelo loop.
- Testes usam atributos privados do `ToolLayout` (`_busy`, `_run_button`,
  `result`): manter fachadas ou ajustar só o acesso, nunca a asserção.
- Mudou `disabled`/`visible` antes de trabalho assíncrono: `_refresh()` antes.

## Próximo depois desta

S41h — Dividir `result_panel.py` (E2-17); depois S41f e S41g (conferir
`docs/roadmap/main.md`).

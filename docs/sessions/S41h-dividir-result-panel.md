# S41h — Dividir `result_panel.py`

> **Ciclo 0012:** item 11 de **Do ciclo, em ordem** (`docs/roadmap/main.md`),
> sexta das sessões de correção da S41 (custo M: um commit por lote).

## Objetivo

O item **E2-17** de `docs/reference/code-review-s41.md` (tabela de divisões):
`ui/components/result_panel.py` (578 linhas) vira composição de partes
menores (cabeçalho de status, ações de salvar, seção de log), com
`_apply_state` como caminho único dos `set_*` e `kind` como `Literal`, sem
mudar o comportamento visível.

## Fora de escopo

- O contrato de plugins e as divisões de `manifest`/`package`/`pages/plugins`
  (S41f); E2-8 e B22 (S41g).
- Baixos, exceto um no mesmo trecho que saia de graça (ex.: E2-16 `_page`,
  `_refresh` e `Dispatcher` repetidos, se a divisão já os tocar).

## Tarefas

1. **Estado:** `kind` vira `Literal` (`idle`, `info`, `running`, `ready`,
   `saving`, `success`, `error`…; conferir os usados) e os nove `set_*`
   passam todos por `_apply_state`, sem repetir as 8–12 atribuições.
2. **Partes:** cabeçalho de status e progresso, ações de salvar (Salvar,
   `output/`, Drive, abrir pasta/link) e seção de log (log, diagnóstico,
   copiar) em módulos próprios em `ui/components/`; `ResultPanel` mantém a
   API pública que `tool_run`, `tool_save`, `tool_drive_save` e as páginas usam.
3. Marcar “S41h feito” na linha E2-17 do relatório.

## Aceite

- [ ] Comportamento igual: testes existentes verdes sem mudar asserções
      (imports e atributos privados nos testes podem mudar de lugar).
- [ ] Nenhum módulo novo com mais de ~400 linhas; `architecture.md` e o
      code tour citam cada um (o `check_docs` exige).
- [ ] `verificador-visual` no `--web` (spike S28, `s28-plugins`, fila em
      `picks.txt`): executar, salvar em `output/`, erro de gravação, copiar
      log, prévia em tela cheia, dois temas.
- [ ] `ruff`/`pytest`/`check_docs` verdes.

## Orçamento de contexto (~300 linhas, ponto de partida)

- Linha E2-17 do relatório e as Armadilhas do `CURRENT.md` sobre
  `OverlayHost`, dispatcher do loop e `_refresh()`.
- `result_panel.py` por blocos (`grep -n "def "` e `offset`/`limit`); um
  `Explore` para mapear atributos por parte e o uso de privados nos testes.
- Testes: `test_result_panel_s41c.py`, `test_layout.py`, `test_save.py`,
  `test_drive_write.py`, `test_progress.py`, `test_cut.py`.

## Arquivos prováveis

`ui/components/{result_panel,preview_table,tool_run,tool_save,tool_drive_save}.py`,
novos em `ui/components/`, `docs/reference/{architecture,ui}.md`,
`docs/guide/code-tour.md`.

## Riscos

- O painel recebe chamadas da thread de trabalho via dispatcher
  (`set_dispatcher`): a parte nova não pode chamar `update()` fora dele.
- `test_layout.py` e `test_result_panel_s41c.py` trocam `_update_now` e
  `set_log` no painel: manter os nomes ou ajustar só o acesso.
- `kind`/`status` são lidos pelo `InputController` (aviso de “Lendo as
  abas”) e pelo `RunController` (fim sem resultado).

## Próximo depois desta

S41f — Dividir `manifest.py`, `package.py` e `pages/plugins.py`; depois S41g
(conferir `docs/roadmap/main.md`).

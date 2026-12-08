# S41d — Fonte única para regras duplicadas

> **Ciclo 0012:** item 10 de **Do ciclo, em ordem** (`docs/roadmap/main.md`),
> quarta das sessões de correção da S41 (custo M: um commit por lote).

## Objetivo

Os itens da tabela **Fonte única e camadas** de
`docs/reference/code-review-s41.md` marcados S41d (C5, C6, B3, E2-12, E1-13,
C18, D10, D11, E1-15, E1-17) com uma fonte só, sem mudar o comportamento
visível, salvo onde o relatório aponta erro (E2-12: o texto do seletor omite
`.xlsm` e `.htm`).

## Fora de escopo

- Dividir `tool_layout.py`/`result_panel.py` (S41e e S41h) e os arquivos de plugins
  (S41f); E2-8 e B22 (S41g).
- Baixos, exceto um no mesmo trecho que saia de graça.

## Tarefas

1. **`shared/`:** C5 (`write_atomic` único, temporário único e limpeza em
   erro; `profiles.py` já usa) e C6 (`app_dir()` único para
   `%LOCALAPPDATA%/xl_utils` e `~/.xl_utils`).
2. **Plugins e formatos:** B3 (`core/plugins/naming.py` com os nomes reservados
   do Windows); E2-12 (`ALLOWED_EXTENSIONS` e o texto do seletor vêm de
   `core.mime`).
3. **Lote e prelúdio:** E1-13 (`batch.run_each(...)` para Tratar texto, CNJ e
   Recortar; só o CNJ cancela dentro do arquivo); C18 (`load_selected(...)`
   único nos controllers, log “Arquivo:”/“Tipo detectado” na mesma ordem).
4. **UI → core/controller:** D10 (`core.io.list_sheets(path, accepted)` devolve
   `[PDF_SHEET]`); D11 (registro de log + `set_log` + diagnóstico num helper
   do `ToolLayout`, limpeza em `ToolState.start_run()`/`fail()`; respeitar o
   log final no loop da S41c); E1-15 (Recortar guarda valores, não controles,
   e valida no controller com `InputError`); E1-17 (regra de saída do plugin
   em `controllers/plugins.execute_plugin`).
5. Marcar “S41d feito” na coluna **Sessão** do relatório.

## Aceite

- [ ] Comportamento igual antes e depois: testes existentes verdes sem mudar
      asserções (exceto E2-12), mais um teste por fonte única nova.
- [ ] Log de diagnóstico na mesma ordem nas quatro ferramentas (teste).
- [ ] `verificador-visual` no `--web` (spike S28): Tratar texto, CNJ com PDF,
      Recortar com ordenação e um plugin, dois temas.
- [ ] `ruff`/`pytest`/`check_docs` verdes.

## Orçamento de contexto (~300 linhas, ponto de partida)

- `docs/reference/code-review-s41.md`, tabela **Fonte única e camadas** (~15);
- os trechos citados (`offset`/`limit`) e os testes vizinhos
  (`test_accounts.py`, `test_settings*.py`, `test_plugin_*.py`,
  `test_layout*.py`, `test_cut.py`, `test_cnj*.py`, `test_all_str.py`).
- Na S41c bastaram o relatório, os trechos e `docs/reference/ui.md` e
  `architecture.md` para atualizar a prosa; `core/errors.py` (S41c) já tem
  `InputError` para o E1-15.

## Arquivos prováveis

`src/xl_utils/shared/{accounts,drive_auth,drive_cache,drive_store,settings,profiles}.py`,
`shared/plugins/install.py`, `core/plugins/{package,manifest}.py`,
`core/{io,mime}.py`, `controllers/*.py`, `ui/pages/{batch,all_str,cnj,cut,plugin_tool}.py`,
`ui/components/{file_input,tool_layout}.py`, `ui/state.py`.

## Riscos

- `write_atomic` e `app_dir()` mexem em contas, token e preferências: testes
  isolam `LOCALAPPDATA` e o chaveiro; nunca tocar no perfil real.
- O log de diagnóstico muda de ordem em alguma ferramenta: conferir no teste
  e no `ajuda.html` se algo citar a ordem.
- Flet não é thread-safe: o `run_each` não pode atualizar a tela da thread.

## Próximo depois desta

S41e — Dividir `tool_layout.py` e tirar o `OverlayHost`; depois S41h, `result_panel.py` (conferir `docs/roadmap/main.md`).

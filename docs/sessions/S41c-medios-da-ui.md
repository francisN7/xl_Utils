# S41c — Corrigir os médios da UI

> **Ciclo 0012:** item 10 de **Do ciclo, em ordem** (`docs/roadmap/main.md`),
> terceira das sessões de correção da S41 (custo G: dividir em lotes).

## Objetivo

Os médios da tabela **Interface** de `docs/reference/code-review-s41.md`
(D0–D6, D8, E1-2, E1-7–E1-9, E1-11, E2-1, E2-3–E2-7, E2-9, E2-10) corrigidos,
com teste headless para cada bug de comportamento e conferência no `--web`.

## Fora de escopo

- Fonte única ampla (S41d) e divisão de `tool_layout.py`/`result_panel.py`
  (S41e); baixos, exceto um no mesmo trecho que saia de graça.
- Regras do core fechadas na S41a/S41b.

## Tarefas

1. **Estado “ocupado” único** em `ui/components/tool_layout.py` (executando,
   salvando, escolhendo pasta): D2, D3 (confirmar a suspeita antes), D1 com o
   Cancelar da barra voltando a “pronto para salvar” e a raiz do Drive só na
   recusa (adendo no ADR 0018, decisão do dono na S41).
2. **Painel parado e entradas:** D0 (`_idle_message` olha `self._formats`), D4
   (erro de entrada próprio no core; `WorkbookReadError` para `core/io`), D5
   (handler que não chama `result.set_*`: confirmar), D6 (`_inputs_changed`
   única), D8 (seleção de abas por caminho: confirmar).
3. **Plugins:** E1-2 (`_busy` no `confirm`, lista desabilitada; confirmar).
   Visto na S41a, sem reproduzir: instalação parada em “Conferindo o
   pacote...” no `--web`; se voltar, investigar aqui.
4. **Mesclar:** E1-7 (cache por assinatura e `to_thread`), E1-8
   (`reconcile_groups` pura no core), E1-9 (tela cheia; testar no `--web`).
5. **CNJ:** E1-11 (log parcial depois de `outcomes`).
6. **Tema e painel de resultado:** E2-1 (paleta clara sem hex repetido), E2-3,
   E2-4 (log em lista, últimas N linhas), E2-5 (clipboard do Flet com aviso),
   E2-6 (`_apply_state` zera os campos de saída).
7. **Drive:** E2-7 (gravação parcial carrega `saved`), E2-9 (`busy_reason`),
   E2-10 (salvar perfil antes de fechar o diálogo).
8. Marcar “S41c feito” na coluna **Sessão** do relatório.

## Aceite

- [ ] Cada bug com teste que falhava antes; suspeitas (D3, D5, D8, E1-2, E1-9,
      E2-3) confirmadas ou descartadas com evidência.
- [ ] `verificador-visual` no `--web` (spike S28) nos fluxos tocados, dois temas.
- [ ] `ruff`/`pytest`/`check_docs` verdes; adendo no ADR 0018.

## Orçamento de contexto (~350 linhas, ponto de partida)

- `docs/reference/code-review-s41.md`, tabela **Interface** (~25);
- os trechos citados (`offset`/`limit`) e os testes vizinhos
  (`test_tool_layout*.py`, `test_result_panel*.py`, `test_merge*.py`,
  `test_plugins_ui.py`, `test_drive_session.py`, `test_cnj_pdf.py`).
- Na S41b bastaram o relatório e os trechos citados, mais o guia de plugins e
  os ADRs tocados; a UI deve pedir também `docs/reference/ui.md`.

## Arquivos prováveis

`src/xl_utils/ui/components/{tool_layout,result_panel,top_menu,account_settings}.py`,
`ui/pages/{merge,plugins,cnj}.py`, `ui/{drive,theme,state}.py`,
`core/tools/merge.py`, `docs/adr/0018-*`, os testes e `CHANGELOG.md`.

## Riscos

- O estado “ocupado” mexe em todos os fluxos de execução e gravação: rodar o
  `pytest` inteiro e conferir no `--web` executar, salvar, cancelar e o Drive.
- Mudou `disabled`/`visible` e vai esperar trabalho assíncrono? `_refresh()`
  antes (armadilha da S37).
- Flet não é thread-safe: atualizações de tela só pelo loop (lição da S41a).

## Próximo depois desta

S41d — Fonte única (conferir `docs/roadmap/main.md`).

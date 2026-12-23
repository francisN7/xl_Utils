# S47 — Contrato de plugins alinhado com o xl_U-Plugins

**Porte:** M (a confirmar na abertura)

**Design:** sem interface (se decidirem esconder os chips de abas, vira galeria)

## Objetivo

Cada afirmação do contrato em `docs/plugins/` bate com o código, já com a API
2.3, e o xl_U-Plugins não contradiz essa fonte.

## Fora de escopo

Página Plugins (S48); release (S49); tela ou recurso novo de plugin.

## Tarefas

Detalhadas pelo `planejador` na abertura. Ponto de partida: os itens de
“Contrato de plugins: sessão conjunta” em `docs/roadmap/main.md`.

1. Marcação inicial das abas: documentar a regra real e conferir a ordem inversa.
2. ADR 0035, Contexto: registrar a correção sem reescrever o histórico.
3. Chips × `all_sheets`: decidir (dono) entre opção nova ou só documentar.
4. Conferir `api_version`, `min_app_version`, `reader`, `request.sheets` e
   `request.ui` nos dois repositórios, inclusive o guia de lá.

## Aceite

- [ ] cada afirmação do contrato com um teste ou uma linha de código citada
- [ ] `xl_U-Plugins` (guia e `vinculos.md`) sem contradição com `docs/plugins/`

## Orçamento de contexto (~1000 linhas, ponto de partida)

`docs/plugins/{api,manifesto,ui-e-opcoes,versionamento}.md`, ADR 0035.

## Arquivos prováveis

`docs/plugins/`, `shared/plugins/{api,reader}.py`, `core/tools/sheets.py`,
`ui/state.py`.

## Riscos

Mexe em dois repositórios: confirmar com o dono antes de editar o outro.

## Próximo depois desta

S48 — página Plugins.

# S45b — Formulário e área livre no app

**Porte:** M (a confirmar na abertura)

**Design:** aplica o aprovado (ADR 0043, “Design aprovado”)

## Objetivo

No app, o plugin abre o formulário e a área livre e recebe a resposta.

## Fora de escopo

Tabela de revisão (S45c) e atualizar plugin (S45d).

## Tarefas

Detalhadas pelo `planejador` na abertura. Pontos de partida:

1. Passar `present` (`ui/pages/plugin_tool.py`); ele roda na thread do `run`, então vai ao loop da UI.
2. Formulário e área livre como no ADR 0043 (“Design aprovado”): passo na página, caixa identificada, estados, confirmações e marca na barra lateral. Campo de coluna único ou múltiplo.
3. Não abrir se `pending.done`; `PendingAsk.close()` em `page.on_close` (desktop) e `page.on_disconnect` (web).
4. Falha de `build`/`read` vira `PendingAsk.fail` (`screen_failed`, só o tipo); `ValueError` de `read` mantém a tela.
5. Conferir no executável um controle Flet que o app não usa.

## Aceite

- [ ] um plugin de teste pergunta e recebe no app
- [ ] cancelar, fechar a tela e fechar o app não deixam thread presa
- [ ] nenhum valor de célula vai para o log

## Orçamento de contexto (~1000 linhas, ponto de partida)

ADRs 0042 e 0043, `core/plugins/{screens,custom_screen}.py`, `shared/plugins/ui_bridge.py`, `ui/pages/plugin_tool.py`, `ui/components/tool_run.py`, `app.py`.

## Riscos

Thread presa ao fechar: usar o resultado da medição da S45a.

## Próximo depois desta

S45c — revisão em tabela.

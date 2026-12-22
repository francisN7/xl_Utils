# S45c — Revisão em tabela

**Porte:** M (a confirmar na abertura)

**Design:** aplica o aprovado (ADR 0043, “Design aprovado”)

## Objetivo

No app, o plugin abre a revisão com 5 mil linhas, com busca, filtro e ação em lote, e recebe a resposta.

## Fora de escopo

Grupos (S46) e atualizar plugin (S45d).

## Tarefas

Detalhadas pelo `planejador` na abertura. Pontos de partida:

1. Regra de pendência no contrato; proposta: `pending=(coluna choice editável, valor)`; filtros e lote saem das `choices`.
2. Tela do ADR 0043, em páginas de 50 linhas (medição no mesmo ADR).

3. Reaproveitar `PluginQuestions` e `PluginStep` (S45b); o host hoje recusa `ReviewScreen`. Renderizar sempre por `_render`.

## Aceite

- [ ] 5 mil linhas sem travar
- [ ] nenhum valor de célula vai para o log

## Orçamento de contexto (~1000 linhas, ponto de partida)

ADRs 0042 e 0043, `core/plugins/screens.py`, `ui/components/preview_table.py`, medição em `artifacts/spike_s45/`.

## Riscos

Desempenho da tabela editável no Flet.

## Próximo depois desta

S45d — atualizar plugin no app.

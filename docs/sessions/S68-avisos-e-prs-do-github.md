# S68 — Avisos de segurança e PRs automáticos

**Porte:** M

**Design:** sem interface

## Objetivo

Alertas, PRs e issues de robô deste repositório levantados e resolvidos ou com ordem aprovada pelo dono.

## Fora de escopo

Outros repositórios; funcionalidade nova; avisos de licença de terceiros (backlog).

## Tarefas

A detalhar pelo `planejador` na abertura.

## Aceite

- [ ] Alertas do Dependabot, code scanning e secret scanning listados, cada um com destino
- [ ] PRs e issues de robô listados, cada um com destino
- [ ] lint, tipos, testes e docs verdes

## Orçamento de contexto (~200 linhas, ponto de partida)

Saída do `gh api` (alertas) e os trechos dos testes apontados.

## Arquivos prováveis

`tests/{test_drive_pick,test_drive_flow,test_embed_credentials,test_drive_web_pick,plugin_helpers,test_plugins_ui}.py`,
`.github/`.

## Riscos

Em 2026-12-26: 7 alertas de code scanning, todos em `tests/` (aparentes falsos positivos); nenhum PR aberto.
Descartar alerta é do dono.

## Próximo depois desta

Fechar o ciclo 0015, se nada ficar aberto.

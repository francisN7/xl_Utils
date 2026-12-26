# S66 — Exceção em controle do plugin

**Porte:** M

**Design:** precisa de galeria (o que aparece quando um controle do plugin falha
não está decidido; reclassificar se o plano só reaproveitar o estado de erro
aprovado)

## Objetivo

Exceção em `on_click`/`on_change` de controle do plugin não mostra a mensagem
(pode ter conteúdo de célula) nem encerra a sessão (item 20 do ciclo 0014).

## Fora de escopo

Sandbox para plugins e a publicação da 0.7.0 (item 21).

## Tarefas

A detalhar pelo `planejador` na abertura.

## Aceite

- [ ] Plugin fictício com manipulador que levanta: a mensagem não aparece na tela nem no log
- [ ] Vale para a página do plugin e para a área livre
- [ ] lint, tipos, testes e docs verdes

## Orçamento de contexto (~300 linhas, ponto de partida)

`ui/components/plugin_page.py`, `ui/components/plugin_free_area.py`,
`docs/plugins/ui-e-opcoes.md` (perto da linha 210), ADRs 0043 e 0044.

## Arquivos prováveis

`ui/components/{plugin_page,plugin_free_area}.py`, `shared/plugins/api.py`,
`tests/test_plugins_ui.py`.

## Riscos

O Flet pode não dar um ponto único para interceptar manipuladores, inclusive os
criados depois da montagem: conferir com um spike antes de fechar o plano.

## Próximo depois desta

S67 — item 21, publicar a `v0.7.0`.

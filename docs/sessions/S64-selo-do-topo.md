# S64 — Selo do topo durante a execução e na falha

**Porte:** M

**Design:** precisa de galeria (estados do selo sem decisão registrada)

## Objetivo

O selo do topo das ferramentas e páginas de plugin deixa de dizer “Pronto”
durante a execução e depois de uma falha (itens 17 e 19 do ciclo 0014).

## Fora de escopo

Barra de andamento com contagem, os outros itens do ciclo e a publicação da 0.7.0.

## Tarefas

1. Reproduzir os dois casos (hoje o selo é texto fixo).
2. Galeria dos estados do selo (textos, cores, ícones).
3. Aplicar o aprovado, com testes.

## Aceite

- [ ] O selo acompanha execução, sucesso, falha e cancelamento
- [ ] lint, tipos, testes e docs verdes

## Orçamento de contexto (~350 linhas, ponto de partida)

`ui/components/tool_layout.py` (selo), `ui/components/tool_run.py`,
`ui/components/result_panel.py`, `ui/pages/plugin_tool.py`.

## Arquivos prováveis

`ui/components/{tool_layout,tool_run}.py`, testes de UI.

## Riscos

Ferramentas nativas e plugins compartilham o layout; o selo preso num estado
velho sem `update()`.

## Próximo depois desta

S65 — próximo item aberto do ciclo (conferir `docs/roadmap/main.md`).

# S62 — Páginas em janela abaixo de 600 px

**Porte:** M

**Design:** precisa de galeria (mudança visual)

## Objetivo

Abaixo de 600 px, ferramentas e Plugins se leem sem texto quebrando letra a
letra (item 13 do ciclo 0014).

## Fora de escopo

Os outros itens do ciclo e a publicação da 0.7.0. Os itens 14 (cabeçalho de
Plugins a 800 px) e 16 (Plugins a 600×700) tocam o mesmo cabeçalho: no plano,
perguntar ao dono se entram juntos.

## Tarefas

1. Reproduzir no `--web` a 375, 600 e 800 px, ferramentas e Plugins.
2. Galeria: colunas das ferramentas empilhadas e botões do cabeçalho de Plugins
   abaixo do título; o dono aprova antes do código.
3. Aplicar o aprovado, com testes, e conferir nos dois temas.

## Aceite

- [ ] Sem quebra letra a letra a 375 px nas ferramentas e em Plugins
- [ ] lint, tipos, testes e docs verdes

## Orçamento de contexto (~300 linhas, ponto de partida)

`ui/theme.py` (`TOP_BAR_BREAKPOINT`, `menu_band`), `ui/pages/plugins.py`
(`_build_list`) e o layout das páginas de ferramenta em `ui/components/`.

## Riscos

Mexer em controle fora da tela dessincroniza o Flet (`docs/guide/armadilhas.md`);
a janela larga não pode mudar.

## Próximo depois desta

S63 — próximo item aberto do ciclo (conferir `docs/roadmap/main.md`).

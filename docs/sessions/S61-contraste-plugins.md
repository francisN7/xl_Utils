# S61 — Contraste do texto secundário nos cartões de Plugins

**Porte:** P

**Design:** precisa de galeria (mudança visual)

## Objetivo

Texto secundário legível no tema Dracula nos cartões de Plugins: id · versão,
caminho e ajuda do cabeçalho (item 12 do ciclo 0014).

## Fora de escopo

Os outros itens do ciclo, o layout em janela estreita e a publicação da 0.7.0.

## Tarefas

1. Medir o contraste dos textos citados nos dois temas (visto só a olho).
2. Galeria com as opções de cor; o dono aprova antes do código.
3. Aplicar o aprovado e conferir nos dois temas.

## Aceite

- [ ] Contraste medido antes e depois
- [ ] lint, tipos, testes e docs verdes

## Orçamento de contexto (~250 linhas, ponto de partida)

`ui/components/plugin_cards.py`, `ui/pages/plugins.py` e as paletas em `ui/theme.py`.

## Riscos

`MUTED` é usado no app todo (no menu da conta, sobre `SURFACE`, mede cerca de
2,5:1 no escuro): mudar o token afeta outras telas.

## Próximo depois desta

S62 — item 13 do ciclo (conferir `docs/roadmap/main.md`).

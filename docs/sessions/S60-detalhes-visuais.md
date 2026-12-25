# S60 — Detalhes visuais finos

**Porte:** M

**Design:** precisa de galeria (mudança visual)

## Objetivo

Alinhar detalhes visuais finos (item 11 do ciclo 0014). Exemplo visto pelo
dono: o círculo de hover da engrenagem do menu do topo não fica centrado no
ícone. Varrer os outros botões de ícone atrás do mesmo desalinhamento.

## Fora de escopo

Os outros itens do ciclo e a publicação da 0.7.0.

## Aceite

- [ ] Hover centrado na engrenagem e nos botões de ícone conferidos, dois temas
- [ ] lint, tipos, testes e docs verdes

## Orçamento de contexto (~300 linhas, ponto de partida)

`ui/components/top_menu.py` e os usos de `ft.IconButton` em `ui/`.

## Riscos

O desalinhamento pode vir do Flet, sem ajuste simples no app.

## Próximo depois desta

S61 — item 12 do ciclo (conferir `docs/roadmap/main.md`).

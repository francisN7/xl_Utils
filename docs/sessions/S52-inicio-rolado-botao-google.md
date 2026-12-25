# S52 — Botão “Entrar com Google” no Início rolado

**Porte:** P

**Design:** aplica o aprovado

## Objetivo

Com o Início rolado, o botão “Entrar com Google” continua legível, sem o texto
se embaralhar com os cartões (item 3 do ciclo 0014).

## Fora de escopo

Redesenhar o menu do topo ou o Início; os outros itens do ciclo.

## Tarefas

1. Reproduzir no `--web`, 800 e 1024 px, dois temas.
2. Dar ao botão (ou à faixa do topo) o fundo já usado no tema.
3. Conferir com o `verificador-visual`.

## Aceite

- [ ] Início rolado a 800 e 1024 px, dois temas, sem texto sobreposto
- [ ] lint, tipos, testes e docs verdes

## Orçamento de contexto (~300 linhas, ponto de partida)

`ui/components/top_menu.py`, a montagem do Início em `app.py` e `ui/theme`.

## Arquivos prováveis

`src/xl_utils/ui/components/top_menu.py`.

## Riscos

Se a correção exigir visual novo, vira galeria antes do código.

## Próximo depois desta

S53 — item 4 do ciclo (conferir `docs/roadmap/main.md`).

# S70 — Simbologia de cores

**Porte:** M

**Design:** precisa de galeria

## Objetivo

Cada cor do app com um significado só, decidido pelo dono em galeria, escrito
num padrão com cores extras para casos futuros e aplicado nas telas.

## Fora de escopo

Início (itens 6 e 7), andamento real (8), páginas de retorno (9); mudar layout.

## Tarefas

A detalhar pelo `planejador` na abertura: levantar onde cada token é usado,
galeria, padrão (em `docs/reference/`) e aplicação.

## Aceite

- [ ] Levantamento de todas as cores, com onde e para quê
- [ ] Galeria aprovada antes do código
- [ ] Padrão escrito; contraste de texto de ao menos 4,5:1 nos dois temas
- [ ] lint, tipos, testes e docs verdes

## Orçamento de contexto (~300 linhas, ponto de partida)

`ui/theme.py`, `grep` de `theme.palette.` em `ui/`, tabela de tokens em
`docs/reference/ui.md`, ADR 0013 e adendos.

## Arquivos prováveis

`src/xl_utils/ui/`, `tests/test_theme.py`.

## Riscos

Vistos na S69: avisos em vermelho na janela de atualizar plugin e o × que
cancela a escolha no Drive. A troca de tema mapeia por valor: token novo exige
hex próprio nos dois temas.

## Próximo depois desta

Itens 6 e 7: Início (conferir `docs/roadmap/main.md`).

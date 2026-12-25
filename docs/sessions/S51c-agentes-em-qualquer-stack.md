# S51c — Agentes e skills em qualquer stack, app nativo e projeto sem Git

**Porte:** M (conferir na abertura; se não couber, o `planejador` divide)

**Design:** sem interface

## Objetivo

Os subagentes, as skills de sessão e os checks funcionam em projeto de outra
linguagem, com app nativo, mobile ou TUI, e sem Git.

## Fora de escopo

Motor do hook, salvo o que um item daqui exigir; editar cópias em `.claude/` de
projetos (só via `sincronizar-regras`); código do app.

## Base (conferir na abertura)

- `verificador-visual` exige URL (app nativo, mobile, TUI); a guarda de ler
  vários `.md` barra também `Explore` e `planejador`.
- `verificador.md` e `revisor-de-docs.md` só citam manifestos de Python, JS e
  `Makefile`; `project-context-init` não cobre outras stacks; os checks não
  pulam `target/`, `vendor/`, `bin/`, `obj/`, `.gradle/`.
- Projeto sem Git: `session-start`, encerramento e `revisor-de-codigo`.
- `project-context-init` e `ROADMAP-README.template.md` resumem o fechamento de
  ciclo sem “objetivo definido” (alinhar é opcional).
- Resíduo da S51b: opção que enfraquece o lint declarado (`--exit-zero`,
  `--select`) ainda conta (`~/Apps/Rules/hooks/subagentes.py`, `NARROW_RE`).

## Tarefas

A detalhar pelo `planejador` na abertura.

## Aceite

- [ ] cada item da Base resolvido ou descartado com motivo
- [ ] testes do hook e do sync verdes; nada em `~/Apps/Rules` mudou sem OK

## Orçamento de contexto (~900 linhas, ponto de partida)

Esta spec, `~/Apps/Rules/agents/`, as skills em `~/Apps/Codes/agent-skills/` e os
checks de docs.

## Arquivos prováveis

`~/Apps/Rules/agents/`, `~/Apps/Codes/agent-skills/{session-start,project-context-init}/`.

## Riscos

- Outra sessão pode estar commitando em `~/Apps/Rules`: commit só por caminho.

## Próximo depois desta

Próximo item do ciclo 0014 (`docs/roadmap/main.md`).

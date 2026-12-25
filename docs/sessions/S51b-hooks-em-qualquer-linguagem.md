# S51b — Validação e commit dos hooks em qualquer linguagem

**Porte:** M (conferir na abertura; se não couber, o `planejador` divide)

**Design:** sem interface

## Objetivo

Em projeto de qualquer linguagem, a validação do `verificador` conta, o commit
só passa com resultado verde e o que o formatador precisa rodar não é negado.

## Fora de escopo

Agentes e skills em outras stacks, app nativo e projeto sem Git (S51c); editar
cópias em `.claude/` de projetos (só via `sincronizar-regras`); código do app.

## Base (`HOOK` = `~/Apps/Rules/hooks/subagentes.py`; linhas de 2026-12-24)

- `classify_validation` (HOOK:322) só conhece Python, JS e `make`: em Rust, Go,
  Java, C# ou PHP o commit de código fica sempre negado. Rumo: ler os comandos
  que o projeto declara, com a lista embutida de reserva; sem nenhum, avisar em
  vez de travar.
- `is_report` (HOOK:970) aceita qualquer `RESULTADO:`, até `vermelho`: exigir
  verde, com teste. Um só validador reconhecido não pode valer por todos.
- Sem `python3` o hook sai 0 calado (`HOOK_CMD` em
  `agent-skills/sincronizar-regras/scripts/sync_rules.py`).
- `npm run lint -- --fix` e `make lint` são negados, contra o que o
  `verificador` e o encerramento mandam rodar.
- `xl-utils-plugin` (HOOK:362) e `check_architecture.py` (HOOK:80) são de
  projeto.
- Conferir na abertura: captura no `claude-in-chrome` negada sem a ferramenta
  nos agentes; `pytest --collect-only`, `--version` e subpasta contando como
  suíte.

## Tarefas

A detalhar pelo `planejador` na abertura.

## Aceite

- [ ] validação reconhecida em projeto de linguagem não prevista, com teste
- [ ] relatório vermelho ou incompleto não libera commit
- [ ] testes do hook verdes; nada em `~/Apps/Rules` mudou sem OK

## Orçamento de contexto (~900 linhas, ponto de partida)

Esta spec, `HOOK`, o teste dele, `sync_rules.py` e `~/Apps/Rules/agents/README.md`.

## Arquivos prováveis

`~/Apps/Rules/hooks/`, `~/Apps/Codes/agent-skills/sincronizar-regras/`.

## Riscos

- `~/Apps/Rules` tem `guia-de-atualizacao.md` e `regras-de-design.md` do dono sem
  commit: não misturar no commit nem levar no sync sem OK.
- Hook mais rígido pode travar o commit da própria sessão: testar antes do sync.

## Próximo depois desta

S51c. Base, a conferir na abertura dela:

- `verificador-visual` exige URL (app nativo, mobile, TUI); a guarda de ler
  vários `.md` barra também `Explore` e `planejador`.
- `verificador.md` e `revisor-de-docs.md` só citam manifestos de Python, JS e
  `Makefile`; `project-context-init` não cobre outras stacks; os checks não
  pulam `target/`, `vendor/`, `bin/`, `obj/`, `.gradle/`.
- Projeto sem Git: `session-start`, encerramento e `revisor-de-codigo`.
- `project-context-init` e `ROADMAP-README.template.md` resumem o fechamento de
  ciclo sem “objetivo definido” (alinhar é opcional).

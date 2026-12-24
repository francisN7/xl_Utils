# S51 — Repositório no padrão das skills

**Porte:** M (a confirmar na abertura)

**Design:** sem interface

## Objetivo

A estrutura do repositório bate com o padrão das skills de sessão, e as skills
seguem os próprios protocolos de edição e de estado.

## Fora de escopo

Revisão profunda do conteúdo de todos os `.md` (é a `docs-review`, só sob
pedido); código do app; release.

## Tarefas

1. Conferir o repositório contra `project-context-init` (estrutura, ciclo de
   vida, orçamentos, modelos e auditoria rápida).
2. Conferir se `session-start`, `project-context-init` e `docs-review` concordam
   entre si sobre quem edita o quê e quando, e achar o passo que deixou o
   encerramento da S49 (`c70cba0`) apagar “Do ciclo, em ordem”.
3. Corrigir o repositório. Ajuste nas skills (`~/Apps/Codes/agent-skills`) é
   outro repositório: propor ao dono antes de editar.

## Aceite

- [ ] lista das diferenças, cada uma corrigida ou recusada pelo dono
- [ ] a causa da perda da seção do backlog está apontada e tratada
- [ ] check de docs verde

## Orçamento de contexto (~600 linhas, ponto de partida)

Os três `SKILL.md` e as referências de encerramento e migração; `docs/roadmap/`,
`docs/state/CURRENT.md`, `docs/README.md`, `AGENTS.md`.

## Arquivos prováveis

`docs/`, `AGENTS.md`, `~/Apps/Codes/agent-skills/`.

## Riscos

A cópia instalada das skills pode diferir da fonte em `agent-skills`; comparar
antes de concluir qualquer coisa.

## Próximo depois desta

O próximo item de **Do ciclo, em ordem** (`docs/roadmap/main.md`).

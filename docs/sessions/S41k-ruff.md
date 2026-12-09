# S41k — Ruff

> **Ciclo 0012:** fragmento 4 da antiga S41g (T3 de
> `docs/reference/code-review-s41.md`). Antes dela: S41j (camadas). Depois: S42.
> **Porte:** P (a confirmar pelo `planejador` ao abrir)

## Objetivo

Ligar `RUF100` (26 `noqa` sem uso) e `ARG` no ruff e deixar o lint verde, sem
mudar o comportamento visível.

## Fora de escopo

- `C901`/`PLR` (ver T3 do relatório); mudar contrato de plugins ou o visual.

## Tarefas

1. Ligar `RUF100` e `ARG` em `[tool.ruff.lint]` e listar as violações.
2. Remover os `noqa` sem uso; nos `ARG`, renomear com `_` o argumento imposto
   por interface ou remover o que sobra, sem mudar asserções.
3. Atualizar docs afetados (`check_docs`).

## Aceite

- [ ] `uv run ruff check src tests` verde com as regras ligadas.
- [ ] Pyright, testes e docs verdes; testes sem mudar asserções.

## Orçamento de contexto (~150 linhas)

Seção T3 do relatório; saída do ruff com as regras ligadas.

## Arquivos prováveis

`pyproject.toml`, arquivos apontados pelo ruff em `src/` e `tests/`.

## Riscos

- `ARG` em callbacks do Flet e em fakes de teste: argumento exigido pela
  assinatura vira `_nome`, não some.

## Próximo depois desta

S42 — conferir `docs/roadmap/main.md`.

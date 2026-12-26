# S67 — Publicar a v0.7.0

**Porte:** M

**Design:** sem interface

## Objetivo

A `v0.7.0` pronta para o dono publicar: versão, changelog e pacotes conferidos
(item 21 do ciclo 0014).

## Fora de escopo

Funcionalidade nova. Push e tag são do dono.

## Tarefas

A detalhar pelo `planejador` na abertura.

## Aceite

- [ ] Versão 0.7.0 nos quatro lugares (`CURRENT.md`, “Arquivos-chave”) e `CHANGELOG.md` com a seção dela
- [ ] AppImage gerado e validado pelo guia; Windows conferido pelo CI
- [ ] lint, tipos, testes e docs verdes
- [ ] O que o dono precisa fazer para publicar está listado

## Orçamento de contexto (~300 linhas, ponto de partida)

`docs/guide/release-linux.md`, `docs/guide/release-windows.md`,
`.github/workflows/release.yml`, `CHANGELOG.md` (“Não lançado”).

## Arquivos prováveis

`pyproject.toml`, `src/xl_utils/__init__.py`, `installer/xl_utils.iss`, `uv.lock`,
`CHANGELOG.md`.

## Riscos

Sem ambiente Windows: o que é de lá só se confere no CI, depois do push do dono.
A 0.6.1 não teve release: o changelog cobre desde a 0.6.0.

## Próximo depois desta

Fecha o ciclo 0014: escolher o objetivo do próximo.

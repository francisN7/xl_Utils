# S49 — Lançamento de nova versão

**Porte:** M (a confirmar na abertura)

**Design:** sem interface

## Objetivo

A versão com o que o ciclo 0013 entregou está publicada como Latest, com o
instalador do Windows e o AppImage.

## Fora de escopo

Funcionalidade nova; tela de cópias salvas; itens do ciclo 0014.

## Tarefas

1. Escolher o número da versão e atualizar as fontes de versão.
2. Fechar o `CHANGELOG.md` e escrever as notas da versão.
3. Gerar os dois builds pelo CI e conferir os artefatos.
4. Publicar (tag e push são do dono) e fechar o ciclo 0013.

## Aceite

- [ ] CI de release verde, com os dois artefatos
- [ ] release publicada como Latest, com notas
- [ ] ciclo 0013 fechado em `docs/roadmap/`

## Orçamento de contexto (~600 linhas, ponto de partida)

`docs/guide/release-windows.md`, `docs/guide/release-linux.md`,
`.github/workflows/release.yml`, seção “Não lançado” do `CHANGELOG.md`.

## Arquivos prováveis

`pyproject.toml`, `src/xl_utils/__init__.py`, `installer/xl_utils.iss`, `CHANGELOG.md`.

## Riscos

Não há Windows local: o instalador só é conferido pelo CI. O push é do dono.

## Próximo depois desta

Ciclo 0014 — o dono escolhe os itens (`docs/roadmap/main.md`).

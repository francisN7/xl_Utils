# S43 — Lançamento da 0.5.0

**Design:** sem interface · **Porte:** M

## Objetivo

Release `v0.5.0` no GitHub com o instalador do Windows, o AppImage e o `SHA256SUMS.txt`,
como a S23c fez com a 0.4.0.

## Decisão antes de começar (do dono)

O dono não tem mais Windows: a 0.5.0 sai com o instalador **sem teste manual** (só CI), ou
sai só o AppImage?

## Fora de escopo

Correção de código e itens de backlog; falha achada no build vira correção só se pequena.

## Tarefas

O `planejador` detalha na abertura. Pontos conhecidos:

- Versão em `pyproject.toml`, `src/xl_utils/__init__.py` e `installer/xl_utils.iss`; `uv lock`.
- Seção 0.5.0 no `CHANGELOG.md` a partir do “Não lançado”.
- Release no CI (disparo manual, Environment `release`) verde, com smoke test.
- Notas com requisitos, SHA-256 e SmartScreen.
- Com o dono: páginas no Pages e conferência da S30 no desktop.
- Fechar o ciclo 0012 (roadmap numerado).

Push, disparo do workflow e publicação da release são do dono ou pedem OK explícito.

## Aceite

- [ ] Release `v0.5.0` publicada com os artefatos decididos e o `SHA256SUMS.txt`.
- [ ] Lint, tipos, testes e docs verdes; ciclo 0012 fechado.

## Orçamento de contexto (~250 linhas, ponto de partida)

`docs/guide/release-windows.md`, `docs/guide/release-linux.md`, item 12 do backlog em
`docs/roadmap/main.md`, `.github/workflows/release.yml`, `CHANGELOG.md` (“Não lançado”).

## Riscos

- O instalador do Windows nunca rodou com o OCR numa máquina real (ADR 0041).
- O AppImage validado na S42f é anterior à correção da coluna sem borda e às 3 colunas do
  Início: usar o artefato novo.

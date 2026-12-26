# 0015 — Avisos de segurança e PRs automáticos: o que foi entregue (S68)

Ciclo fechado em 2026-12-26. Anterior: [`0014-erros-de-tela-e-acabamento.md`](0014-erros-de-tela-e-acabamento.md) · seguinte: [`main.md`](main.md).
As specs saíram do working tree a cada encerramento; o Git as guarda (`git log -- docs/sessions`).

**Resultado do ciclo:** 7 alertas de code scanning, todos em testes e sem risco: 2 a 7 dispensados; o nº 1 fecha quando o CodeQL rodar após o push. Dependabot, secret scanning, PRs e issues sem nada aberto. O hotfix `v0.7.1` foi cancelado pelo dono: o app sairia igual à 0.7.0.

**Decisões:** nenhum ADR novo.

**Validação de fechamento:** `ruff check`, `pyright`, `pytest`, `check_docs.py` → verde (1319 passaram, 3 pulados).

## Sessões

Estado: `[ ]` pendente · `[~]` em andamento · `[x]` concluída. Ao concluir,
a linha recebe entrega e aceite e a spec sai de `docs/sessions/`.

| Sessão | Entrega | Aceite | Estado |
|---|---|---|---|
| S68 | Alertas, PRs e issues de robô resolvidos: 6 alertas dispensados como *used in tests* e assert exato para o nº 1 | `gh`: só o nº 1 aberto (fecha na análise após o push); lint, tipos, 1319 testes e docs verdes | [x] |

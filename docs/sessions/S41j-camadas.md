# S41j — Camadas

> **Ciclo 0012:** fragmento 3 da antiga S41g (T2 de
> `docs/reference/code-review-s41.md`). Antes dela: S41i (pyright a zero). Depois: S41k (ruff).

## Objetivo

Camadas verificadas por teste: `core` sem `shared`/`controllers`/`ui`;
`controllers` e `shared` sem `ui` e sem Flet; sem ciclos. Sem mudar o
comportamento visível.

## Fora de escopo

- `RUF100`/`ARG` (S41k); mudar contrato de plugins ou o visual.

## Tarefas

1. E2-8: mover a regra de I/O do Drive de `ui/drive.py` para `shared/`
   (a UI fica com a sessão fina); agrupar as 11 dependências do `__init__`.
2. B22: `plugin_cli.py` sem importar Flet (ícone só dentro do `check` ou
   resolução fora da UI).
3. Contrato: teste com `ast` (ou `import-linter`) que falha se uma camada
   importar a de cima; um caso de teste que falha de propósito prova o contrato.
4. Atualizar `architecture.md` e o code tour (`check_docs` exige cada módulo citado).

## Aceite

- [ ] Contrato falhando de propósito num caso de teste, e verde no código real.
- [ ] Pyright, lint, testes e docs verdes; testes sem mudar asserções (só o acesso).

## Orçamento de contexto (~250 linhas)

Seções E2-8 e B22 do relatório; `ui/drive.py` por trechos; `plugin_cli.py:30`.

## Arquivos prováveis

`ui/drive.py`, `shared/`, `plugin_cli.py`, `tests/`, `docs/architecture.md`.

## Riscos

- Testes que fazem `monkeypatch` em `ui.drive`: mudar só o alvo, não a asserção.

## Próximo depois desta

S41k — Ruff (T3).

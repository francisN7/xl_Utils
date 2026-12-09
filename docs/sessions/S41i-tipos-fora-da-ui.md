# S41i — Tipos fora da UI e pyright no CI

> **Ciclo 0012:** fragmento 2 da antiga S41g (T1 de
> `docs/reference/code-review-s41.md`). Depois dela: S41j (camadas) e S41k (ruff).

## Objetivo

Pyright básico a zero em `src/` (hoje 72 erros, nenhum de tema), ligado ao
`verificador` e ao CI, sem mudar o comportamento visível.

## Fora de escopo

- Paleta (feita na S41g), camadas (S41j) e `RUF100`/`ARG` (S41k).
- Mudar contrato de plugins ou comportamento visível.

## Tarefas

1. Medir: `uvx pyright --pythonpath .venv/bin/python src` (só pelo `verificador`).
2. Corrigir os erros reais primeiro: `controllers/cut.py:118` (`int | None`),
   `controllers/plugins.py:88` (`NullReporter`), `core/io.py` (`dtype`,
   `engine`, `flavor`), `core/mime.py:133`, `shared/log.py:207-208`,
   `core/plugins/api_version.py:63`, `drive_auth.py`, `drive_web_pick.py:327`.
3. Erros de biblioteca/Flet (`result_panel` `IconData`, `Icon.name`,
   `sidebar` alignment, `log_message`): tipar certo ou `# pyright: ignore[regra]` com motivo.
4. Ligar o pyright no `verificador` (`.claude/agents/verificador.md`) e no CI
   (`.github/workflows/`), e citar em `AGENTS.md`/`CURRENT.md` os comandos.

## Aceite

- [ ] Pyright a zero, rodando no `verificador`.
- [ ] Lint, testes e docs verdes; testes sem mudar asserções.
- [ ] Nenhum `ignore` sem regra e motivo.

## Orçamento de contexto (~250 linhas)

Seção “Tipos e camadas no CI” do relatório e a saída do pyright por arquivo.

## Arquivos prováveis

`core/io.py`, `controllers/{cut,plugins}.py`, `shared/{log,drive_auth,drive_web_pick}.py`,
`ui/components/{result_panel,sidebar,result_status}.py`, `pyproject.toml`,
`.github/workflows/`, `.claude/agents/verificador.md`.

## Riscos

- `core/io.py` é o caminho de leitura de tudo: rodar o pytest inteiro a cada lote.

## Próximo depois desta

S41j — Camadas (E2-8, B22, contrato).

# S41g — Tipos e camadas no CI

> **Ciclo 0012:** item 11 de **Do ciclo, em ordem** (`docs/roadmap/main.md`),
> última das sessões de correção da S41 (custo G: **dividir antes de
> começar**; execute só o primeiro fragmento e abra os demais com letra).

## Objetivo

T1–T3 de `docs/reference/code-review-s41.md` (seção “Tipos e camadas no CI”):
pyright a zero, contratos de camada e `RUF100`, mais E2-8 e B22, ligados ao
CI e ao `verificador`, sem mudar o comportamento visível.

## Divisão proposta (confirme com o dono antes)

1. **Fragmento 1 — paleta tipada (T1):** objeto com um campo por token no
   lugar de `globals().update` em `ui/theme.py`; tira os 173 erros de tema e a
   restauração manual da paleta nos testes.
2. **Fragmento 2 — tipos fora da UI (T1):** os 29 erros restantes
   (`controllers/cut.py:79`, `controllers/plugins.py:58`, `shared/plugins/api.py:31`,
   `core/io.py:37`, `core/mime.py:119`, `shared/log.py:207-208`) e o pyright
   básico no CI e no `verificador`.
3. **Fragmento 3 — camadas (T2):** E2-8 (`ui/drive.py` → `shared/`), B22
   (`plugin_cli.py` sem Flet) e o contrato de camadas (`import-linter` ou teste
   com `ast`).
4. **Fragmento 4 — ruff (T3):** `RUF100` (26 `noqa` sem uso) e `ARG`.

## Fora de escopo

- Mudar contrato de plugins ou comportamento visível.
- Os baixos do relatório fora dos arquivos tocados; os itens do backlog
  vistos na S41f/S41h (ícone do status, tema misturado, texto de Plugins).

## Aceite

- [ ] Fragmentos acordados e escritos aqui antes do primeiro commit.
- [ ] Por fragmento: lint, testes e docs verdes; testes sem mudar asserções.
- [ ] Pyright a zero no fim do último fragmento, rodando no `verificador`.
- [ ] Contrato de camadas falhando de propósito num caso de teste.

## Orçamento de contexto (~300 linhas, ponto de partida)

- Seção “Tipos e camadas no CI” e as linhas E2-8/B22 do relatório; `CURRENT.md`
  (Armadilhas: pyright com `--pythonpath .venv/bin/python`).
- `ui/theme.py` por blocos; `uvx pyright --pythonpath .venv/bin/python src`
  para medir antes e depois.

## Arquivos prováveis

`ui/theme.py`, `tests/test_theme.py`, `tests/test_about.py`,
`tests/test_merge_page.py`, `tests/test_top_menu.py`, `ui/drive.py`,
`plugin_cli.py`, `pyproject.toml`, `.github/workflows/`, `.claude/agents/verificador.md`.

## Riscos

- Paleta tipada toca quase toda a UI: um fragmento só para ela, com
  `verificador-visual` nos dois temas.
- Mover `ui/drive.py` para `shared/` muda imports de muitos arquivos e testes.

## Próximo depois desta

S42 — OCR de PDF escaneado ou imagem para planilha (conferir `docs/roadmap/main.md`).

# S40 — Extrator de CNJ aceita PDF

> **Ciclo 0012:** item 9 de **Do ciclo, em ordem** (`docs/roadmap/main.md`).

## Objetivo

O Extrair CNJs aceita PDF com texto selecionável (sem OCR), acha CNJ mesmo
quebrado entre linhas e avisa quando o PDF ou páginas dele não têm texto.

## Contexto

- `core/tools/cnj.py` (100 l.): regex sobre a célula; `controllers/cnj.py`
  (80 l.) lê pelo `prepare_workbook`; `ui/pages/cnj.py` (76 l.).
- `core/mime.py` (113 l.) detecta o tipo real; `core/io.py` (375 l.) lê
  planilhas. Hoje nada lê PDF (`shared/drive.py` já mapeia `PDF_MIME`).
- Caso real (fora do Git): 1852 páginas, 107 MB, ~185 mil linhas de texto;
  CNJ com dígito faltando na origem é ignorado sem aviso.
- Drive: a ferramenta passa `(*SPREADSHEET_MIMES, PDF_MIME)` em `mimetypes` até
  `DriveSession.open_from_drive`; Picker e recusa antes de baixar já respeitam.

## Decisão a tomar no início (questionário ao dono)

- Biblioteca: `pypdf` (Python puro) × `pdfplumber`/`pypdfium2` (mais rápido,
  binário no build Windows/AppImage).
- Saída: uma linha por CNJ com página de origem? Colunas iguais às da planilha?
- CNJ “quase” válido (dígito faltando): ignorar, listar à parte ou avisar contagem.
- Limite/estratégia para PDF grande (página a página, progresso por página).

## Fora de escopo

- OCR (S42); outras ferramentas lerem PDF.

## Tarefas

1. Leitura pura de texto de PDF página a página em `core/` (sem Flet), com
   páginas sem texto contadas.
2. Junção de CNJ quebrado entre linhas na regra do `cnj.py`; testes.
3. Controller e página aceitam `.pdf` (detecção pelo `mime.py`); progresso por
   página; aviso de PDF/página sem texto no painel.
4. Drive com `PDF_MIME` só nesta ferramenta.
5. Testes com PDF fictício gerado no teste; `verificador-visual` no `--web`.
6. `architecture.md`, `ui.md`, `docs/ajuda.html`, `CHANGELOG.md` (Added), ADR.

## Aceite

- [ ] PDF com texto gera a lista de CNJ, inclusive o quebrado entre linhas.
- [ ] PDF sem texto (ou páginas sem texto) avisa em vez de dizer “nenhum CNJ”.
- [ ] Testes novos; `ruff`/`pytest`/`check_docs` verdes; build não quebra.

## Orçamento de contexto (~450 linhas, ponto de partida)

`core/tools/cnj.py`, `controllers/cnj.py`, `ui/pages/cnj.py` inteiros;
`core/mime.py`; em `core/io.py` só o ponto de entrada da leitura; seção do CNJ
em `architecture.md` e `docs/ajuda.html#cnj`.

## Arquivos prováveis

`src/xl_utils/core/{io,mime}.py`, `src/xl_utils/core/tools/cnj.py`,
`src/xl_utils/controllers/cnj.py`, `src/xl_utils/ui/pages/cnj.py`,
`tests/test_cnj.py`, `pyproject.toml`/`uv.lock` (via `uv add`).

## Riscos

- Dependência nova com binário: conferir `flet pack` (Windows) e AppImage.
- PDF grande na UI thread: leitura fora dela, com progresso e cancelamento.
- Módulo novo em `src/` sem menção no mapa reprova o `check_docs`.

## Próximo depois desta

S41 — Revisão completa do código (conferir `docs/roadmap/main.md`).

# S42b — OCR: ferramenta na UI

> **Ciclo 0012:** item 11 do roadmap. Antes: S42a (`core/ocr.py`). Depois: S42c.
> **Porte:** M (a confirmar pelo `planejador` ao abrir).

## Objetivo

Ferramenta nova na UI: PDF escaneado ou imagem → `iter_ocr_pages` → planilha
pelo pipeline do `all_str`, fora da UI thread, cancelável e com progresso.

## Fora de escopo

Build, instalador e AppImage (S42c); reescrever outras ferramentas; manuscrito;
contrato de plugins.

## Tarefas

O `planejador` detalha na abertura. Decisão do dono (questionário): **D3**
formato das linhas (uma linha de texto por linha da planilha com Arquivo,
Página e Texto, ou tentar montar tabela pela posição das palavras) e se há
`.csv` além do `.xlsx` (hoje só `.xlsx`, `core/save.py:154`).

## Aceite

- [ ] `ESCANEADO.pdf` (spike S28) e uma imagem viram planilha pelo `all_str`.
- [ ] Imagem aceita no seletor e no Drive; lint, formato, pyright, testes e
  docs verdes, com dados fictícios.

## Orçamento de contexto (~200 linhas)

`core/ocr.py`, `controllers/cnj.py` (progresso, cancelar), `ui/pages/{cnj,registry}.py`,
`ui/components/{file_input,tool_inputs}.py` (`accepts_pdf` vira conjunto aceito),
`shared/drive.py:47-64`.

## Arquivos prováveis

`controllers/ocr.py`, `ui/pages/{ocr,registry,home}.py`, `shared/drive.py`
(MIME de imagem), `core/save.py` se houver CSV, `docs/reference/architecture.md`.

## Riscos

- OCR leva segundos por página: nada na UI thread (Flet não é thread-safe).
- `accepts_pdf: bool` vira conjunto: tocar as ferramentas existentes sem mudar o
  comportamento. `core/` sem Flet (`tests/test_layers.py`).

## Próximo depois desta

S42c — build, instalador, AppImage, ADR do motor e `ajuda.html`. Atenção: o `flet pack` pode não coletar as DLLs do `tesserocr` (testar o executável).

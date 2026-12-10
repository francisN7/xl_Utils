# S42d — Converter PDF para XLSX: ferramenta na UI (rascunho)

> Depende da S42c2 (documento) e do lote 1 da S42b (entrada de imagem). Plano na abertura
> (`planejador`). Porte: M.

## Objetivo

Ferramenta “Converter PDF para XLSX” (id `pdf_xlsx`): controller com progresso por página e
cancelar, página, registro no Início, aviso do CNJ apontando para ela, docs e `CHANGELOG.md`.

## Ponto de partida

`core/tools/pdf_xlsx.py`: `iter_page_tables(path)` (uma `PageResult` por vez; fechar o gerador
fecha o motor de OCR) e `PdfTableCollector` (`add`, `table_frame`, `text_frame`, `total_pages`,
`ocr_pages`, `empty_pages`). Documento sem tabela dá `table_frame()` vazio. Erro de arquivo:
`OcrError`.

## Orçamento de contexto

`core/tools/pdf_xlsx.py`; o controller e a página do CNJ (molde do PDF com progresso);
`core/pdf.pdf_page_count` para o total do progresso (imagem multipágina não tem contagem pronta).

## Fora de escopo

Build, instalador e AppImage (S42e).

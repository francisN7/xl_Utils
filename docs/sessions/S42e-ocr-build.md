# S42e — Converter PDF para XLSX: build e instalador (rascunho)

> Era a S42c. Depende da S42d. Plano na abertura (`planejador`).

**Porte:** M

**Design:** aplica o aprovado (só o texto de ajuda em `ajuda.html`, no padrão atual da página; se
surgir seção com visual novo, vira `precisa de galeria`)

## Objetivo

`flet pack`, instalador e AppImage com `tesserocr` e `ocr_data/` (conferir as DLLs no executável),
ADR do motor e `ajuda.html`.

## Fora de escopo

Mudança de comportamento da ferramenta.

## Orçamento de contexto

`scripts/build_{windows.ps1,linux.sh}`, `packaging/linux/`, `installer/xl_utils.iss`,
`core/ocr.py` (onde procura o `ocr_data`), `docs/guide/release-{windows,linux}.md`.

## Riscos

Binários do `tesserocr` fora do pacote só aparecem ao rodar o executável. Motor de OCR que
falha no meio de uma página (`RuntimeError`) não é traduzido para erro de entrada (visto na S42d).

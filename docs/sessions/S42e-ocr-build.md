# S42e — Converter PDF para XLSX: build e instalador

> Era a S42c. Depende da S42d. Plano na abertura (`planejador`). Máquina Linux: o build do Windows
> roda só no CI. Aprovado pelo dono, com a ajuda em ordem alfabética (tarefa 8).

**Porte:** M

**Design:** aplica o aprovado (só a seção nova em `ajuda.html`, no padrão `section.card` + chip
das outras ferramentas; se surgir visual novo, vira `precisa de galeria`)

## Objetivo

`flet pack`, instalador e AppImage com `tesserocr` e `ocr_data/` (conferir as DLLs no executável),
ADR do motor e `ajuda.html`.

## Fora de escopo

Mudança de comportamento da ferramenta. O `RuntimeError` do OCR no meio da página (cai em “Falha
inesperada”) fica para a S42f.

## Orçamento de contexto

`scripts/build_{windows.ps1,linux.sh}`, `packaging/linux/`, `installer/xl_utils.iss`,
`core/ocr.py` (onde procura o `ocr_data`), `docs/guide/release-{windows,linux}.md`. Arquivos
prováveis: os dois scripts, `docs/adr/0041-*.md` e `README.md`, os guias e `docs/ajuda.html`.

## Fatos conferidos na abertura

- `tessdata_dir()` = `Path(__file__).parent.parent / "ocr_data"` (`core/ocr.py:42`): no bundle,
  `_MEIPASS/xl_utils/ocr_data`. O PyInstaller não leva dado de pacote sozinho (como `configs/`).
- Wheels `tesserocr` 2.13 `cp315`: Linux (auditwheel) põe as `.so` em `tesserocr.libs/` com
  `RPATH $ORIGIN/../tesserocr.libs`; Windows (delvewheel) põe 28 DLLs em `tesserocr.libs/`
  (`tesseract55-*.dll`, `leptonica-*.dll`, ICU…) e o `__init__` faz `add_dll_directory` dela.
  Sem hook do `tesserocr` no `pyinstaller-hooks-contrib` (o `pypdfium2` tem).
- Este Linux tem `libtesseract.so.5` em `/usr/lib`: rodar o bundle aqui não prova nada; a prova
  é o Podman limpo (`release-linux.md`, Validação 4).
- `installer/xl_utils.iss:56` já copia `{#SourceDir}\*` com `recursesubdirs`: não muda.

## Tarefas

Lote 1 — Linux (1 → 2 → 3):
1. [x] Conferir que o wheel leva `xl_utils/ocr_data/por.traineddata` — `uv build --wheel` em pasta
   do scratchpad · verificar: `unzip -l` no `.whl` · direto
2. [x] `build_linux.sh`: `ocr_data` pelo mesmo padrão do `configs` (`:71`) e
   `--add-data "$ocr_data:xl_utils/ocr_data"` (`:89`); depois de `:125`, conferir no bundle
   `xl_utils/ocr_data/por.traineddata`, `tesserocr*.so`, `libtesseract*` e o `libpdfium`, e
   `ldd` do `tesserocr*.so` sem `not found` e com `libtesseract` resolvida **dentro** do bundle
   (falha com `die`) · verificar: `bash scripts/build_linux.sh` · direto
3. [x] Rodar o AppImage no Podman limpo (Ubuntu 24.04, roteiro de `release-linux.md:84`) e
   converter `artifacts/spike_s28/ficticias/ESCANEADO.pdf` (escaneado) e uma imagem; anotar o
   tamanho do AppImage antes/depois (git stash do lote ou o da 0.4.0) · verificar: `.xlsx` com a
   tabela, print só da janela · direto (credenciais do Google no ambiente, senão o build para)

Lote 2 — Windows (independente do lote 1, exceto o padrão das checagens):
4. [x] `build_windows.ps1`: `$ocrData` ao lado de `$configs` (`:80`), `--add-data
   "$ocrData;xl_utils/ocr_data"` (`:108`); depois de `:148`, `throw` se faltar
   `xl_utils/ocr_data/por.traineddata`, `tesserocr*.pyd`, `tesserocr.libs/tesseract55*.dll` ou o
   `pdfium.dll` (fecha a pendência da ADR 0039). Manter UTF-8 **com BOM** · verificar: leitura
   (sem Windows aqui) · direto
5. [ ] Windows sem teste manual (o dono não tem mais ambiente Windows, 2026-12-10): a conferência
   é o workflow Release no CI (build com as checagens da 4, instalação e smoke test), disparado
   pelo dono após o push. A conversão por OCR no Windows fica **não testada**; registrar na ADR.
   Se o CI acusar falta do `tesserocr.libs`, `--collect-binaries tesserocr`

Lote 3 — docs (6–8 independentes entre si):
6. [ ] ADR 0041 “Motor de OCR: tesserocr e tessdata_best no pacote” (D1/D2 da S42a, descartados,
   `ocr_data` via `--add-data`, `tesserocr.libs`, tamanho medido na 3) + linha em
   `docs/adr/README.md:47` · direto
7. [ ] `release-linux.md` (lista de checagens `:28`, Validação `:84`) e `release-windows.md`
   (Validação `:60`): checagens novas e passo “converter um PDF escaneado” · direto
8. [ ] ⚠ dono: seção `#pdf-xlsx` em `docs/ajuda.html` (card como o `#mesclar`, `:299`; chip em
   `:184`) com Entrada (PDF texto/escaneado/misto, PNG/JPEG/TIFF), O que faz, Saída (aba da
   tabela + `TEXTO` com `PÁGINA` e `TIPO PRESUMIDO`), limites, “desde a versão 0.5”. Executor
   redige; texto e posição esperam o dono · verificar: abrir no navegador · direto
9. [ ] `uv run python scripts/check_docs.py` no fim do lote · direto

## Riscos

- Binários do `tesserocr` fora do pacote só aparecem ao rodar o executável: por isso o `ldd` no
  build e o Podman limpo; no Windows, só a checagem de arquivos no CI (tarefa 5).
- ICU e as 28 DLLs aumentam o instalador; registrar o tamanho na ADR.
- `.ps1` sem BOM quebra no PowerShell 5.1; `flet pack` apaga `build/`.

## Aceite

- [x] `build_linux.sh` falha se faltar `ocr_data`, `tesserocr` ou `libtesseract` no bundle.
- [x] AppImage no Ubuntu 24.04 limpo converte PDF escaneado e imagem (85,7 → 97,6 MiB).
- [ ] `build_windows.ps1` com as mesmas checagens; OCR no Windows registrado como não testado.
- [ ] ADR 0041, guias de release e `ajuda.html` (texto aprovado) atualizados; docs verdes.

# S42d — Converter PDF para XLSX: ferramenta na UI

> Depende da S42c2 e do lote 1 da S42b. Porte: M. Plano: `planejador`.

**Design:** precisa de galeria (ferramenta nova). As tarefas 3–6 esperam o dono aprovar: ícone,
nome, descrição, nota, posição, resultado, “nada encontrado” e o aviso do CNJ (os valores abaixo são propostas).

## Objetivo

Ferramenta “Converter PDF para XLSX” (id `pdf_xlsx`): controller com progresso por página e
cancelar, página, registro no Início, aviso do CNJ apontando para ela, docs e `CHANGELOG.md`.

## Ponto de partida

`core/tools/pdf_xlsx.py`: `iter_page_tables` (fechar o gerador fecha o OCR) e `PdfTableCollector`.

## Fora de escopo

Build, instalador, AppImage, ADR do motor e `ajuda.html` (S42e). Prints do site (`docs/index.html`).

## Tarefas

Lote 1 (core + controller): 1–2 · Galeria `⚠ dono` · Lote 2 (UI): 3–6 · Lote 3 (docs): 7–8. Lote 3 independe do 2.

1. [ ] `iter_page_tables(path, suffix: str | None = None)` decide PDF × imagem por `suffix or path.suffix`
   (PDF renomeado `.png` hoje cai no PIL e dá `OcrError`); `page_count(path, suffix) -> int`: PDF por
   `core.pdf.pdf_page_count`, imagem por `Image.open(...).n_frames` (padrão 1; erro → `OcrError`) —
   `core/tools/pdf_xlsx.py:81` · verificar: testes novos em `tests/test_pdf_xlsx.py` (PDF com nome
   `.png` + `suffix=".pdf"`; TIFF de 2 quadros conta 2) · direto
2. [ ] `controllers/pdf_xlsx.py` (molde `_run_pdf`, `controllers/cnj.py:98`): `run_pdf_xlsx(source,
   selected=None, progress=None, token=None) -> PdfXlsxOutcome` (`source`, `item`, `log`, páginas
   total/lidas/OCR/vazias, `table_rows`, `text_rows`, `cancelled`; `sheets`/`suggested_name` como no
   `CnjOutcome`). `suffix = resolve_suffix(source, OCR_ACCEPTED)`; gerador sob `contextlib.closing`
   (o `break` do cancelar fecha o motor); `reporter.stage` **a cada página** (não o passo 25 do CNJ).
   `OcrError`/`PdfReadError` → `InputError`, mesma mensagem. Abas `TABELA` e `TEXTO` só se não
   vazias; nome `"{stem} tabela.xlsx"`; `_pages_text` importado do CNJ. Cancelado: aviso, nada salvo
   · verificar: `tests/test_pdf_xlsx_controller.py` com PDF textual (`write_pdf_raw`+`table_stream`):
   abas, nome, progresso, cancelar, PDF corrompido → `InputError` · direto
3. [ ] `ui/pages/pdf_xlsx.py` `run(state, result, progress, token)` (molde `ui/pages/cnj.py:16`). Sem
   arquivo: `set_info("Selecione um arquivo", "Escolha um PDF ou uma imagem…")`. Nenhuma aba em
   nenhum arquivo: `set_info("Nenhuma tabela nem texto encontrado", …)` e `save_items` vazio.
   Senão `set_ready` com “N arquivo(s), L linha(s)” · “P página(s), O por OCR” · “E sem conteúdo”
   (só se > 0) · direto
4. [ ] Registrar em `TOOLS`, **por último** (depois de `merge`) — `ui/pages/registry.py:113`:
   `_tool("pdf_xlsx", "Converter PDF para XLSX", ft.Icons.TABLE_VIEW, "Reconstrói em planilha a
   tabela de um PDF ou de uma imagem, com OCR quando precisa.", note=…, multiple_files=True,
   default_all_sheets=True, run_handler=…, accepted=OCR_ACCEPTED)`. Nota: PDF com texto, escaneado ou
   misto e imagens; páginas emendadas sem repetir o cabeçalho; o resto vai para a aba TEXTO · direto
5. [ ] Aviso do CNJ: `ui/pages/cnj.py:63` troca “A leitura por OCR ainda não existe.” por “Use
   **Converter PDF para XLSX** para ler por OCR.”; nota em `registry.py:88` idem (“sem OCR; para
   escaneado, Converter PDF para XLSX”) · direto
6. [ ] Testes: `tests/test_home.py:46` (5 nativas, `len == 5`), `tests/test_cnj_pdf.py:117` (filtro por
   “PDF” na descrição passa a achar `pdf_xlsx`: filtrar por `PDF_ACCEPTED`/`accepted` ou esperar
   `["cnj", "pdf_xlsx"]`), `test_cnj_page_warns_when_pdf_has_no_text` confere o novo texto; novo
   `tests/test_pdf_xlsx_page.py` (molde `_cnj_layout` em `test_cnj_pdf.py:33`): pseudo-aba `PDF` e
   `IMAGEM`, `ready` com `TABELA`/`TEXTO`, vazio vira `info`, planilha `.xlsx` recusada · verificar
   no fim do lote: `--web`, cartão no Início (título em 200 px, sem `…`), trilho < 900 px, execução
   com PDF de `artifacts/spike_s28` (`PROCESSOS.pdf`, `ESCANEADO.pdf`) · `verificador-visual`
7. [ ] Docs: `docs/reference/architecture.md` (Camadas `:27`; Mapa dos módulos `:104`/`:136` com os
   2 módulos novos, que o `check_docs` exige; Ferramentas `:372`; seção curta após CNJ `:381`; frase
   “Só o Extrair CNJs aceita `.pdf`” `:392`); `README.md:52`; “quatro” → “cinco” em `AGENTS.md:3`,
   `docs/reference/ui.md:23,110`, `docs/guide/onboarding.md:12`; `docs/plugins/api.md:40,83` e
   `ui-e-opcoes.md:5` → “ferramentas de planilha” (a nova não usa o pipeline) · direto
8. [ ] `CHANGELOG.md` “Não lançado” → `### Added`: a ferramenta (entrada, abas `TABELA`/`TEXTO`,
   progresso e cancelar); `### Changed`: aviso do CNJ · verificar no fim do lote: `check_docs.py` ·
   direto

## Aceite

- [ ] PDF textual, escaneado e PNG/TIFF viram `.xlsx` com `TABELA` (e `TEXTO` quando há) pela UI
- [ ] Progresso “página i de N” a cada página; Cancelar para entre páginas, fecha o motor, nada salvo
- [ ] Cartão no Início e item na sidebar; CNJ com PDF escaneado aponta para a ferramenta
- [ ] ruff, pyright, pytest e docs verdes

## Orçamento de contexto (~600 linhas)

`core/tools/pdf_xlsx.py`; `controllers/cnj.py`, `ui/pages/{cnj,registry,batch}.py`; `tests/test_cnj_pdf.py`.

## Arquivos prováveis

Os citados nas tarefas; novos: `controllers/pdf_xlsx.py`, `ui/pages/pdf_xlsx.py` e dois testes.

## Riscos

- OCR real é lento: testes com PDF textual; OCR só no `verificador-visual`.
- `OcrError`/`PdfReadError` sem tradução caem em “Falha inesperada” (`tool_run.py:183`).
- Título de 23 caracteres no cartão de 200 px (`TITLE_MAX_LINES`): conferir na tela.

## Próximo depois desta
S42e — build, instalador, AppImage, ADR do motor e `ajuda.html`.

# ADR 0039 — Extrair CNJs aceita PDF: pypdfium2, páginas e REVISAR

- **Status:** aceita
- **Data:** 2026-12-07
- **Sessão:** S40

## Contexto

O caso real do dono é um PDF de 1852 páginas (107 MB, ~185 mil linhas) com
CNJs. Nada no app lia PDF. No texto extraído, um bloco do CNJ às vezes quebra
entre linhas, e alguns números chegam com um dígito faltando na origem; esses
sumiam sem aviso. Um PDF escaneado daria “nenhum CNJ”, o que engana.

## Decisão

1. **pypdfium2** (PDFium) lê o texto, uma página por vez (`core/pdf.py`). É
   rápido e o wheel traz o binário (`py3-none-<plataforma>`), sem depender da
   versão do Python; o `pyinstaller-hooks-contrib` já coleta o
   `libpdfium`. `pypdf` (puro, lento) e `pdfplumber` (pdfminer + pdfium)
   foram descartados pelo dono.
2. **Só o Extrair CNJs aceita PDF.** `accepts_pdf=True` no registro leva
   `PDF_ACCEPTED` ao `check_format`/`resolve_suffix`, `.pdf` ao seletor nativo
   e `PDF_MIME` ao Drive; nas outras ferramentas o PDF segue “não
   identificado”. PDF não tem abas: o seletor mostra a pseudo-aba `PDF`.
3. **Saída:** aba `PROCESSOS` com os únicos ordenados e a coluna `PÁGINAS`
   (`"3, 17"`); sem linha por ocorrência.
4. **Quebra entre linhas:** além dos matches normais, as quebras entre
   caracteres de CNJ são removidas numa cópia do texto, e vale o que atravessa
   uma quebra **só no formato pontuado**; duas linhas de números nunca viram um
   CNJ de 20 dígitos. Junção dentro da página.
5. **Quase CNJ** (pontuado, um bloco com um dígito a menos, 19 dígitos) vai
   para a aba `REVISAR` (`VALOR`, `PÁGINA`) e para a contagem do resumo,
   **só no PDF**; a planilha segue como antes.
6. **PDF grande:** sem limite de tamanho; leitura fora da UI thread, “página i
   de N” a cada 25 páginas e cancelamento entre páginas. PDF cancelado no meio
   não entra no resultado. Nenhuma página com texto vira aviso de “PDF sem
   texto selecionável”; páginas sem texto entram no resumo e no log.

## Consequências

- Dependência binária nova: o build Linux (AppImage) já leva o `libpdfium.so`;
  o Windows (`flet pack`) precisa ser conferido pelo dono.
- OCR fica para a S42; outras ferramentas lerem PDF ficam de fora.
- CNJ quebrado entre duas páginas não é juntado.

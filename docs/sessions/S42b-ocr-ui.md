# S42b — Converter PDF para XLSX: spike da tabela e entrada de imagem

> **Ciclo 0012:** item 11. Antes: S42a (`core/ocr.py`). Divisão aprovada (Q1): **S42b** spike +
> entrada (esta, M) · **S42c** núcleo em `core/` · **S42d** controller/página/docs · **S42e** build.

## Objetivo

Tabela em imagem/PDF → XLSX real (células em colunas), nunca texto corrido. Aqui: spike que
mede a reconstrução (posição das palavras e grade) e entrada de imagem, sem mudar comportamento.

## Fora de escopo
Código da reconstrução em `src/` (S42c); UI (S42d); build (S42e); manuscrito; rotação de 90°;
células mescladas (texto na 1ª célula).

## Decisões do dono
- **D3** tabela pela posição das palavras; saída em linhas de texto rejeitada. **D3b** só `.xlsx`.
- **D4** por página: só texto → camada de texto; com imagem embutida (`FPDF_PAGEOBJ_IMAGE`)
  ou sem texto → OCR da página renderizada. Cobre PDF misto e página mista.
- **D5** “Converter PDF para XLSX”; cartão cita imagem. id `pdf_xlsx`, ícone `TABLE_VIEW` (S42d).
- **Q2** páginas emendadas numa aba só (cabeçalho repetido some).
- **Q3** texto fora da tabela → 2ª aba `TEXTO` com `TEXTO`, `PÁGINA`, `TIPO PRESUMIDO`
  (título, rodapé, numeração de página, nota, outro); heurística por posição/tamanho na S42c.
- **Q4** metas do aceite abaixo. **Q5** fictícios + print real do dono (dados já fictícios).

## Tarefas

Lote 1 (1–4, entrada; sem mudar comportamento; independente do lote 2):
1. [x] `accepts_pdf: bool` → `accepted: frozenset[str] = SUPPORTED_SUFFIXES` — `ui/components/tool_layout.py:56,73`, `tool_inputs.py:47-51,68,76` (usa direto em `check_format`/`list_sheets`), `file_input.py:17,32-38,68`, `ui/pages/registry.py:45,57,91` (CNJ passa `PDF_ACCEPTED`) · verificar: `grep -rn accepts_pdf src tests` vazio · direto
2. [x] `picker_suffixes`/`picker_label` recebem `accepted` (ordem: `PICKER_SUFFIXES`, `.pdf`, imagens ordenadas) — `core/mime.py:31-38`; ajustar `tests/test_picker_extensions.py`, `tests/test_file_input_drive.py`, `tests/test_cnj_pdf.py` · direto
3. [x] MIMEs `image/png|jpeg|tiff|bmp` em `_MIME_SUFFIXES` + `mimes_for(accepted)` no `FileInput` no lugar de `(*SPREADSHEET_MIMES, PDF_MIME)` — `shared/drive.py:55`, `file_input.py:36-38` · verificar: teste de `accepted_by`/`suffix` com `.jpg` e `.tif` · direto
4. [x] Pseudo-aba `IMAGE_SHEET = "IMAGEM"` quando o sufixo real está em `IMAGE_SUFFIXES` e em `accepted`; dropzone diz “arquivo(s)” quando `accepted` não tem planilha — `core/io.py:95-112`, `file_input.py:48-51` · verificar: teste em `tests/test_sheets.py`; fim do lote: suíte inteira · verificador

Lote 2 (5–10, spike em `artifacts/spike_s42b/`, ignorado por `.gitignore:19`; nada em `src/`):
5. [ ] Copiar `/home/francis/Downloads/Captura_de_tela_20261209_141403.png` (1156×505) para
   `artifacts/spike_s42b/print_excel.png`; gabarito à mão em `gabarito/print_excel.json`
   (11 linhas × 14 colunas A–N, sem a faixa de letras/números do Excel; texto inteiro, p. ex.
   “PROCEDIMENTO COMUM”, “DATA ARQUIVAMENTO”, nota de N4 inteira; J–M vazias; datas como texto) · direto
6. [ ] Fixtures fictícias com gabarito JSON: PNG 6×4 **com bordas**, **sem bordas**, com célula de
   2 linhas, inclinada 1,5°, ruído/JPEG; PDF textual com `Td` por célula (writer à mão no molde de
   `tests/pdf_helpers.py:10`, bordas `re S` opcionais), 2 páginas com cabeçalho repetido, título,
   nota e “Página N” no rodapé; “escaneado” = esse PDF renderizado a 200 dpi; PDF misto · direto
7. [ ] `words.py`: palavras `(x0,y0,x1,y1,texto,conf)` em topo-esquerda. PDF: `get_charbox`/
   `get_text_range` agrupados por espaço e salto de x (comparar `get_rect`+`get_text_bounded`);
   inverter y. OCR: `GetIterator()` com `RIL.WORD` (`BoundingBox`, `GetUTF8Text`, `Confidence`);
   comparar PSM 4, 6 e 11 e ampliação 2×/3×/4× (o print tem fonte de ~9 px) · direto
8. [ ] `table.py`, dois modos. **Grade:** binarizar com limiar que pegue o cinza claro da grade do
   Excel, projeção com `numpy` (sem OpenCV) → linhas H/V → células; palavra → célula pelo centro.
   **Posição:** linhas por sobreposição de y (tolerância = mediana da altura), colunas por calhas de
   x vazias em ≥ 60% das linhas. Célula multilinha: juntar com espaço, e sem espaço quando a linha
   anterior encosta na borda direita (“PROCEDIMENT”+“O”). Descartar faixa de cabeçalho do Excel
   (letras em sequência no topo, inteiros na 1ª coluna). Texto fora da tabela → lista com página e
   tipo presumido (Q3). Célula passa por `clean_text` (`core/pdf.py:77`) · direto
9. [ ] `medir.py`: por fixture, forma certa?, % de células iguais ao gabarito (normaliza espaço),
   % de tipo presumido certo, tempo por página; grava `relatorio.md` · direto
10. [ ] Rodar em tudo + `ESCANEADO.pdf` de `artifacts/spike_s28/ficticias/`; escrever aqui em
   “Resultado do spike” os números, o modo escolhido (grade, posição ou grade com recuo para
   posição) e a heurística do Q3 que funcionou · ⚠ conselheiro se o print ou 2 metas falharem

## Aceite

- [ ] Lote 1: imagem aceita no seletor e no Drive com pseudo-aba IMAGEM; CNJ, Mesclar etc. iguais.
- [ ] Metas (Q4): PDF textual forma 100% e ≥ 98% das células; com bordas ≥ 90%; sem bordas ≥ 85%;
  escaneado ≥ 85%; inclinada/ruído ≥ 75%; ≤ 5 s/página a 300 dpi.
- [ ] Print do dono: forma 11×14 sem a faixa do Excel, ≥ 90% das células, multilinha de N4 e
  cabeçalho de 2 linhas numa célula, palavra quebrada reunida, J–M vazias, datas intactas.
- [ ] PDF de 2 páginas: uma tabela só, cabeçalho repetido fora; título/nota/rodapé medidos (Q3).
- [ ] Relatório com números por fixture; lint, formato, pyright, testes e docs verdes.

## Orçamento (~200 linhas) e arquivos prováveis

Ler: `core/ocr.py`, `core/pdf.py:44-90`, `tests/pdf_helpers.py`, `tests/test_ocr.py:1-40`,
`shared/drive.py:47-64,120-141`, `core/io.py:95-120`. Mudar: os do lote 1 e testes citados.

## Riscos

- Sem grade, célula de 2+ linhas vira 2 linhas (heurística: 1ª coluna vazia = continuação) e
  coluna sem calha funde; inclinação > 2° quebra as linhas (deskew só se medir ganho).
- Junção sem espaço erra em palavra que de fato termina na borda; medir no print.
- Grade tracejada ou só horizontal engana a projeção: recuo para o modo posição.
- Lote 1 toca CNJ e todas as ferramentas: suíte inteira verde antes do lote 2. `core/` sem Flet.
- Página mista sempre vai a OCR (perde a coordenada exata do texto nela).

## Próximo depois desta

S42c — núcleo em `core/` (`docs/sessions/S42c-tabela-core.md`); S42d e S42e em rascunho.

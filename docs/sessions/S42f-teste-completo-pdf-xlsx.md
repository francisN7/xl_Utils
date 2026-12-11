# S42f — Converter PDF para XLSX: teste completo

**Design:** aplica o aprovado (cartão do Início com título em até 2 linhas, `ui/pages/home.py:15`; trocar nome, fonte ou tamanho do cartão vira `⚠ dono` com galeria) · **Porte:** M

## Orçamento de contexto

`core/tools/pdf_xlsx.py`, `core/table/`, `controllers/pdf_xlsx.py`, `ui/pages/pdf_xlsx.py`,
`ui/pages/home.py`, `tests/{table,pdf}_helpers.py`, `docs/guide/release-linux.md` (Validação, 4 e 5),
`docs/reference/spike-s42b-tabela.md`, `artifacts/spike_s42b/` (fixtures, gabarito, `print_excel.png`).

## Objetivo

Garantir o funcionamento correto da ferramenta em todos os casos de teste cobertos na S42b e nas
sessões S42c–S42e, com arquivos reais e fictícios, pela UI e pelo executável.

## Casos a cobrir (mínimo)

- Entrada: PDF com texto, PDF escaneado, PDF misto (página com texto e imagem), PNG, JPEG, TIFF
  multipágina; PDF de 2 ou mais páginas com cabeçalho repetido.
- Tabela: com bordas, sem bordas, célula multilinha, palavra quebrada no meio, colunas vazias,
  imagem inclinada, ruído/JPEG, fonte pequena (a captura do dono: 11×14, ≥ 90%).
- Saída: aba da tabela e aba `TEXTO` (`TEXTO`, `PÁGINA`, `TIPO PRESUMIDO`); só `.xlsx`; datas e
  zeros à esquerda intactos; nome do original nunca alterado.
- Fluxo: progresso por página, cancelar sem salvar, vários arquivos, Drive com imagem e PDF.
- Regressão: CNJ e demais ferramentas iguais; lint, formato, pyright, testes e docs verdes.
- Empacotado: AppImage roda o OCR. Windows fica sem teste (o dono não tem mais ambiente).

## Achados da S42e

- No Início, o título do cartão aparece cortado: “Converter PDF para …”.
- `RuntimeError` do OCR no meio da página ainda cai em “Falha inesperada”.
- `artifacts/spike_s28/ficticias/ESCANEADO.pdf` tem páginas em branco: não serve de prova (usar
  `artifacts/spike_s42b/fixtures/pdf_escaneado.pdf`).

## Tarefas

Já cobertos por teste (só conferir, não duplicar): PDF textual, misto, PNG, TIFF 2 quadros, 2 páginas
com cabeçalho repetido e aba `TEXTO` (`test_pdf_xlsx.py`); bordas, sem bordas, multilinha, inclinada
(`test_table_image.py`); palavra quebrada (`test_table_layout.py:20`); progresso, cancelar, extensão
errada (`test_pdf_xlsx_controller.py`); vários arquivos (`test_pdf_xlsx_page.py:101,113`); MIMEs do
Drive (`test_file_input_drive.py:304`).

**Lote 1 — correção e testes que faltam** (1 independente de 2–4)
1. [ ] `RuntimeError` do tesserocr em `_ocr_page` vira `OcrError` com o nº da página (o controller já o
   converte em `InputError`) — `src/xl_utils/core/tools/pdf_xlsx.py:183` · verificar: teste com motor
   falso que levanta `RuntimeError` em `test_pdf_xlsx.py` e “Confira a seleção” em `test_pdf_xlsx_controller.py` · direto
2. [ ] Teste JPEG com ruído (`draw_table` salvo `.jpg` qualidade baixa) e fonte pequena (`size=` ≤ 12) —
   `tests/test_pdf_xlsx.py` · verificar: tabela igual às linhas desenhadas · direto
3. [ ] Teste colunas vazias com borda (sem borda é limite conhecido: registrar, não corrigir) —
   `tests/test_table_image.py` · verificar: forma e células vazias preservadas · direto
4. [ ] Teste ponta a ponta `run_pdf_xlsx` → `save_chosen` → `openpyxl`: `01/02/2026` e `007` saem como
   texto, arquivo `.xlsx`, original com o mesmo nome e bytes (inclusive com extensão errada) —
   `tests/test_pdf_xlsx_controller.py` · verificar: `uv run pytest tests/test_pdf_xlsx*.py` · direto

**Lote 2 — medição com o produto** (independente do 3)
5. [ ] Script fora do Git `artifacts/spike_s42f/medir.py`: `pdf_to_tables` (código do produto, não o do
   spike) em cada fixture de `artifacts/spike_s42b/fixtures/` e em `print_excel.png` contra
   `gabarito/*.json`; % de células e tempo; mais `PROCESSOS.pdf` (60 p., só tempo) · verificar: print
   11×14 e ≥ 90%; fixtures ≥ 99% · direto
6. [ ] Registrar a tabela de resultados numa seção “Medição S42f (produto)” — `docs/reference/spike-s42b-tabela.md`
   (após `## Resultado`) · verificar: `uv run python scripts/check_docs.py` · direto

**Lote 3 — UI** (depois do lote 1)
7. [ ] Reproduzir o título cortado no `--web` em 3 larguras e no desktop; corrigir em `tool_card` sem mudar
   nome, fonte nem `CARD_HEIGHT` — `src/xl_utils/ui/pages/home.py:38-48` · verificar: título em 2 linhas
   nos dois temas · verificador-visual. Só der para resolver mudando o visual: parar e perguntar (`⚠ dono`)
8. [ ] Roteiro no `--web`: PDF misto, PNG, TIFF, JPEG; progresso por página; cancelar sem salvar;
   2 arquivos; erro do lote 1 mostra “Confira a seleção” · verificar: prints e `.xlsx` abertos · verificador-visual
9. [ ] Drive com imagem e PDF no desktop (login real) · `⚠ dono`

**Lote 4 — empacotado** (depois dos lotes 1 e 3)
10. [ ] `bash scripts/build_linux.sh` e passos 4–5 de `docs/guide/release-linux.md` com
    `pdf_escaneado.pdf`, um TIFF e um JPEG · verificar: `.xlsx` certo no Ubuntu limpo · direto
11. [ ] Registrar Windows “sem teste manual” na entrega; achados fora do escopo vão ao backlog · direto

## Riscos

- Título: desktop e `--web` podem diferir; medição abaixo do spike: registrar e levar ao dono, sem
  mexer em limiar às pressas. Tema claro (backlog) não reproduziu no `--web`: fora, salvo se aparecer.

## Fora de escopo

Mudança de comportamento (falha achada vira correção nesta sessão só se pequena; senão, item de
backlog ou sessão nova); manuscrito; células mescladas; rotação de 90°; coluna vazia sem borda.

## Aceite

- [ ] Cada caso acima tem teste automatizado ou roteiro executado, com resultado registrado.
- [ ] `RuntimeError` do OCR vira erro de entrada; título do cartão inteiro (ou decisão do dono).
- [ ] Falhas achadas corrigidas ou registradas com decisão do dono.

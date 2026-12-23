# Ciclo 0012 — Backlog inteiro e release 0.5.0

Fechado em 2026-12-11, com a release `v0.5.0`. Ciclo anterior:
[`0011-plugins-no-inicio-e-correcoes.md`](0011-plugins-no-inicio-e-correcoes.md) · seguinte: [`0013-api-e-contrato-de-plugins.md`](0013-api-e-contrato-de-plugins.md).

## Sessões

Estado: `[ ]` pendente · `[~]` em andamento · `[x]` concluída. Ao concluir,
a linha recebe entrega e aceite e a spec sai de `docs/sessions/`.

| Sessão | Entrega | Aceite | Estado |
|---|---|---|---|
| S32 | Cabeçalhos do Início e dos plugins livres do menu do topo; cartões com a largura toda. | Testes de cabeçalho e `verificador-visual` em 3 larguras e 2 temas. | [x] |
| S33 | Rótulos das opções de plugin inteiros, com caixa de seleção clicável e rótulo acima dos campos. | Testes em `test_plugins_ui.py` e `verificador-visual` no `--web`. | [x] |
| S34 | Painel de resultado fiel ao estado: “Pronto para executar.” e o local onde salvou. | 4 testes em `test_layout.py` e `verificador-visual` no `--web`. | [x] |
| S35 | Células da prévia param em 260 px com `…` e o valor inteiro no tooltip; arquivo gravado intacto. | 6 testes em `test_preview_table.py` e `verificador-visual`. | [x] |
| S36 | Prévia com 15 linhas e botão Expandir para tela cheia, em ferramentas e plugins. | 8 testes em `test_preview_table.py` e `verificador-visual`. | [x] |
| S37 | Executar desabilitado durante a leitura das abas, com progresso por arquivo e volta ao estado pronto. | 6 testes em `test_layout.py` e `verificador-visual`. | [x] |
| S38 | Sidebar vira trilho de ícones abaixo de 900 px; abaixo de 600 px o menu do topo ganha faixa própria. | Testes em `test_sidebar_navigation.py` e `verificador-visual` em várias larguras. | [x] |
| S39 | Recortar com “Ordenar antes de recortar” por até 3 colunas (texto, número BR, datas). | 41 testes em `test_sort.py`, 11 em `test_cut.py` e `verificador-visual`. | [x] |
| S40 | Extrair CNJs aceita PDF com texto selecionável, página a página e cancelável. | Testes em `test_pdf.py`, `test_cnj.py` e `test_cnj_pdf.py`; PDF real conferido. | [x] |
| S41 | Relatório da revisão completa de `src/` em `code-review-s41.md`, com 7 sessões de correção. | Altos reproduzidos ou conferidos no código; ver o relatório. | [x] |
| S41a | Os 5 altos da revisão corrigidos (CSV UTF-8, texto com `=`, data do Excel, falso CNJ, Plugins). | Cada achado com teste visto falhando antes; detalhe nos commits `S41a:`. | [x] |
| S41b | Médios de core, controllers, shared e plugins corrigidos. | Cada bug com teste visto falhando antes; detalhe nos commits `S41b:` e no relatório. | [x] |
| S41c | Os 21 médios da UI corrigidos em 5 lotes (estado ocupado, painel, Drive, Plugins, Mesclar, CNJ). | Testes vistos falhando antes e `verificador-visual`; detalhe nos commits `S41c:` e no relatório. | [x] |
| S41d | Dez regras duplicadas com fonte única (pasta do app, gravação atômica, prelúdio e log, lote, Recortar, PDF, plugin); seletor cita `.xlsm`/`.htm`. | Teste por fonte nova e ordem do log nas quatro ferramentas; `verificador-visual` nos dois temas; detalhe nos commits `S41d:`. | [x] |
| S41e | `tool_layout.py` (1216 linhas) dividido: tela no `ToolLayout` (326), entradas, execução, gravação local e Drive em controladores próprios, estado ocupado em `tool_busy` e `OverlayHost` sem ciclo de tipos. | Testes sem mudar asserções (só o acesso); `verificador-visual` nas quatro ferramentas e nos dois temas; detalhe nos commits `S41e:`. | [x] |
| S41h | `result_panel.py` (578 linhas) dividido: estado único (`PanelKind`, `_apply_state`) e partes de status, ações de salvar e log em módulos próprios. | Testes sem mudar asserções (só o acesso); `verificador-visual` no `--web` nos dois temas; detalhe nos commits `S41h:`. | [x] |
| S41f | Contrato de plugins dividido: `manifest.py` (825) em `api_version`, `manifest_model`, `manifest_fields` e `manifest_options` (`_options` por tipo); `package.py` (724) em `sidecar`, `package_rules`, `archive` e `build`, com `package.py` como fachada; `pages/plugins.py` (590 → 405) com cartões e diálogos em `ui/components/plugin_cards.py`; E1-4 e E1-6 de graça. | Testes sem mudar asserções (só o alvo do `monkeypatch` do sidecar); `xl-utils-plugin check` no `_molde` igual; `verificador-visual` no `--web` (instalar, abrir, remover, dois temas); detalhe nos commits `S41f:`. | [x] |
| S41g | Paleta tipada (T1, fragmento 1): `Palette` congelada em `ui/theme.py`, acesso `theme.palette.TOKEN`, sem `globals().update`. | Testes sem mudar asserções (só o acesso); pyright sem os erros de tema; `verificador-visual` nos dois temas. | [x] |
| S41i | Tipos fora da UI (T1, fragmento 2): pyright 70 → 0 em `src/` (`dtype`/`engine`/`flavor` tipados, Protocols somente leitura, ignores só com regra e motivo); `pyright` em dev, `[tool.pyright]`, passo `Types` no CI e linha “tipos” no `AGENTS.md` (o `verificador` lê de lá). | `uv run pyright` a zero; testes sem mudar asserções; lint, formato e docs verdes; detalhe no commit `S41i:`. | [x] |
| S41j | Camadas (T2, fragmento 3): regra de I/O do Drive em `shared/drive_service.py`, `plugin_cli.py` sem Flet e contrato de camadas por `ast` em `tests/test_layers.py`. | Contrato falhando de propósito num caso de teste; verificador verde (978 testes); detalhe nos commits `S41j:` e no ADR 0002. | [x] |
| S41k | Ruff (T3, fragmento 4): `RUF100` e `ARG` ligados; 24 `noqa` sem uso saem (motivo vira comentário); `ARG` zerado em `src/` (`_`) e em `tests/` (`usefixtures`, `_` e 6 `noqa` com motivo para o que o código real chama por nome); sem ignore por pasta. | Lint, formato, pyright, docs e 979 testes verdes, sem mudar asserções; detalhe no commit `S41k:`. | [x] |
| S42a | OCR, fragmento 1: `core/ocr.py` lê PNG, TIFF multipágina e PDF escaneado (tesserocr, `por` do tessdata_best em `ocr_data/`), com o filtro do `all_str`. | Imagens fictícias viram texto nos testes; lint, formato, pyright, docs e 992 testes verdes; detalhe nos commits `S42a:`. | [x] |
| S42b | Converter PDF para XLSX, fragmento 2: entrada de imagem (seletor, Drive, aba IMAGEM) e spike da reconstrução de tabela (grade e posição). | Lote 1: `accepted` no lugar de `accepts_pdf`, MIMEs de imagem, aba IMAGEM. Spike: grade com recuo para posição, 98% das células na captura do dono e 99–100% nas fictícias ([`reference/spike-s42b-tabela.md`](../reference/spike-s42b-tabela.md)); lint, formato, pyright, docs e testes verdes; commits `S42b:`. | [x] |
| S42c1 | Converter PDF para XLSX, fragmento 3: `core/table/` (uma página vira tabela: palavras, grade/posição, deskew). | `core/table/{words,layout,image,page}.py`: grade com recuo para posição, deskew, linhas apagadas antes do OCR, continuação de célula sem borda; numpy direto. Print do dono: 11×14, 98% (`scale=4`); fixtures desenhadas nos testes 100%; lint, formato, pyright, docs e testes verdes; commits `S42c1:`. | [x] |
| S42c2 | Converter PDF para XLSX, fragmento 3b: `core/tools/pdf_xlsx.py` (documento inteiro: D4, emenda, aba TEXTO). | PDF textual, escaneado, misto ou imagem viram uma tabela emendada e a aba `TEXTO`; página já reta não é mais girada pelo OCR. | Testes com PDFs fictícios; print do dono 11×14 e 98%; escaneado 98,7%. | [x] |
| S42d | Converter PDF para XLSX na UI, com progresso, cancelar e números em destaque; ferramentas em ordem alfabética (ADR 0040). | `verificador` verde; `verificador-visual` no `--web` com PDF misto, imagem e arquivo vazio. | [x] |
| S42e | OCR no AppImage e no build do Windows, com checagem do bundle; ADR 0041 e ajuda da ferramenta. | AppImage no Ubuntu 24.04 limpo converteu PDF escaneado e imagem; OCR no Windows não testado. | [x] |
| S42f | Converter PDF para XLSX testado por inteiro; corrigidos fundo acinzentado, coluna sem borda, erro do OCR e títulos cortados no Início. | Testes verdes, roteiro no `--web`, AppImage em Ubuntu limpo e Drive testado pelo dono; Windows sem teste; commits `S42f:`. | [x] |
| S43 | Release `v0.5.0` publicada como Latest com instalador do Windows (109,4 MiB), AppImage (96,8 MiB) e `SHA256SUMS.txt`. | Run 48804292186 verde e SHA-256 conferidos no download; Windows só no CI; conferências manuais do dono pendentes. | [x] |

Decidido pelo dono em 2026-12-07: entra todo o backlog, do mais simples ao mais
difícil, e a release 0.5.0 fecha o ciclo. Em 2026-12-11 o dono decidiu publicar o
instalador do Windows sem teste manual; as notas da release avisam.

# Roadmap atual

Ciclo ativo: **0012 — Backlog inteiro e release 0.5.0**. Objetivo: resolver todo
o backlog, do item mais simples ao mais difícil, e lançar a 0.5.0 no fim.
O ciclo 0011 fechou em 2026-12-07
([`0011-plugins-no-inicio-e-correcoes.md`](0011-plugins-no-inicio-e-correcoes.md)); os ciclos
fechados estão em [`README.md`](README.md), nesta mesma pasta.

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
| S43 | Lançamento da 0.5.0 | — | [ ] |

## Backlog

Valor, custo e pré-requisito são estimativa do agente; o dono ajusta se
discordar. O custo foi usado para ordenar o ciclo.

### Do ciclo, em ordem

Decidido pelo dono em 2026-12-07: entra todo o backlog, do mais simples ao mais
difícil, e a release 0.5.0 fecha o ciclo. A ordem e o custo são estimativa do
agente: item que se revelar maior vira sessão com letra (ex.: S41a, S41b).

| # | Item | Valor | Custo | Pré-requisito |
|---|---|---|---|---|
| 1 | “Entrar com Google” sobrepõe o título do Início → S32 | médio | baixo | — |
| 2 | Rótulos longos das opções de plugin cortados → S33 | médio | baixo | — |
| 3 | Textos do painel de resultado fora do estado real → S34 | médio | baixo | — |
| 4 | Prévia com largura de coluna limitada → S35 | alto | baixo | — |
| 5 | Prévia do resultado expansível e com 15 linhas → S36 | médio | médio | S35 (mesma tabela de prévia) |
| 6 | Aviso de “Lendo as abas...” não some nem mostra progresso → S37 | alto | médio | — |
| 7 | Sidebar não recolhe em janela estreita → S38 | baixo | médio | — |
| 8 | Reordenar antes de recortar → S39 | médio | médio-alto | — |
| 9 | Extrator de CNJ aceitar PDF → S40 | alto | alto | — |
| 10 | Revisão completa do código → S41 (relatório), S41a–S41g (correções) | alto | alto | — |
| 11 | OCR: PDF escaneado ou imagem para planilha → S42 | alto | alto | — |
| 12 | Lançamento da 0.5.0 → S43 | alto | baixo | S32–S42 (com S41a–S41g) |

#### 1. “Entrar com Google” sobrepõe o título do Início → S32

Visto na S31 (`--web`, ~800 px, dois temas): o botão do topo cobre o “?” de
“O que você precisa fazer hoje?”. As páginas de ferramenta reservam
`theme.TOP_MENU_RESERVE` no cabeçalho; o título do Início não reserva.

#### 2. Rótulos longos das opções de plugin cortados → S33

Visto na S28a (`--web`, 800×600, tema escuro): no Vínculo, “Manter apenas um
campo vinculante — AGENDA” e “— FINANCEIRO” cortam na borda direita do cartão
de Opções, sem quebra nem reticências (`ui/pages/plugin_tool.py`, `ft.Checkbox`
com `label`). Já acontecia antes dos chips. Parecido com a S31, mas nas opções.

#### 3. Textos do painel de resultado fora do estado real → S34

Visto na S28, mas vale para todas as ferramentas (`ui/components/tool_layout.py`):
depois de anexar um arquivo, o painel ainda diz “Selecione um arquivo para
começar.” (`ResultPanel.set_idle`), e “Salvar em output/” mostra “Arquivo
gravado no destino escolhido.”, embora nenhum destino tenha sido escolhido.

#### 4. Prévia com largura de coluna limitada → S35

Na prévia, uma coluna de texto longo (ex.: `DESCRIÇÃO`) estica a célula por
todo o conteúdo e a tabela fica impossível de ler. Limitar a largura das
colunas em `ui/components/preview_table.py` e cortar com reticências só na
prévia; a célula da planilha de saída não muda. Combina com o item “Prévia do
resultado expansível e com 15 linhas” e pode entrar na mesma sessão.

#### 5. Prévia do resultado expansível e com 15 linhas → S36

Com a janela em meia tela, o painel “3. Resultado” fica pequeno demais para a
prévia da planilha de saída. Acrescentar a opção de expandir a prévia, como o
botão de tela cheia (`FULLSCREEN`/`FULLSCREEN_EXIT`) que o Mesclar já tem em
`ui/pages/merge.py`, valendo para todas as ferramentas que usam o
`result_panel`. A prévia passa a mostrar só as 15 primeiras linhas (hoje
`MAX_ROWS = 100` em `ui/components/preview_table.py`).

#### 6. Aviso de “Lendo as abas...” não some nem mostra progresso → S37

Clicar em “Executar” enquanto as abas carregam mostra “Lendo as abas...” no
painel de resultado, mas o aviso fica lá depois que a leitura termina, sem
dizer que acabou e sem progresso. Visto num plugin, mas o aviso sai de
`ToolLayout._run` (`ui/components/tool_layout.py`), comum a todas as
ferramentas e aos plugins; o Mesclar tem outro em `ui/pages/merge.py`.
Decidir na sessão: limpar o aviso (ou executar sozinho) quando a leitura
terminar e mostrar o andamento da leitura.

#### 7. Sidebar não recolhe em janela estreita → S38

Visto na S31 (`--web`, 375 px): a sidebar continua com ~260 px e sobram ~65 px
para o conteúdo; o título do Início quebra quase letra a letra e os cartões
mostram só o ícone. Vale para todas as telas (`app.py`, shell e navegação).
Decidir na sessão a partir de que largura a sidebar vira trilho de ícones ou
menu.

#### 8. Reordenar antes de recortar → S39

Opção no Recortar para ordenar a planilha antes de dividi-la. Ao ligar, o
usuário escolhe as colunas, o tipo de valor de cada uma (texto, número, data…)
e a prioridade, que é a ordem de execução da ordenação (1ª coluna, desempate
pela 2ª e assim por diante), com crescente/decrescente por coluna.

O tipo escolhido vale só para comparar, nunca para gravar: a ordenação usa uma
chave derivada (ex.: data em texto “31/12/2024” interpretada como data só na
chave) e a saída mantém o valor e o tipo originais da célula. A regra fica pura
em `core/tools/cut.py` (ou módulo vizinho) e passa pelo pipeline do `all_str`
como as demais. A sessão decide: formatos aceitos por tipo (datas BR/ISO,
número com vírgula decimal), onde vão os valores que não convertem (fim, com
aviso da contagem), ordenação estável e se a ordem vale por aba ou para todas.

#### 9. Extrator de CNJ aceitar PDF → S40

O extrator de CNJ passa a aceitar PDF com texto selecionável, lendo somente o
texto, sem OCR. A leitura deve cobrir CNJ quebrado entre linhas. PDF ou página
sem texto gera aviso, para não parecer que não há CNJ. Um PDF real de 1852
páginas, convertido por fora com `pdftotext`, mostrou dois cuidados: aguentar
arquivo grande (107 MB, 185 mil linhas de texto) e CNJ fora do padrão na origem,
com dígito faltando, que o extrator ignora sem avisar. Para o PDF vir do Drive,
a ferramenta passa `(*SPREADSHEET_MIMES, PDF_MIME)` em `mimetypes` até
`DriveSession.open_from_drive`; o filtro do Picker e a recusa antes de baixar
já respeitam a lista (S24).

#### 10. Revisão completa do código → S41, S41a–S41h

Relatório pronto (S41): [`code-review-s41.md`](../reference/code-review-s41.md).
Os achados viraram oito sessões de correção, aprovadas pelo dono em 2026-12-07
e feitas nesta ordem antes da S42: S41a altos (M), S41b médios de core e
serviços (M), S41c médios da UI (G), S41d fonte única (M), S41e divisão do
`tool_layout` (M), S41h divisão do `result_panel` (M; a S41e de custo G
foi dividida em duas), S41f divisão do contrato de plugins (M, feita) e
S41g tipos e camadas no CI (G).

Revisar o repo inteiro atrás de bugs de lógica e execução, decisões ruins ou
contraditórias, código mal otimizado, funções que deveriam ser separadas e
reaproveitadas, nomes pouco intuitivos, código não idiomático ou fora de clean
code e trechos sem comentário ou explicação. Primeiro sai um relatório com
evidências; depois, sessões de correção.

O checklist são as [regras gerais](../rules/README.md). A revisão de docs de
2026-12-02 já mediu: sem imports cíclicos e sem violação de camada, mas nada
confere isso no CI; não há verificador de tipos; `ui/components/tool_layout.py`
(1047 linhas), `core/plugins/manifest.py` (774), `core/plugins/package.py`
(685), `ui/components/result_panel.py` (553) e `ui/pages/plugins.py` (537)
passam do alerta de 500 linhas.

#### 11. Converter PDF para XLSX (tabela em PDF ou imagem) → S42

Ferramenta nova: recebe PDF (com texto, escaneado ou misto) ou imagem de uma
planilha e devolve um `.xlsx` com a tabela em células, mais a aba `TEXTO` com o
que ficou fora dela. Fragmentada: S42a motor de OCR (`core/ocr.py`), S42b imagem
na entrada e spike da tabela
([`../reference/spike-s42b-tabela.md`](../reference/spike-s42b-tabela.md)), S42c1
(página) e S42c2 (documento) em `core/`, S42d controller, página e docs, S42e build (`flet pack`,
instalador, AppImage, ADR do motor). Saída só `.xlsx` (ADR 0008).

#### 12. Lançamento da 0.5.0 → S43

Último item do ciclo. Release `v0.5.0` no GitHub com o instalador do Windows, o
AppImage e o `SHA256SUMS.txt`, como a S23c fez com a 0.4.0
([`0009-investigacoes-de-ui.md`](0009-investigacoes-de-ui.md)): versão em
`pyproject.toml`, `__init__.py` e `installer/xl_utils.iss`; seção 0.5.0 no
`CHANGELOG.md` a partir do “Não lançado”; `uv lock`; CI de release verde com
smoke test; notas com requisitos e SmartScreen. Roteiros em
[`../guide/release-windows.md`](../guide/release-windows.md) e
[`../guide/release-linux.md`](../guide/release-linux.md). Antes, com o dono:
Environment `release` + `release.yml` (pendente desde a S25), páginas no Pages
e conferência da S30 no desktop. O ciclo 0012 fecha com a release.

### Sem ordem definida

| Item | Valor | Custo | Pré-requisito |
|---|---|---|---|
| Converter PDF para XLSX: tabela **sem grade** com célula muito longa não vira tabela, vai tudo para a aba `TEXTO`. Caso de teste proposital: na vida real planilhas costumam ter grade, então pode nem ser necessário. Ver depois se dá para resolver ou se é limitação real ([detalhes](#tabela-sem-grade-com-célula-longa)) | baixo | alto | — |
| Início rolado: o botão “Entrar com Google” fica sem fundo por cima dos cartões e o texto embaralha (visto na S42f, 800 a 1024 px, dois temas) | médio | baixo | — |
| Converter PDF para XLSX com imagem corrompida: o aviso traz trecho em inglês (“cannot identify image file”) e o caminho completo (visto na S42f) | baixo | baixo | — |
| Seletor de arquivos do Converter PDF para XLSX no desktop tem o título “Selecione a planilha” (visto na S42f, AppImage) | baixo | baixo | — |
| Ferramenta que lê PDF/imagem: depois de remover o arquivo, a área de escolha diz “selecionar as planilhas”, e o seletor “Abas” aparece só com a pseudo-aba (visto na S42d) | baixo | baixo | — |
| Início e sidebar com uma divisão própria para os plugins, separados abaixo das ferramentas nativas (pedido do dono na galeria da S42d; é mudança visual, pede galeria) | médio | médio | S42d |
| Layout de página em janela < 600 px: colunas das ferramentas (Entrada/Opções × Resultado) empilhadas e cabeçalho de Plugins com os botões abaixo do título (visto na S38, `--web` a 375 px: texto quebra letra a letra) | baixo | médio | S38 |
| Cabeçalho de Plugins a 800 px: o texto de apoio fica numa coluna de ~130 px e quebra em 9 linhas (visto na S41f; entra junto do item de janela < 600 px acima) | baixo | baixo | — |
| Instalar plugin repetido mostra o código cru: “Não foi possível instalar: plugin_duplicate: Já existe…” (`ui/pages/plugins.py`, `_install_async`/`_fail`; visto na S41f) | baixo | baixo | — |
| Contraste fraco do texto secundário (id · versão, caminho, ajuda do cabeçalho) no tema Dracula nos cartões de Plugins; medido só a olho (visto na S41f) | baixo | baixo | — |
| Ícone do status do painel de resultado nunca muda (fica o “i” cinza): `StatusHeader.show` grava em `Icon.name`, mas no Flet 1.x o campo é `icon` (visto pelo pyright na S41h, `ui/components/result_status.py`); corrigir com teste que veja o ícone trocar | médio | baixo | — |
| App aberto já no tema claro mistura temas: barra lateral e fundo claros, cartões das ferramentas escuros e texto quase ilegível até trocar o tema duas vezes (visto pelo `verificador-visual` na S41h, `--web`, spike S28 com tema claro salvo); conferir `theme.apply` na abertura × `restyle` só na troca (`app.py:26,101-110`) | alto | baixo | — |
| Depois de “Não foi possível copiar.”, o aviso empurra o ícone de copiar log para fora do cartão a 800 px (`ui/components/result_log.py`, cabeçalho do log; visto na S41h) | baixo | baixo | — |
| Alinhar detalhes visuais finos. Exemplo visto pelo dono (2026-12-07): o círculo de hover do botão de configurações (engrenagem do menu do topo, `ui/components/top_menu.py`) não fica centrado no ícone. Na sessão, varrer os outros botões de ícone atrás do mesmo tipo de desalinhamento | baixo | baixo | — |

#### Tabela sem grade com célula longa

Visto na S42f com um PDF de texto selecionável exportado do Excel (cópias fora do
Git em `artifacts/spike_s42f/reais/`; a versão com grade tem os mesmos dados e
serve de gabarito: 19 linhas, 9 colunas). O dono tirou a grade de propósito para
testar e acha que o caso pode não existir na prática: ninguém organiza uma
planilha sem grades.

- A busca por colunas (`core/table/layout.position_table`) conta a cobertura em
  todas as linhas de texto: as dezenas de linhas da célula longa fazem as demais
  colunas parecerem vazias, e não sai tabela.
- A camada de texto traz o resto cortado da célula, invisível na página, por
  cima das linhas de baixo. Parte está fora do recorte (`FPDFPageObj_GetClipPath`
  acusa); parte parece coberta por fundo branco (hipótese, não conferida).
- A célula é alinhada embaixo (o texto fica acima da sua linha; a continuação de
  hoje junta com a de cima) e as datas mudam de alinhamento no meio da tabela.

## Manutenção

- Rodar `uv lock --upgrade` no início do ciclo e validar pandas/Flet — critério:
  testes verdes e app abrindo.
- Revisar o check de docs no CI a cada mudança de documentação.
- Atualizar o code tour quando um módulo do core mudar de papel.
- Refazer o instalador e a validação no Sandbox quando a versão ou o ícone
  mudar; o roteiro está em [`../guide/release-windows.md`](../guide/release-windows.md).
- Revalidar o AppImage numa distro limpa (Podman) quando a versão, o Flet ou o
  ícone mudar; o roteiro está em [`../guide/release-linux.md`](../guide/release-linux.md).
- Fechar o ciclo transformando esta página em `docs/roadmap/NNNN-titulo.md`; as
  specs já saíram a cada encerramento.

## Gatilhos (não são backlog)

- Suporte a macOS — só entra quando houver máquina para testar.
- Internacionalização — só entra se aparecer usuário fora do PT-BR.
- Drag & drop real de arquivos — implementar apenas quando houver solução viável
  e confiável.
- Auto-update e assinatura de código — só entram se o SmartScreen incomodar
  usuários de verdade.
- Sandbox/subprocesso de plugin — só entra com uma API nova e um motivo real.

## Descartados (não voltam sem decisão nova)

- Histórico de execuções — descartado pelo dono ao fechar o ciclo 0004.
- CLI com `click` — a branch `cli-app` foi apagada; ver ADR 0001.
- `demoji` — incompatível com Python 3.15 e API removida; ver ADR 0001.
- Ferramentas `convert` (JSON → planilha) e `quick_replace` (substituir nomes) —
  saem sem substituto, conforme decisão do dono.
- Página própria de `remove_emoji` — a remoção de emojis entra no pipeline do
  `all_str`; ver ADR 0004.
- Renomear o arquivo original do usuário para “corrigir” extensão — proibido por
  design; a leitura usa o tipo real sem tocar no arquivo.
- Normalizar quebras de linha automaticamente — rejeitado; preservar o texto.
- Arquivar documentação em `.7z`/`.zip` — o Git é o arquivo; ver ADR 0020.
- Nuitka no empacotamento — sem integração com o cliente desktop do Flet; ver
  ADR 0021.
- Importar todos os plugins na abertura do app — ver ADR 0024.
- Botão ( i ) em cada ferramenta com página de ajuda empacotada — ver ADR 0034.
- Migrar a stack para PySide6 ou embutir webview só para ter seletor de arquivos
  — preterido no ADR 0025.
- Seletor do Drive em Flet e escopo `drive`/`drive.readonly` — exigiriam escopo
  restrito e verificação anual; ver ADR 0026.

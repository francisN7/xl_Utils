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
| S32 | Título e subtítulo do Início (e o título de plugin ilegível) reservam a faixa do menu do topo; cartões com a largura toda | Testes do cabeçalho em `test_home.py` e `test_plugins_ui.py`; `verificador-visual` no `--web` em 800/1100/1440 px, dois temas, deslogado: sem sobreposição, console limpo | [x] |
| S33 | Rótulos das opções de plugin inteiros, quebrando linha: caixa de seleção com texto ao lado que alterna ao clique; texto, número e lista com o rótulo acima do campo | Testes em `test_plugins_ui.py` (rótulo longo, clique alterna, rótulo acima, valores chegam ao plugin); `verificador-visual` no `--web` (Vínculo + 3 campos de rótulo com 60 caracteres) a 800/1440 px, dois temas: nada corta, console limpo | [x] |
| S34 | Painel de resultado fiel ao estado: com as entradas prontas diz “Pronto para executar.” (lista simples e entradas rotuladas, via `_ready()`); o salvar informa onde gravou (“no destino escolhido” × “em output/”) | 4 testes novos em `test_layout.py` (idle com/sem arquivo, rotuladas, salvar em `output/` × diálogo); `verificador-visual` no `--web` (spike S28: Tratamento de texto e Verificar Vínculos): textos certos, console limpo | [x] |
| S35 | Na prévia, célula e cabeçalho param em 260 px (`CELL_MAX_WIDTH`) e terminam em `…`; texto longo ou com quebra de linha mostra o valor inteiro no tooltip do próprio texto; planilha gravada intacta | 6 testes em `test_preview_table.py` (célula longa, curta, com `\n`, cabeçalho, `_cell`, frame inalterado); `verificador-visual` no `--web` (spike S28, `DESCRICOES.xlsx` fictícia) a 800/1440 px, dois temas: `…` sem letra cortada, rolagem ok, tooltip no hover, console limpo | [x] |
| S36 | Prévia com as 15 primeiras linhas (o arquivo gravado tem todas) e botão **Expandir** ao lado de “Prévia”: a mesma tabela abre em tela cheia, com **Restaurar** fora do menu do topo; a aba escolhida vale nos dois modos; vale para ferramentas nativas e plugins (`OverlayHost` próprio da prévia no `ToolLayout`); sem Esc | 8 testes novos em `test_preview_table.py` (15 linhas, botão só com frames e host, expandir/restaurar movem a mesma tabela, aba nos dois sentidos, limpar fecha a tela cheia, host próprio no `ToolLayout`, reserva do menu); `verificador-visual` no `--web` (spike S28: Tratamento de texto com `DESCRICOES.xlsx` e Verificar Vínculos) a 800/1440 px, dois temas: expandir/restaurar ok, aba preservada, rolagem horizontal ok, servidor sem erros | [x] |
| S37 | Executar desabilitado chega ao cliente no início da leitura (antes ficava habilitado na tela e o clique prendia “Lendo as abas...” no painel); se o aviso aparecer, volta a “Pronto para executar.” (ou ao pedido de arquivo) no fim; leitura arquivo a arquivo no coroutine, com “Lendo as abas (i de N)...” no seletor e no aviso; leitura obsoleta não toca no aviso da nova. Decisão do dono: só limpar, sem executar sozinho | 6 testes novos em `test_layout.py` (aviso some, rotulada incompleta, status alheio intacto, progresso 1–3 de 3, leitura obsoleta, botão desabilitado enviado já); `verificador-visual` no `--web` (spike S28 com leitura atrasada em 2 s/arquivo, Tratamento de texto com 4 fictícios): progresso subindo, Executar desabilitado e clique sem efeito durante a leitura, nada sobra no fim, console limpo | [x] |
| S38 | Abaixo de 900 px a sidebar vira trilho de ícones de 72 px (nome no tooltip, tema como ícone, versão como bolinha que abre o Sobre); abaixo de 600 px o conteúdo desce 56 px e o menu do topo fica sozinho nessa faixa, com os cabeçalhos sem a reserva de 220 px (`theme.menu_band`, ADR 0037). Troca automática no resize, só quando o modo muda; o menu nunca muda de pai. Decisões do dono: 900 px, trilho, sem recolher à mão; faixa abaixo de 600 px. Colunas das ferramentas e cabeçalho de Plugins a 375 px ficaram para o backlog | 6 testes novos em `test_sidebar_navigation.py` (limite, rótulos × tooltips, só muda com o modo, seleção preservada, começar recolhida + tema, Sobre) e 4 em `test_theme.py` (resize no `main`, registro da reserva, limite da faixa, faixa no `main`); `verificador-visual` no `--web` a 375/800/1440 px, dois temas, Início/Recortar/Plugins com transições sem recarregar: Início legível a 375, nada sob o menu, item selecionado preservado, console sem avisos de dessincronia | [x] |
| S39 | No Recortar, “Ordenar antes de recortar” ordena cada aba por até 3 colunas (texto sem caixa/acento, número BR e simples, data dd/mm/aaaa ou mm/dd/aaaa, ISO nas duas, ano de 2 dígitos 00–68 → 2000), crescente/decrescente, estável; vazios e não convertidos no fim com contagem no resumo e no log; células gravadas intactas (`core/tools/sort.py`, ADR 0038). Decisões do dono: ordem por aba com menu de aba e “Copiar para as outras abas” pelo nome da coluna; 3 prioridades fixas; sem hora | 41 testes em `test_sort.py` e 11 novos em `test_cut.py` (controller com plano em uma e várias abas, coluna ausente, `sheet_columns`; UI: liga/desliga, ordem por aba, copiar, refresh, aviso no resumo); `verificador-visual` no `--web` (spike S28, `ORDENAR.xlsx` fictícia com 2 abas) a 1024/800 px, dois temas: ordem da prévia como esperado, prioridades preservadas por aba, nada cortado, console limpo. 1440 px não coube no painel | [x] |
| S40 | Extrair CNJs aceita PDF com texto selecionável (`core/pdf.py`, pypdfium2, página a página fora da UI thread, “página i de N” e cancelamento entre páginas): aba `PROCESSOS` com a coluna `PÁGINAS`; CNJ com bloco partido entre linhas (só pontuado); quase CNJ (um dígito a menos) na aba `REVISAR`; PDF sem texto avisa e páginas sem texto entram no resumo; PDF aceito só no CNJ (`accepts_pdf`, seletor, Drive com `PDF_MIME`, pseudo-aba `PDF`). Decisões do dono: pypdfium2, únicos + `PÁGINAS`, `REVISAR` só no PDF (ADR 0039) | 5 testes em `test_pdf.py` (PDF escrito à mão em `tests/pdf_helpers.py`), 8 novos em `test_cnj.py` (quebra no bloco, duas linhas numéricas, quase CNJ, coletor) e 8 em `test_cnj_pdf.py` (controller, progresso, cancelamento, aceite só no CNJ, pseudo-aba, resumo, PDF escaneado) e 1 em `test_file_input_drive.py` (Drive pede `PDF_MIME` só com `accepts_pdf`); build Linux com `libpdfium.so` no AppImage; `verificador-visual` no `--web` (spike S28, `PROCESSOS.pdf` de 60 p. e `ESCANEADO.pdf`) a 1280/800 px, dois temas: resumo com páginas sem texto e quase CNJ, `REVISAR` certa, aviso de escaneado, PDF recusado no Recortar, console limpo. Windows (`flet pack`) e PDF real ficam com o dono | [x] |
| S41 | Relatório da revisão completa de `src/` em `docs/reference/code-review-s41.md`: 5 altos (CSV UTF-8 lido como cp1252 após 64 KiB, texto com `=` gravado como fórmula, data nativa do xlsx que não ordena, falso CNJ com espaço entre blocos, Plugins atualizando a UI fora da thread), cerca de 50 médios, os baixos agrupados, as medições e o recorte em S41a–S41g. Decisões do dono: relatório em `docs/reference/`, recorte por gravidade com as refatorações grandes à parte, tipos e camadas só recomendados (ligar na S41g), as 7 sessões antes da S42, e o Cancelar da barra não grava na raiz do Drive | Seis lotes de leitura com subagentes; todos os altos reproduzidos (A1–A4 executando o código pelo pipeline real) ou conferidos no código (E1-1), e os médios marcados ✔ também; medições pelo `verificador`: ruff com regras extras (103), pyright 1.1.414 com o venv (243, sendo 173 do tema), cobertura 88% (860 testes passam), camadas e ciclos por script `ast`; nenhum código mudou | [x] |
| S41a | Altos da revisão corrigidos: CSV UTF-8 com acento no limite da amostra de 64 KiB (decoder incremental, A1); texto com `=` e URL acima de 2079 caracteres gravados como texto, local e Drive (A2); data nativa do Excel (`aaaa-mm-dd 00:00:00`) ordena, hora digitada segue recusada (A3, adendo no ADR 0038); falso CNJ com números soltos: separador até 3 caracteres e, só com espaços, separação em todos os blocos (A4); Plugins faz só o disco na thread e atualiza lista e Início no loop (E1-1). `ajuda.html` e CHANGELOG atualizados | Cada achado com teste visto falhando antes da correção: 1 em `test_core.py` (A1, acento lido como `Ã£`), 2 (A2, célula com tipo fórmula e URL descartada com aviso do xlsxwriter, local e `dump_workbook`), 3 em `test_sort.py` (A3, data nativa pelo `prepare_workbook` sem converter), 3 em `test_cnj.py` (A4, os três falsos CNJ do relatório) e 1 em `test_plugins_ui.py` (E1-1, `on_change` na thread `asyncio_0`); `PROCESSOS.pdf` do spike S28 com a mesma saída antes e depois (117 achados, 60 únicos, 1 quase CNJ); `verificador`: 873 testes; `verificador-visual` no `--web` (spike S28): remover e reinstalar `vinculos.tar.xz` sem cartão duplicado e sem erro no console ou no log. Numa primeira rodada a tela ficou em “Conferindo o pacote...” sem instalar; não se repetiu nem com o código antigo nem com o novo (trecho não mudado), e o primeiro clique em Plugins às vezes não reage (já existia) | [x] |
| S41b | Médios de core, controllers, shared e plugins corrigidos: leitura com reparo só no CSV (xlsx e HTML repetiam a mesma leitura; adendo no ADR 0004) e atalho ASCII nos emojis (A5–A7); `-R$ 10,00` ordena como negativo (A8); coluna velha no Mesclar vira `ValueError` em PT-BR (A9); `pack` ignora `.venv`/`node_modules`, xz cortado ou com sobra é `archive_corrupt`, `check` confere o sidecar antes, `OSError` vira `output_unwritable`/`source_unreadable` sem pacote órfão, `min`/`max` só em `int` (B1, B2, B4–B6); Picker de desktop com prazo de 5 s por conexão (C1); PDF cancelado sem `[OK]` e sem falso “escaneado” (C2, C3); chaveiro trancado avisa no menu do Drive sem esconder nem apagar contas (C4, adendo no ADR 0030). Guia de plugins com os códigos, `ajuda.html` e CHANGELOG | Cada bug com teste visto falhando antes: A8 (2 casos), A9 (`KeyError: 'CPF'` reproduzido, suspeita confirmada), B1, B2 (varredura: 57 cortes do fim do xz e lixo no fim passavam; depois nenhum), B4, B5 (2), B6, C1 (pré-conexão travava o `wait`), C2/C3 (log antigo terminava em `[OK] Pronto para salvar`; `without_text` dava `True` com 0 páginas), C4 (3); A5–A7 sem mudar comportamento: 6 xlsx do spike S28, CSV cp1252, HTML e 2 quebrados com a mesma saída antes e depois; `verificador`: 899 testes, ruff e docs verdes, `pack`/`check` real num plugin com `.venv` do `uv venv` (só `lib/main.py` e `plugin.toml` no pacote) | [x] |
| S41c | Médios da UI corrigidos em 5 lotes: estado “ocupado” único no `ToolLayout` (executar, salvar e escolher pasta bloqueiam Executar e a troca de arquivo) e o Cancelar da pasta do Drive volta a “pronto para salvar”, sessão ocupada avisa, raiz só na recusa (D1–D3, adendo no ADR 0018); painel parado não diz “Pronto” com formato recusado, `InputError`/`WorkbookReadError` em `core/errors.py` e `ValueError` interno como falha inesperada, handler sem resultado vira erro, rotina única de troca de entradas e abas guardadas por caminho (D0, D4–D6, D8, adendo no ADR 0007); paleta clara sem hex repetido, log final pelo loop, log em lista com as últimas 200 linhas, clipboard do Flet com aviso (sem `pyperclip`), saída antiga zerada ao executar (E2-1, E2-3–E2-6); gravação parcial no Drive mostrada, topo com o motivo do Drive ocupado, perfil gravado antes de fechar o diálogo (E2-7, E2-9, E2-10); Plugins uma ação por vez, Mesclar com cache e leitura em thread, `reconcile_groups` e tela cheia atualizada, log do CNJ na ordem (E1-2, E1-7–E1-9, E1-11). `ui.md`, `architecture.md`, code tour, `ajuda.html` e CHANGELOG | Cada bug com teste visto falhando antes, em `test_layout_busy.py`, `test_layout_inputs.py`, `test_result_panel_s41c.py`, `test_plugins_busy.py`, `test_merge*.py`, `test_cnj_pdf.py`, `test_drive_write.py` e `test_top_menu.py`; as 6 suspeitas confirmadas (D3 Executar agendava outra execução durante a gravação, D5 painel preso em `running`, D8 abas de A zeradas, E1-2 duas tarefas no clique duplo, E1-9 tela cheia sem update, E2-3 `set_log` na thread de trabalho), D6 e E1-11 também; `verificador`: 936 testes, ruff e docs verdes a cada lote; `verificador-visual` no `--web` (spike S28) nos dois temas: Mesclar (abas a mais sem zerar, arraste na tela cheia refletido e mantido), Tratar texto (salvar em `output/`, reexecutar esconde caminho e Abrir pasta), CNJ com `PROCESSOS.pdf`, remover e reinstalar `vinculos` sem duplicata, console limpo. No painel do navegador o Copiar log avisou “Não foi possível copiar.” (aviso certo, cópia não comprovada); desabilitar durante gravação rápida não deu para capturar (coberto pelos testes) | [x] |
| S41d | Fonte única para regras duplicadas | — | [ ] |
| S41e | Dividir `tool_layout.py` e `result_panel.py` | — | [ ] |
| S41f | Dividir `manifest.py`, `package.py` e `pages/plugins.py` | — | [ ] |
| S41g | Tipos e camadas no CI | — | [ ] |
| S42 | OCR de PDF escaneado ou imagem para planilha | — | [ ] |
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

#### 10. Revisão completa do código → S41, S41a–S41g

Relatório pronto (S41): [`code-review-s41.md`](../reference/code-review-s41.md).
Os achados viraram sete sessões de correção, aprovadas pelo dono em 2026-12-07
e feitas nesta ordem antes da S42: S41a altos (M), S41b médios de core e
serviços (M), S41c médios da UI (G), S41d fonte única (M), S41e divisão do
`tool_layout`/`result_panel` (G), S41f divisão do contrato de plugins (M) e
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

#### 11. OCR: PDF escaneado ou imagem para planilha → S42

Ferramenta nova: recebe PDF escaneado ou imagem, sem texto selecionável,
reconhece o texto por OCR e gera `.xlsx` ou `.csv`. O motor de OCR, o peso dele
no instalador e o formato da saída se decidem na sessão. Para aceitar PDF do
Drive, a ferramenta passa `(*SPREADSHEET_MIMES, PDF_MIME)` em `mimetypes` até
`DriveSession.open_from_drive` (o catálogo já tem `PDF_MIME`, S24); imagem pede
MIME novo no catálogo de `shared/drive.py`.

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
| Layout de página em janela < 600 px: colunas das ferramentas (Entrada/Opções × Resultado) empilhadas e cabeçalho de Plugins com os botões abaixo do título (visto na S38, `--web` a 375 px: texto quebra letra a letra) | baixo | médio | S38 |
| Alinhar detalhes visuais finos. Exemplo visto pelo dono (2026-12-07): o círculo de hover do botão de configurações (engrenagem do menu do topo, `ui/components/top_menu.py`) não fica centrado no ícone. Na sessão, varrer os outros botões de ícone atrás do mesmo tipo de desalinhamento | baixo | baixo | — |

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

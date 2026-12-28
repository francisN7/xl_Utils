# Interface

**O que responde:** layout, navegação, componentes e tema. **O que não
responde:** regras de negócio (ver `architecture.md`) nem o porquê (ver
`../adr/0003-ui-sidebar-e-inicio.md`).

## Layout

Sidebar de 260 px + área de conteúdo. Abaixo de 900 px de largura de página
(`sidebar.COMPACT_BREAKPOINT`, ouvida por `page.on_resize` em `app.py`), ela
vira um trilho só de ícones de 72 px: rótulos somem, cada item mostra o nome no
tooltip, o tema vira `IconButton` e a versão fica só com a bolinha (tooltip
“Sobre o xl_Utils”). A troca é automática, sem botão nem preferência, e só
redesenha quando o modo muda; as páginas não são refeitas. O desktop tem
`min_width` de 980 px, então o trilho aparece sobretudo no `--web`. Abaixo de
600 px (`theme.TOP_BAR_BREAKPOINT`) o conteúdo desce 56 px e o menu do topo
fica sozinho nessa faixa (sem mudar de pai), e os cabeçalhos que reservavam a
faixa à direita (criados com `theme.menu_band`) passam a usar a largura toda
(ADR 0037). Abaixo de 700 px as ferramentas empilham os dois lados, com uma
rolagem só, e o rodapé põe o resumo numa linha e os botões na largura toda.
Abaixo de 981 px os botões do topo de Plugins descem, lado a lado; abaixo de
801 px vão um por linha, e os cartões perdem o ícone e descem os botões. Abaixo
de 700 px a linha “Abas” fica compacta (`ui/responsive.py`). O nome do arquivo
anexado ocupa até duas linhas, com reticências e dica.

No Início e em Plugins, as telas que rolam inteiras, o menu do topo rola junto
com o conteúdo e não cobre cartões; mudar a janela ou a lista de plugins volta
a tela ao topo. Abaixo de 600 px ele fica parado na própria faixa, e a página
desenhada por um plugin rola sozinha, sem levá-lo.

A sidebar é um `Column` próprio, não
um `NavigationRail`: assim ícones, rótulos e o item ativo ficam alinhados de
forma consistente. Ela tem o logo, o item **Início** e as ferramentas
nativas, em ordem alfabética, seguidas dos plugins válidos, também por nome e
sem divisão (nome em uma linha, com reticências e dica). Essa lista rola
inteira e o rodapé fica parado. O rodapé tem, nesta ordem, **Plugins** (com o mesmo realce de
selecionado), o botão de tema e a versão do app (`xl_Utils 0.7.0`, com a
bolinha verde), que abre o **Sobre**. Os itens são identificados
pelo `id` da página (`registry.TOOLS` e `registry.FOOTER_PAGES`), não pela
posição. No
canto superior direito da área de conteúdo fica o painel de perfil do Google
Drive (avatar + nome) — fora da sidebar, para não competir com a navegação.

O logo da sidebar é `assets/icon.png` (36 px, cantos de 9 px), lido em bytes
para não depender do `assets_dir` do Flet; sem o arquivo, volta o quadrado roxo
com “x”. O ícone da janela (`page.window.icon`) é `assets/icon.ico` no Windows e
`assets/icon.png` nos demais. `ui/assets.py` resolve a pasta: raiz do repo no
dev e `sys._MEIPASS/assets` no exe (o build leva `assets/` com `--add-data`).
O conteúdo abre em uma das duas formas:

- **Início:** hub com cartões das ferramentas nativas e dos plugins: 2 por
  linha a partir de 768 px, 3 a partir de 992 px e 4 só de 1400 px em diante
  (`home.CARD_COLUMNS`; escolha do dono na galeria da S42f, contra “ícone em
  cima” e “lista em 2 colunas”, para o título não sair cortado).
- **Ferramenta:** cabeçalho + duas colunas (entrada/opções e resultado) + barra
  de ação fixa, separada do corpo por 16 px. As duas colunas rolam na vertical
  sem barra visível (empilhadas, a rolagem é uma só); os cartões recortam o conteúdo e nunca invadem a barra de
  ação.

```text
┌──────────┬────────────────────────────────────────────┐
│ Início   │  Título da ferramenta          [status]   │
│ Texto    ├───────────────────┬────────────────────────┤
│ CNJ      │ 1. Entrada        │ 3. Resultado           │
│ Recortar │    dropzone       │    status + caminho    │
│ Mesclar  │ 2. Opções         │    log + prévia        │
│          │                   │                        │
│          │                   │                        │
│          ├───────────────────┴────────────────────────┤
│ Plugins  │ [resumo]                    [Executar]     │
└──────────┴────────────────────────────────────────────┘
```

### Sobre

Diálogo compacto (`ui/components/about_dialog.py`, ADR 0033 para a licença)
aberto pela versão no rodapé: logo, `xl_Utils` e `Versão X.Y.Z`, e as linhas
Autor (francisN7), Tema (Dracula / Alucard), Licença (`GPL-3.0-or-later`, link
para o `LICENSE` no GitHub), Ajuda (**Como usar**, que abre `ajuda.html` no
site, ADR 0034) e Ambiente (Python da execução). Ações: **Fechar** e
**Abrir no GitHub**, que abre o repositório no navegador padrão. A largura
segue `page.width` (até 340 px). Os textos vêm de `shared/about.py`, e a versão
de `xl_utils.__version__`; o uv não aparece porque não vai no app instalado.
Escolhido na galeria da S26: a entrada pela linha de versão venceu o item
próprio, o painel de perfil e o clique no logo.

## Navegação e estado

- Trocar de ferramenta **mantém** o estado dela (arquivo, opções e resultado).
- Trocar o arquivo **reseta o resultado**; o valor das opções permanece.
- A página inicial é o hub; o item “Início” volta para ele.
- O avatar com o nome no canto superior direito abre o painel de perfis do
  Google Drive: entrar, selecionar outra conta, adicionar conta e sair. Ele não
  interfere na navegação das ferramentas.

## Plugins

A área **Plugins** lista os manifestos válidos e as pastas inválidas, instala um
`.tar.xz` pelo seletor nativo (com o sidecar ao lado) e remove com confirmação,
avisando que `data/` também é apagado. Uma ação por vez: do clique em
“Instalar” ou “Remover” no diálogo até o fim, o botão “Instalar plugin” e a
lista ficam desabilitados, e um segundo clique não dispara outra tarefa. “Abrir” mostra a página do plugin, com
o mesmo `ToolLayout` das nativas, montada de `[ui]` e `[[options]]`. Nenhuma opção usa
o `label` do Flet, que corta texto longo: na caixa de seleção (`bool`) o rótulo
é um `ft.Text` ao lado, que quebra linha e, clicado, alterna a caixa; em texto,
número e lista ele fica acima do campo. O valor lido continua o do próprio
controle.

Abaixo do texto do cabeçalho há um cartão com a versão da API de plugins e o botão
“Como criar um plugin”, que abre o guia no navegador; se não abrir, o aviso mostra
o endereço. Cada cartão, válido ou com erro, tem um disquete que copia `data/`
para `backups/` na pasta do app e mostra o caminho dentro do cartão; sem dados,
fica apagado. O cartão com erro também remove o plugin, e instalar por cima dele
só explica que não dá para atualizar e oferece salvar os dados.

Cada plugin válido também vira um cartão no Início (ADR 0036). Cartão e “Abrir”
levam à **mesma** página, montada uma vez e guardada pela `PluginsPage`: o
estado da tela é o mesmo pelos três caminhos (cartão, “Abrir” e sidebar). Nessa
página só o item do plugin fica destacado, e o “← Voltar” do topo volta para
onde se veio (Início ou Plugins; aberto pela sidebar, sempre o Início). A área Plugins é sempre a lista: clicar em **Plugins** na sidebar
nunca deixa uma ferramenta à vista. Instalar, reinstalar e remover refazem os
cartões na hora e descartam a página guardada daquele plugin.

Com `[ui] page`, o plugin desenha o corpo da própria página (`plugin_page`,
ADR 0044), e o `lib/` é importado quando ela fica à vista.

O `lib/` do plugin **não** é importado ao abrir o app, listar, navegar ou montar
a página: o import acontece no primeiro Executar e fica em cache até instalar ou
remover. Abrir a ferramenta também não lê planilha; a leitura começa no clique.

## Componentes

| Componente | Responsabilidade |
|---|---|
| `sidebar` | Logo, Início, ferramentas nativas, plugins instalados e Plugins no rodapé, com item ativo destacado. |
| `plugin_step` · `plugin_free_area` | Pergunta de um plugin como passo da página (ADR 0043). Depois de “Continuar”, o passo fica até a próxima pergunta ou o fim, com o andamento após 0,3 s. Sair pela sidebar ou “Voltar” confirma; pergunta que chega com a página fora da vista espera, com ponto amarelo no canto do ícone do plugin. |
| `top_menu` | Painel de perfil no canto superior direito: conta selecionada, outras contas, adicionar e sair. |
| `file_input` | Dropzone clicável + seletor nativo, lista de arquivos, remover e resetar. |
| `sheet_selector` | Chips por aba, “Todas”/“Limpar” e contador “N de M”. |
| `OptionsPanel` (em `tool_layout`) | Controles específicos; aparece só quando há opção editável e guarda o valor no `ToolState`. |
| `result_panel` | Status, caminho de saída, abrir pasta, log e prévia; compõe `result_status` (ícone, status e progresso), `result_actions` (salvar, caminho, abrir pasta ou Drive) e `result_log` (log, copiar log e diagnóstico). |
| `plugin_cards` | Cartões de plugin válido e inválido, lista vazia e diálogos de instalar e remover; só constroem controles, quem monta (`PluginsPage`) passa os callbacks e chama `update()`. |
| `preview_table` | Primeiras linhas do resultado, somente leitura. |
| `tool_layout` | Cabeçalho, cartões, barra de ação e a área de tela cheia (`overlay_host`); aceita entradas rotuladas no lugar da lista única. O comportamento fica nos controladores `tool_inputs`, `tool_run`, `tool_save` e `tool_drive_save`, com o estado ocupado em `tool_busy`. |
| `account_label` | Nome de exibição, e-mail curto e avatar (foto ou iniciais) de uma conta. |
| `account_settings` | Diálogo “Configurar conta”: foto e apelido. |
| `client_import` | Seletor do JSON do cliente OAuth no primeiro login. |

### Entrada de arquivos

O Flet 1.1 não expõe arrastar e soltar arquivos do sistema operacional. O
dropzone é uma área clicável que abre o `FilePicker` nativo; o texto "clique
para selecionar" substitui a promessa de drop. As ferramentas em lote aceitam
vários arquivos: depois do primeiro, o dropzone vira “Adicionar outro arquivo” e
a lista permite remover cada um. Um plugin pode declarar entradas rotuladas
(`[ui].inputs` no manifesto): uma planilha em cada rótulo, sem lista acumulada,
com os chips de abas abaixo dos rótulos (cada grupo leva o rótulo antes do nome
do arquivo). Plugin com `first_sheet_only` não mostra chips: usa só a primeira
aba de cada arquivo (ADR 0035).

Com uma conta do Drive conectada, um botão quadrado com o ícone do Drive aparece
à direita da dropzone, na mesma linha e sem texto. Uma conta abre o Picker
direto; duas ou mais abrem um diálogo para escolher qual. O arquivo escolhido é
baixado para o cache local com o nome real e entra na lista como qualquer
arquivo do computador.

Arquivo local continua sempre no seletor nativo do sistema operacional. No
Drive, com API key configurada, o app usa o Picker JavaScript no navegador com o
token do login (ADR 0026): consentimento só no login, abrindo no Meu Drive com
pastas e só planilhas (`.xlsx`, `.xlsm`, `.xls`, `.csv` e Planilha Google). Sem
API key, usa o Picker de desktop, que pede consentimento a cada escolha.
Enquanto a escolha está no navegador, o botão do Drive vira **×** (vermelho) e a
dica diz para escolher ou cancelar; fechar a aba também cancela, e cancelar não
é erro. Um item fora dos tipos aceitos é recusado com aviso antes de baixar.

Cada arquivo da lista mostra o tamanho e, quando o conteúdo diverge da
extensão, uma linha discreta com o tipo real (ex.: `conteúdo: .xlsx · nome:
.xls`). Se nem o conteúdo nem a extensão apontarem para um formato suportado, a
linha fica vermelha com “Não foi possível identificar o formato”; a execução é
bloqueada antes da leitura e o motivo vai para o log e o diagnóstico. No caso
comum, nada além do nome e do tamanho aparece.

Texto e CNJ não têm opções editáveis: o card “2. Opções” não aparece e o
comportamento fixo fica em uma frase no card “1. Entrada” (remoção de emojis e
quebras preservadas; padronização e deduplicação de CNJ). O CNJ aceita PDF:
a dropzone cita `.pdf`, o PDF ganha um chip só (`PDF`) no seletor de abas, o
painel mostra “página i de N” durante a leitura e o resumo soma “N página(s)
sem texto” e “N quase CNJ para revisar (aba REVISAR)”; PDF sem texto em
nenhuma página mostra o aviso “PDF sem texto selecionável”. Recorte e merge
mantêm o card, respectivamente com o campo de linhas e o quadro de colunas; sem
opções, o resultado passa a ser o cartão “2. Resultado”.

No recorte, abaixo do modo, a caixa **“Ordenar antes de recortar”** abre o menu
**Aba** (`arquivo · aba` com vários arquivos), três prioridades (coluna; tipo e
sentido lado a lado, que quebram linha se faltar largura) e **“Copiar para as
outras abas”**, que repete a ordem pelo nome da coluna e diz onde faltou alguma.
A 2ª e a 3ª começam em “(nenhuma)”; cada aba guarda a sua ordem ao trocar no
menu. As colunas vêm das abas marcadas e se atualizam com a seleção. Quando
algo fica no fim, o resumo do resultado ganha “· N vazio(s) e M não
convertido(s) no fim” (ADR 0038).

### Seleção de abas

Abaixo da lista de arquivos, o card “1. Entrada” mostra chips com o nome de cada
aba. No lote, o padrão marca todas as abas de todos os arquivos; no merge, a
primeira de cada um. “Todas” e “Limpar” mudam tudo de uma vez e o contador
mostra “N de M”. Os chips quebram linha (`Row(wrap=True)`) e a seleção é
guardada por arquivo no `ToolState`. Se a listagem falhar, o seletor mostra o
erro do arquivo e a execução reporta a falha de leitura; sem nenhuma aba
marcada, a ferramenta não executa e pede uma seleção. Enquanto as abas são
lidas, aparece um spinner e o botão Executar fica desabilitado.

### Mesclagem

O merge usa a mesma seleção de abas, com a primeira aba de cada arquivo marcada
por padrão quando há vários. Em “2. Opções”, a seção **“Alinhamento de colunas”**
mostra um quadro de colunas de saída. Cada chip representa uma coluna de uma
aba e exibe `arquivo · aba`; arrastar um chip para outra coluna junta as duas
no mesmo destino, e arrastar para antes de outro chip muda a ordem. O **primeiro
chip de cada coluna define o cabeçalho** e recebe o ícone de alfinete.

Os botões “+ esq.” e “+ dir.” criam uma coluna vazia ao lado; “Nova coluna”
acrescenta uma no fim. Uma coluna vazia só aparece como área de destino e é
ignorada na execução. Colunas com o mesmo nome já nascem juntas; para separar
uma correspondência automática, crie uma coluna vazia e arraste um dos chips
para ela. Cada aba pode contribuir com no máximo uma coluna por saída. Trocar
os arquivos refaz o quadro; marcar ou desmarcar abas mantém o alinhamento
manual: o que sumiu sai e a coluna nova entra no grupo de mesmo nome (ou num
grupo novo no fim). As colunas são lidas fora da UI thread (“Lendo as
colunas...”) e guardadas por seleção, sem reler a cada clique. O estado vive
em `ToolState.options`.

O ícone de tela cheia ao lado do título abre o quadro sobre o conteúdo inteiro
da página. Os cards mantêm a largura fixa e a sobra vira espaçamento entre eles;
nada é esticado. “CONFIRMAR” aparece no canto inferior direito e, como o mesmo
ícone, restaura o cartão sem refazer os grupos: seleção e ordem continuam
válidas. O restante da página fica atrás da área maximizada e não recebe cliques.

A saída `Merge.xlsx` mostra `ORIGEM` (arquivo sem extensão e aba) e
`LINHA_ORIGEM` (posição da linha no resultado, com zeros à esquerda) como
primeiras colunas.

## Início

O hub mostra um cartão por ferramenta nativa e, depois delas, um por plugin
válido, em ordem de nome (a área Plugins fica só no rodapé da sidebar; plugin
inválido não ganha cartão). O ícone do plugin vem de `[ui] icon` (API 2.2),
com `extension` quando falta ou é desconhecido. Todos têm 200 px de altura: até quatro por
linha no desktop, dois no médio e um no mobile. Cada cartão tem ícone, nome,
descrição e o atalho “Abrir ferramenta”. O nome quebra a linha entre palavras,
em até duas (`TITLE_MAX_LINES`), com o ícone e a seta centrados ao lado; os
nomes nativos cabem nelas em qualquer largura, e só um nome de plugin longo
demais ganha `…`, com o nome inteiro no tooltip. A descrição ocupa o espaço
entre o nome e o atalho, em até quatro linhas (`DESCRIPTION_MAX_LINES`), com
`…` só quando o texto não cabe, e mostra o texto completo no tooltip. Os dois
limites são fixos porque o Flutter só põe `…` com `max_lines`; em 200 px eles
cabem juntos sem linha cortada ao meio. A caixa da descrição e o cartão recortam o conteúdo, então o atalho
permanece dentro da área mesmo com nome longo ou largura estreita. Novas ferramentas entram da esquerda para a direita; a próxima
linha também começa à esquerda. A ordem das nativas é alfabética (ADR 0040); no desktop, a quinta fica na segunda linha.

O título e o subtítulo reservam à direita a faixa do menu do topo
(`theme.TOP_MENU_RESERVE`), como os cabeçalhos das ferramentas e da área
Plugins: em janela estreita o título quebra a linha em vez de passar sob
“Entrar com Google” ou o nome da conta. A grade de cartões fica fora da
reserva e usa a largura toda.

## Drive

O canto superior direito mostra a conta selecionada: avatar (a foto escolhida
ou as iniciais) e o apelido (sem apelido, o nome; sem nome, o e-mail curto). O
clique abre o painel de perfis
(`ui/components/top_menu.py`, estado em `ui/drive.py`). Não existe cartão do
Drive no hub: entrar é uma ação do painel, como em qualquer app com “Entrar com
Google”.

- **Sem conta:** o topo e o painel mostram **Entrar com Google**. Se o cliente
  OAuth ainda não estiver configurado, o primeiro clique pede o JSON baixado do
  Google Cloud Console, uma única vez; feito isso, o navegador abre.
- **Com uma ou mais contas:** o painel abre com a conta selecionada (avatar,
  nome e e-mail). As demais ficam em **Outras contas**, uma lista retrátil que
  começa fechada; clicar numa delas a seleciona. **Adicionar conta** e **Sair**
  ficam fixos embaixo. Sair remove só a selecionada e seleciona a primeira que
  sobrar (ordem de e-mail); as outras contas e os arquivos já abertos ficam.
  E-mails longos aparecem truncados com `…`; o valor completo fica no tooltip,
  que surge depois de 3 s de hover.
- **Engrenagem:** no canto do cabeçalho do painel, centrada na altura dele
  (botão redondo de 36 px, ADR 0031), abre o diálogo
  **Configurar conta** da conta selecionada (`ui/components/account_settings.py`).
  Nele há a prévia do avatar, **Escolher foto** (PNG, JPEG ou WebP até 10 MB),
  **Remover foto** e o **Apelido** (até 16 caracteres; vazio usa o nome do
  Google). A foto é recortada no quadrado central, reduzida a 256 px e copiada
  para `drive/profiles/`; o arquivo original não é tocado. Nada grava até
  **Salvar**; **Cancelar** descarta. Foto inválida vira aviso em vermelho no
  próprio diálogo. Sair apaga a foto e o apelido da conta (ADR 0031).
- **Abrir do Drive:** o botão ao lado da dropzone abre direto na conta
  selecionada, sem perguntar; o tooltip diz qual é, pelo apelido.
- **Sessão ocupada:** o topo e o painel dizem o que está em curso
  (“Conectando ao Google…”, “Abrindo do Drive…”, “Escolhendo a pasta no
  Drive…” ou “Salvando no Drive…”). Se o
  usuário negar o acesso ou o navegador não responder em três minutos, a
  mensagem aparece no topo do painel e nada fica travado.

O token nunca aparece na tela, no log ou no diagnóstico; os detalhes ficam no
ADR 0018.

Com uma planilha aberta do Drive, o painel de resultado troca **Salvar em
output/** por **Salvar no Drive**. A gravação usa sempre a conta que abriu o
arquivo, mesmo com outra selecionada; o tooltip do botão diz qual. Se essa conta
saiu do app, o botão fica desabilitado e pede para entrar de novo com ela. A
primeira gravação pede a pasta no Picker e lembra a concessão por conta; as
seguintes gravam direto. Enquanto a pasta é escolhida no navegador, o
**Cancelar** do topo desiste da escolha: nada é gravado e o painel volta a
“Pronto para salvar”. Recusar a pasta no Picker (ou “Salvar na raiz”) manda
o resultado para a raiz do Meu Drive, com aviso; com o Drive ocupado, o
painel avisa e não grava (ADR 0018). Executar, salvar e escolher a pasta
bloqueiam o Executar e a troca de arquivo até acabar. O sucesso mostra o nome,
a pasta e o botão **Abrir no Drive**. Se a gravação parar no meio de várias
partes, o painel mostra “Salvo em parte no Drive” com o que já foi gravado, e
o log lista cada arquivo.

No diálogo da conta, **Salvar** grava apelido e foto antes de fechar; se a
gravação falhar, o diálogo fica aberto com o erro.

## Resultado e prévia

A prévia fica **sempre visível** no painel de resultado. Depois de executar, o
painel entra em **“Pronto para salvar”**: a prévia aparece, mas nenhum arquivo
é criado.

- No **Converter PDF para XLSX**, o resultado mostra quatro números em
  destaque (linhas, páginas, por OCR e sem conteúdo; sempre os quatro, somados
  no lote) enquanto dá para salvar (`result_stats.py`, ADR 0040).
- **Salvar** abre o seletor nativo: `save_file` para uma saída, com o nome
  sugerido editável, ou `get_directory_path` para várias saídas. Com uma
  saída, o caminho escolhido é gravado como está, substituindo o arquivo (o
  diálogo já confirmou; no desktop o Flet cria o arquivo vazio ao confirmar);
  o vazio que não recebe o livro (partes, nome sem `.xlsx`) é apagado.
- **Salvar em output/** grava no `output/` de cada origem, sem diálogo; o merge
  usa a pasta da primeira origem. Ali e nas várias saídas numa pasta nada é
  sobrescrito: nome ocupado ganha `_001`, `_002`...
- Quando a entrada veio do Drive, **Salvar em output/** dá lugar a **Salvar no
  Drive**: a primeira gravação pede a pasta no Picker, a concessão fica
  lembrada por conta e recusar cai na raiz do Meu Drive. Nome ocupado ganha
  `_001`, `_002`... e o sucesso mostra “Abrir no Drive”.
- Aba com mais de 1.000.000 de linhas (o Excel aceita até 1.048.576) faz o
  resultado sair em vários arquivos, `_parte1`, `_parte2`…, cada um com o
  cabeçalho e até 1.000.000 de linhas; vale para `output/`, Salvar e Drive
  (`core/save.py`, `ROW_LIMIT`).
- Cancelar o seletor mantém a prévia e os botões; nada é gravado.
- Nomes existentes ganham sufixo; o log registra o caminho real como
  `Salvo: <caminho>`.
- Após salvar, o caminho real aparece, “Abrir pasta” é liberado e os botões de
  salvar somem. Falha de escrita mostra o erro e mantém a prévia.

A prévia mostra:

- primeiras 15 linhas e todas as colunas (o arquivo gravado tem todas);
- cada célula e cabeçalho com até 260 px: texto mais longo termina em `…` e
  mostra o valor inteiro no tooltip (com quebra de linha, só a 1ª linha aparece);
- rolagem vertical com barra oculta e horizontal com barra só quando precisa;
- vista fixa de 240 px, com o log limitado a 160 px para não espremer a prévia;
- botão **Expandir** (`FULLSCREEN`) ao lado de “Prévia”, só com resultado: a
  mesma tabela abre em tela cheia sobre a página, com o seletor de aba e
  **Restaurar** (`FULLSCREEN_EXIT`); a aba escolhida vale nos dois modos e
  limpar a prévia fecha a tela cheia. A tela cheia usa um `OverlayHost` próprio
  no `ToolLayout` (o das opções guarda o quadro do Mesclar); sem Esc;
- “Copiar log” copia todos os eventos; “Copiar diagnóstico” copia versões,
  arquivos, abas, opções, resultado e, quando houver, tipo, mensagem, causa e
  traceback. Os dois usam o clipboard do Flet (desktop e `--web`) e avisam
  ao lado “copiado” (verde) ou “Não foi possível copiar.” (vermelho);
- o log na tela mostra só as últimas 200 linhas, com uma linha que conta as
  anteriores (elas seguem no “Copiar log”);
- cabeçalho da tabela com fundo próprio, acompanhando a rolagem;
- valores vazios aparecem como célula vazia, não como `nan`;
- a planilha original nunca é alterada.

## Temas (escuro e claro)

O app abre no tema salvo em `%LOCALAPPDATA%/xl_utils/settings.json` (fallback
`~/.xl_utils/settings.json`), chave `theme` com `dark` ou `light`. Arquivo
ausente, inválido ou com valor desconhecido abre no escuro. A preferência é
gravada na sidebar e aplicada na hora, sem perder o estado da ferramenta.

O tema claro é a variante Alucard do Dracula: fundo creme quente, sem branco
puro, com os mesmos matizes de roxo, rosa, verde, amarelo, ciano e laranja
escurecidos para manter o contraste AA.

| Token | Escuro | Claro | Uso |
|---|---|---|---|
| Fundo | `#282A36` | `#F2EEE1` | fundo do app |
| Fundo profundo | `#21222C` | `#E9E4D4` | sidebar, barras |
| Superfície | `#343746` | `#FBF7E9` | cartões |
| Borda | `#44475A` | `#D7D0BC` | divisores e contornos |
| Texto | `#F8F8F2` | `#1F1F1F` | texto principal |
| Muted | `#6272A4` | `#6C664B` | texto secundário |
| Texto secundário legível | `#95A4D4` | `#6C664A` | texto apagado da tela de Plugins e descrição das ferramentas |
| Texto sutil | `#C9CBDC` | `#4B4636` | itens inativos e log |
| Texto de chip | `#B8BCD0` | `#4B4636` | chips e títulos de cartão |
| Primária | `#BD93F9` | `#644AC9` | botão e seleção |
| Destaque | `#FF79C6` | `#A3144D` | realces |
| Sucesso | `#50FA7B` | `#14710A` | conclusão |
| Aviso | `#FFB86C` | `#A34D14` | atenção na entrada |
| Andamento | `#F1FA8C` | `#75600F` | execução e aviso de reabertura |
| Erro | `#FF5555` | `#B02A1C` | falha: ícones, bordas e texto sobre o fundo |
| Texto de erro | `#FF7B7B` | `#A8281B` | texto de falha sobre cartão, painel e diálogo |
| Info | `#8BE9FD` | `#036A96` | links e caminhos |
| Fundo de sucesso | `#22342A` | `#E6F2DB` | etiqueta “Pronto” e “Salvo” |
| Borda de sucesso | `#2C4A38` | `#A9C79A` | contorno da etiqueta verde |
| Fundo de erro | `#3A2428` | `#F8E3DD` | bloco de erro |
| Fundo de info | `#1F3438` | `#E1EEF2` | bloco informativo |
| Seleção | `#2D2A47` | `#E7E1F5` | chip de aba selecionado |
| Fundo do ícone | `#332B45` | `#ECE6F8` | ícone do cartão do hub |

No Flet: `page.theme_mode` recebe `DARK` ou `LIGHT`; `page.theme` usa a paleta
clara e `page.dark_theme` a escura. Os componentes leem `theme.X` no momento em
que montam o controle, nunca a constante importada direto. Ao alternar,
`theme.apply(mode)` troca os tokens e `theme.restyle` recolore a árvore já
montada, sem reconstruir páginas nem perder `ToolState`. Controles são mutados
no lugar; bordas e estilos (`Border`, `BorderSide`, `TextStyle`, `ButtonStyle`,
`Gradient`) são recriados inteiros. Mutar um `BorderSide` ao vivo fazia o Flet
mandar um patch parcial e o `border_radius` do `Container` sumia.

A tipografia usa a escala de `ui/theme.py`: mínimo de **12 px** (`FONT_XS`) para
dicas, contadores, log e células; 13 px (`FONT_SM`) para corpo e rótulos; 15 px
(`FONT_MD`) para nomes de ferramenta; 24/26 px para títulos. Texto nunca fica
abaixo de `FONT_XS`.

## Estados

| Estado | O que mostra |
|---|---|
| Vazio | Dropzone e botão desabilitado. |
| Etiqueta do cabeçalho | Resume a situação com ícone e texto: nada sem os arquivos obrigatórios; Pronto, Lendo, Executando, Cancelando, Cancelado, Falhou, Atenção (aviso ou formato não identificado), Falta salvar, Salvando, Salvo, Falha ao salvar e Com erro (plugin quebrado). Cores e ícones no [ADR 0003](../adr/0003-ui-sidebar-e-inicio.md). |
| Selecionado | Arquivos, opções (quando existirem) e botão habilitado; o painel diz “Pronto para executar.” (com entrada rotulada faltando, segue pedindo arquivo). |
| Lendo abas | Spinner “Lendo as abas...” (com vários arquivos, “Lendo as abas (2 de 4)...”, por arquivo) e Executar desabilitado; um clique que chegue antes leva o mesmo aviso ao painel, que volta a “Pronto para executar.” (ou ao pedido de arquivo) quando a leitura termina. |
| Formato desconhecido | Linha vermelha na entrada; Executar mostra “Não foi possível identificar o formato”. |
| Sem abas | Aviso “Selecione ao menos uma aba” e nenhuma execução. |
| Executando | Status amarelo, barra indeterminada e log de etapas crescendo. |
| Sucesso | Status verde, caminho, “Abrir pasta” e prévia; o detalhe diz onde gravou: “no destino escolhido” (diálogo) ou “em output/”. |
| Erro | Status vermelho, título tipado, mensagem original e diagnóstico copiável. |

## Acessibilidade

- Contraste mínimo AA para o texto principal nos dois temas; a paleta clara
  também passa AA nos textos secundários, chips e cores de status.
- Navegação por teclado no seletor e na barra de ação.
- Nunca usar cor como único sinal de status: sempre ícone + texto.

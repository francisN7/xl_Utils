# Changelog

Formato baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/).
Uma entrada por **versão**; o detalhe por sessão está no roadmap numerado e as
decisões nos ADRs.

## Não lançado

### Fixed

- No Início e em Plugins, o botão da conta rola junto com a página em vez de
  cobrir os cartões.
- Descrição das ferramentas e textos de erro mais legíveis.
- A caixa do log ocupa a largura do painel de resultado.
- Em janela estreita, nome de arquivo longo fica em até duas linhas, a linha
  “Abas” não quebra e os botões do topo de Plugins não espremem o texto.

## v0.7.0 — 2026-12-26

A v0.6.1 não teve release: esta versão também traz o que está na seção dela.

### Fixed

- Em plugin com todos os anexos opcionais, remover os arquivos volta a tela
  para a espera, com o **Executar** desligado.
- A etiqueta no topo das ferramentas e plugins acompanha a execução, a
  gravação, a falha e o cancelamento, em vez de dizer “Pronto” o tempo todo;
  sem arquivo anexado ela não aparece.
- A confirmação para voltar um plugin a uma versão mais antiga diz o nome dele.
- Erro num botão ou campo de plugin não troca mais o app por uma tela de erro
  nem mostra a mensagem, que podia ter conteúdo da planilha; aparece só o tipo, e
  o que já foi calculado continua disponível.
- Plugin instalado que está com erro pode ser substituído por **Instalar
  plugin**, mantendo os dados, sem apagar a pasta à mão.
- Em janela estreita no navegador, ferramentas e Plugins se arrumam em uma
  coluna, sem texto quebrando letra a letra.
- No tema escuro, o texto apagado da tela de Plugins (ajuda, identificador,
  versão, caminho e avisos) agora se lê.
- No menu da conta, o destaque da engrenagem fica centrado no ícone.
- Plugin com várias telas não pisca mais ao **Continuar**: a tela fica até a
  próxima pergunta ou o fim e, se demorar, mostra o andamento.
- Nas ferramentas de PDF e imagem, a área de escolha não fala mais em
  “planilha” depois de remover o arquivo, nem ao oferecer a troca.
- Trocar os arquivos mais de uma vez enquanto as abas ainda são lidas não perde
  mais as abas marcadas no arquivo que continua na lista.
- Opção numérica de plugin com mínimo negativo aceita o sinal de menos.
- No desktop, o seletor de arquivo do **Converter PDF para XLSX** pede PDF ou
  imagem, em vez de “Selecione a planilha”.
- No **Converter PDF para XLSX**, imagem corrompida ou cortada gera aviso em
  português, só com o nome do arquivo.
- Com a página rolada, o texto dos cartões não se mistura mais com o botão
  **Entrar com Google** (ou a conta) no canto superior.
- Em janela estreita, o aviso de cópia do log não empurra mais o ícone de
  **copiar** para fora do cartão.
- O **ícone do status** do resultado muda junto com o estado (antes ficava
  sempre o “i”).
- No modo navegador (`--web`), trocar o tema numa aba não mistura mais as cores
  ao navegar em outra.

## v0.6.1 — 2026-12-23 (sem release)

### Added

- Plugins podem declarar a **API 3**; os da API 2 seguem funcionando.
- Um plugin da API 3 pode **desenhar a própria página**, com os anexos, o
  Executar e o resultado do app. Se a página dele falhar, o app avisa e segue
  de pé.
- A tela de um plugin no meio da execução pode pedir **área larga**.

### Removed

- Saíram as **três telas prontas** de plugin (formulário, revisão em tabela e
  grupos). Um plugin que dependia delas, como o Deduplicar clientes 1.1.0, para
  de funcionar até ser atualizado, e o app avisa.

## v0.6.0 — 2026-12-23

### Added

- Os **plugins instalados aparecem na barra lateral**, depois das ferramentas.
- Um plugin pode **perguntar no meio da execução**, com um formulário ou uma
  tela própria. Sair dessa tela pede confirmação, e um ponto amarelo na barra
  avisa que há pergunta esperando.
- Um plugin pode pedir a **revisão de uma tabela** antes de gravar: busca,
  filtros com contagem, edição na própria linha e mudança de várias linhas de
  uma vez, em páginas de 50.
- Um plugin pode pedir a **confirmação de repetidos**: cada grupo abre com as
  suas linhas, dá para tirar uma do grupo e escolher o que mesclar, com busca,
  filtros e “Mesclar todos”.
- **Atualizar um plugin** sem perder os dados dele: instalar o pacote de um
  plugin que já existe mostra a versão instalada ao lado da nova antes de trocar.
- **Salvar os dados de um plugin:** o disquete do cartão guarda uma cópia na
  pasta do app e mostra o caminho.
- A página Plugins mostra a **versão da API** e um botão para o **guia de criar
  plugins**.
- Plugin com erro pode ser **removido pelo app**, e instalar por cima dele
  explica o que fazer em vez de mostrar um código.

## v0.5.0 — 2026-12-11

### Changed

- As ferramentas aparecem em **ordem alfabética** no Início e na sidebar.
- O **Início** mostra 3 cartões por linha (4 só em janela a partir de
  1400 px), e os nomes das ferramentas não saem mais cortados.
- O aviso do **Extrair CNJs** para PDF escaneado indica o **Converter PDF
  para XLSX**.
- Em janela com menos de 900 px de largura (sobretudo no navegador), a
  **sidebar** vira um trilho só de ícones (72 px), com o nome de cada item ao
  passar o mouse; o conteúdo ganha a largura liberada. Tema e Sobre seguem no
  rodapé do trilho. Abaixo de 600 px, o botão do Google (ou a conta) vai para
  uma faixa no alto, e os títulos usam a largura toda.
- A **prévia** do resultado mostra só as 15 primeiras linhas (antes, 100) e
  ganhou o botão **Expandir**, que abre a tabela em tela cheia, com
  **Restaurar** para voltar; a aba escolhida vale nos dois modos. O arquivo
  gravado continua com todas as linhas.
- A página de um plugin é a mesma pelo cartão do Início e pelo **Abrir** da
  área Plugins, com **← Voltar** para onde se veio; clicar em **Plugins** na
  sidebar sempre mostra a lista.
- O rodapé da sidebar ficou na ordem Plugins, tema e versão do app; o
  `uv · Python 3.15` saiu dele e o Python passou para o Sobre.
- Abrir uma planilha ou escolher a pasta no Drive não pede mais consentimento a
  cada vez: com API key e número do projeto em `drive_picker.json`, o app usa o
  Picker JavaScript no navegador com o token do login (ADR 0026). Sem eles,
  continua o Picker de desktop.
- O Picker do Drive mostra só pastas e planilhas (`.xlsx`, `.xlsm`, `.xls`,
  `.csv` e Planilha Google); um item de outro tipo é recusado antes de baixar.
- O texto sob a área de arquivo lista todos os formatos aceitos, agora com
  `.xlsm` e `.htm`. O log do **Mesclar** registra, para cada fonte, o arquivo
  e o tipo detectado na mesma ordem das outras ferramentas.

### Added

- **Converter PDF para XLSX:** transforma PDF (com texto, escaneado ou misto)
  ou imagem em planilha, com a tabela na aba `TABELA` e o que ficou fora dela na
  aba `TEXTO`. Mostra o progresso por página, permite cancelar e resume linhas,
  páginas, páginas lidas por OCR e sem conteúdo.
- O **Extrair CNJs** aceita **PDF** com texto selecionável (do computador ou
  do Drive). A lista ganha a coluna **PÁGINAS**, com onde cada número aparece;
  número com um bloco partido entre duas linhas também é achado. Número com um
  dígito faltando vai para a aba **REVISAR**, com a página. PDF escaneado (só
  imagem) mostra um aviso em vez de “nenhum CNJ”, e o resumo conta as páginas
  sem texto. PDF grande mostra a página em andamento e pode ser cancelado.

- **Recortar** pode ordenar cada aba antes de dividir: até 3 colunas, cada uma
  como texto, número ou data (dd/mm/aaaa ou mm/dd/aaaa), em ordem crescente ou
  decrescente, com botão para copiar a ordem para as outras abas. Vazios e
  valores que não se encaixam no tipo vão para o fim, com a contagem no
  resultado; as células são gravadas sem mudança (ADR 0038).
- Cada plugin instalado vira um **cartão no Início**, depois das ferramentas
  nativas, e abre direto a ferramenta; instalar ou remover atualiza os cartões
  na hora. O plugin pode escolher o ícone com `[ui] icon` (API `"2.2"`,
  ADR 0036).
- Plugins com entradas nomeadas mostram os **chips de abas**, como as
  ferramentas nativas: só as abas marcadas chegam ao plugin. Um plugin pode
  declarar `first_sheet_only` (API `"2.1"`) para ler só a primeira aba de cada
  arquivo, sem chips (ADR 0035).
- **Ajuda** de uso no site, aberta pelo Sobre (**Ajuda → Como usar**): uma
  página com o que vale para todas as ferramentas e uma seção para cada uma e
  para os plugins. A home e a privacidade do site também apontam para ela.
- **Sobre** o app: clique na versão no rodapé da sidebar para ver a versão, o
  autor, o tema, a licença e o Python, e abrir o repositório no GitHub.
- Licença **GPL-3.0-or-later** com exceção para plugins (`LICENSE` e
  `LICENSE-EXCEPTION`); o instalador e o AppImage levam os dois arquivos.
- O instalador e o AppImage já vêm com o cliente do Google embutido no build:
  **Entrar com Google** não pede mais o JSON do cliente, e o Picker JS funciona
  sem `drive_picker.json` local. Nada disso fica no repositório; o passo a
  passo das credenciais está em `docs/guide/credenciais-google.md`.
- Botão **×** no lugar do botão do Drive enquanto a escolha está no navegador, e
  o **Cancelar** do topo durante a escolha da pasta; fechar a aba também
  cancela.

### Fixed

- **CSV** grande em UTF-8 não sai mais com os acentos trocados (`são` →
  `sÃ£o`) quando um acento caía bem no limite da primeira amostra lida.
- Texto que começa com `=` (`=1+1`, `=== titulo ===`) é gravado como texto,
  não como fórmula, e link com mais de 2079 caracteres continua na célula, no
  arquivo local e no Drive.
- **Ordenar antes de recortar** por data passa a funcionar com a coluna que o
  Excel guarda como data (antes nenhuma linha convertia).
- **Extrair CNJs** não junta mais números soltos separados por espaço ou por
  várias quebras de linha num falso CNJ (`Conta 1234567 8920248260100`).
- Instalar e remover plugin atualiza a lista e o Início na thread da
  interface, evitando cartão duplicado.
- **Ordenar antes de recortar** por número lê `-R$ 10,00` como negativo, igual
  a `R$ -10,00` (antes ia para o fim como não convertido).
- **Mesclar** com uma coluna que sumiu do arquivo relido mostra “A coluna …
  não existe mais …; refaça o agrupamento.” em vez de um erro interno.
- **Extrair CNJs** com PDF cancelado não diz mais “Pronto para salvar” nem
  trata o PDF como escaneado quando nenhuma página chegou a ser lida.
- No Linux, com o chaveiro trancado, o menu do Drive avisa para destrancá-lo
  em vez de mostrar “sem contas”; nenhuma conta é apagada.
- O Picker do Drive de desktop não trava mais o Cancelar nem o prazo quando o
  navegador abre uma conexão sem usá-la.
- `xl-utils-plugin pack` ignora `.venv/` e `node_modules/` (antes recusava os
  links do venv), mostra erro em vez de traceback quando não consegue gravar e
  não deixa `.tar.xz` sem sidecar; o `check` confere o sidecar antes de abrir o
  pacote, e pacote com o fim do xz cortado ou com lixo depois é recusado.
- Enquanto o app executa, grava ou espera a pasta do Drive, **Executar** e a
  troca de arquivo ficam bloqueados; antes dava para começar outra execução no
  meio da gravação.
- O **Cancelar** durante a escolha da pasta no Drive não grava mais na raiz do
  Meu Drive: volta a “Pronto para salvar”. Com o Drive ocupado, o painel avisa
  em vez de gravar na raiz. Recusar a pasta no seletor do Drive continua
  gravando na raiz, com aviso.
- Se a gravação no Drive parar no meio de várias partes, o painel mostra
  “Salvo em parte no Drive” com o que já foi gravado.
- O menu do topo diz o que o Drive está fazendo (abrindo, escolhendo a pasta,
  salvando), não sempre “Conectando ao Google…”.
- **Copiar log** e **Copiar diagnóstico** funcionam no navegador e no Linux
  sem `xclip`, e avisam ao lado se copiaram ou não.
- Lote longo não deixa mais o log lento: a tela mostra as últimas 200 linhas e
  o **Copiar log** leva todas.
- Arquivo de formato não identificado não mostra mais “Pronto para
  executar.”; um erro interno não aparece mais como “Confira a seleção”; e uma
  ferramenta que termina sem resultado não fica em “Executando...”.
- Executar de novo esconde o caminho e o **Abrir pasta** da execução anterior.
- Em entradas com nome (como AGENDA e PROCESSOS), escolher o segundo arquivo
  não desmarca mais as abas escolhidas no primeiro.
- **Mesclar**: marcar mais uma aba não desfaz o alinhamento manual das
  colunas; as colunas são lidas sem travar a janela; e arrastar na tela cheia
  aparece na hora.
- **Extrair CNJs**: cancelar no meio do segundo PDF mantém o log na ordem dos
  arquivos.
- **Plugins**: clique duplo em Instalar ou Remover não dispara a ação duas
  vezes, e a lista fica travada enquanto uma ação está em curso.
- Ao gravar o apelido ou a foto da conta, se der erro, o diálogo fica aberto
  com a mensagem.
- No tema claro, trocar para o escuro não pinta mais os textos sutis com a cor
  dos chips.

- O aviso “Lendo as abas...” no painel de resultado não fica mais preso
  depois da leitura: volta a “Pronto para executar.”. Com vários arquivos, o
  aviso e o cartão **Abas** mostram o andamento (“Lendo as abas (2 de 4)...”).
- Na **prévia**, uma coluna de texto longo (ex.: `DESCRIÇÃO`) não estica mais
  a tabela: a célula para em 260 px e termina em `…`, com o texto inteiro ao
  passar o mouse. A planilha gravada não muda.
- O painel de resultado não pede mais “Selecione um arquivo” com a planilha já
  anexada: mostra “Pronto para executar.” quando todas as entradas estão lá.
  **Salvar em output/** diz “Arquivo gravado em output/.” em vez de falar em
  destino escolhido; o **Salvar** pelo diálogo continua dizendo.
- Nas **Opções** de um plugin, rótulos longos aparecem inteiros, quebrando
  linha, em vez de cortar na borda: na caixa de seleção, clicar no texto também
  marca e desmarca; em texto, número e lista, o rótulo fica acima do campo.
- O título do **Início** não fica mais sob o botão “Entrar com Google” (ou o
  nome da conta) no canto superior direito; o mesmo vale para o título de um
  plugin que não pôde ser lido.
- **Salvar** com o nome trocado no diálogo grava um só arquivo, com o nome
  escolhido: não sobra mais um `.xlsx` vazio ao lado de um `_001` com o
  conteúdo. Arquivo existente é substituído (o sistema já pergunta antes);
  **Salvar em output/** e várias saídas numa pasta continuam sem sobrescrever.
- Os cartões do **Início** quebram o nome em até duas linhas em vez de cortar
  com “…”, e a descrição usa o espaço do cartão, em até quatro linhas: as
  reticências só aparecem quando o texto não cabe mais.

## v0.4.0 — 2026-11-25

### Added

- Contrato de plugins no ADR 0023: manifesto `plugin.toml`, API
  `run(request)`, UI declarativa, permissões declarativas, versionamento e
  documentação do autor em `docs/plugins/`.
- Instalação segura de pacote `.tar.xz` em
  `%LOCALAPPDATA%\xl_utils\plugins\`: staging atômico, sidecar SHA-256,
  limites contra zip bomb, descoberta sem importar código e desinstalação.
- CLI `scripts/plugin_cli.py` com `pack`, `check`, `install`, `list` e
  `uninstall`, sem executar código do plugin.
- Área **Plugins** na navegação: lista válidos e inválidos, instala pelo
  seletor com confirmação de permissões, remove com aviso sobre `data/` e abre a
  ferramenta.
- Carregamento sob demanda: `shared/plugins/loader.py` importa `lib/` só no
  primeiro Executar, em pacote sintético, e reusa o módulo até instalar ou
  remover (ADR 0024). Abrir o app, listar ou montar a página não importa código.
- Página declarativa a partir de `[ui]`/`[[options]]`, com `text`, `int`, `bool`
  e `choice`, slots nomeados, log, progresso e cancelamento; o resultado vira
  prévia e `SaveItem`.
- CLI instalado como `xl-utils-plugin`; `scripts/plugin_cli.py` continua como
  atalho no repositório.
- Guia do autor: `docs/plugins/primeiro-plugin.md`, `empacotar-testar.md` e
  `exemplos/hello` + `exemplos/com-opcoes`, empacotados e executados no pytest.
- Versão Linux em AppImage x86_64 (glibc 2.39+, como Ubuntu 24.04), gerada por
  `scripts/build_linux.sh` com SHA-256; guia em `docs/guide/release-linux.md`.

### Changed

- **Foto e apelido da conta** (ADR 0031): a engrenagem no painel de perfis
  abre “Configurar conta”. Lá dá para escolher uma foto do disco (PNG, JPEG ou
  WebP, recortada no centro e reduzida a 256 px) e um apelido de até 16
  caracteres. A foto vai para o avatar (sem foto, as iniciais) e o apelido
  substitui o nome no topo, no painel e no tooltip de “Abrir do Drive”. Sair
  apaga os dois junto com a conta.
- **Login do Drive no Linux** (ADR 0030): fora do Windows o token da conta vai
  para o chaveiro do sistema (KWallet ou GNOME Keyring), em vez de o login
  falhar com “A proteção de tokens do Drive só existe no Windows.” O Windows
  continua com DPAPI e o build Windows não ganha dependência.
- **Painel de perfis do Drive** (ADR 0029): o hambúrguer do canto superior
  direito deu lugar ao avatar e ao nome da conta selecionada. O painel mostra a
  conta, as outras contas numa lista retrátil e, fixos embaixo, “Adicionar
  conta” e “Sair”. Sair remove só a selecionada e seleciona a próxima.
  “Abrir do Drive” abre direto na conta selecionada, sem perguntar.
  “Salvar no Drive” grava sempre na conta que abriu o arquivo e diz qual no
  tooltip; se ela saiu, o botão pede para entrar de novo com aquele e-mail.
- **API 2 dos plugins** (ADR 0028): `request.reader.read(path)` lê `.xlsx`,
  `.xls`, `.csv`, `.html` e arquivos abertos do Drive pelo mesmo pipeline das
  ferramentas nativas, só com as abas marcadas (`all_sheets=True` traz todas).
  Plugins com `api_version = 1` deixam de ser aceitos e aparecem como
  inválidos, com o motivo, na área Plugins e no `check`. Os exemplos foram para
  a versão 2.0.0.
- **Plugins** saiu do Início e da lista principal da sidebar: virou item fixo
  no rodapé, acima de `uv · Python 3.15`, e abre a mesma página.
- A sidebar mostra o ícone real do app (`assets/icon.png`) no lugar do
  quadrado “x”, e a janela usa o ícone do app (`.ico` no Windows, `.png` no
  Linux). O build leva `assets/` para o bundle e falha se o ícone faltar.
- `ToolLayout` carrega abas também nas entradas rotuladas e reavalia o botão
  Executar com `ready` ao terminar a leitura.

### Removed

- **Verificar Vínculos** saiu do app (ADR 0027): o Início e a sidebar ficam
  com quatro ferramentas. A vinculação volta como plugin privado depois da
  API 2 dos plugins.
- O `headers.json` empacotado e o override em
  `%LOCALAPPDATA%\xl_utils\headers.json`, que só serviam à vinculação.

### Fixed

- Resultado acima do limite do Excel (como um Merge de 1.240.948 linhas) não
  falha mais com “This sheet is too large!”: sai em vários arquivos
  (`Merge_parte1.xlsx`, `Merge_parte2.xlsx`…), com até 1.000.000 de linhas
  cada, no `output/`, no Salvar e no Drive.

## v0.3.0 — 2026-11-09

### Added

- Instalador Windows x64 por usuário (Inno Setup): menu Iniciar, atalho opcional
  na área de trabalho, ícone próprio, versão 0.3.0 nos metadados e desinstalação
  que apaga também contas, tokens, preferências, cache, logs e o cache do
  cliente Flet em `%USERPROFILE%\.flet`, com aviso prévio.
- Build reproduzível em `scripts/build_windows.ps1`: wheel → venv limpo →
  `flet pack` (PyInstaller onedir) → Inno Setup, com checksum SHA-256.
- Ícone Dracula em `assets/icon.png` e `assets/icon.ico`, gerado por
  `scripts/make_icons.py --pick conceito_2b_x_planilha_vazada` (arte completa em
  48–256 px e simplificada em 16–32 px).
- Guia `docs/guide/release-windows.md` com build, validação no Windows Sandbox,
  aviso de SmartScreen e publicação da release.

### Changed

- Versão 0.3.0 em `pyproject.toml`, `uv.lock`, `__version__` e diagnóstico.
- `pyinstaller` entra como dependência de desenvolvimento.

### Fixed

- `flet pack` no Windows com Flet 1.1.2: o build corrige o `open()` binário com
  `encoding` no overlay do `flet.exe` (correção aplicada no venv do build).

## v0.2.0 — 2026-11-09

### Added

- Fundação do aplicativo desktop em Flet, com estrutura MVC híbrida em
  `src/xl_utils/`, ambiente uv no Python 3.15 e navegação entre as quatro
  ferramentas.
- UI base no tema Dracula: sidebar de 240 px com Início, quatro cartões
  alinhados à esquerda, entrada de arquivo clicável, barra de ação e painel de
  resultado com log e prévia de até 100 linhas.
- Cache de estado por ferramenta: navegar preserva a seleção; trocar o arquivo
  reseta opções e resultado.
- Helpers compartilhados de leitura/escrita de planilhas, detecção real de
  formato com `puremagic`, nomes de saída únicos e remoção de emojis.
- Leitura segura por padrão: `dtype=str`, preservação de zeros/CNJ/CPF e
  quebras de linha intactas.
- Tratamento de Texto funcional: `prepare_workbook` remove emojis de todas as
  abas, repara leitura com um fallback por formato e grava em `output/`.
- Erro tipado `WorkbookReadError` quando a planilha não pode ser lida nem
  reparada, substituindo o antigo `xlsx2csv` via `shell=True`.
- Teste funcional de 1.000 linhas fictícias geradas em memória, em CSV e XLSX,
  sem versionar dados de teste; amostra local opcional em `samples/`.
- Extração de CNJs funcional: aceita formato pontuado ou 20 dígitos,
  padroniza, remove duplicatas e grava `PROCESSOS` em `output/`.
- Recorte de planilhas funcional: divide cada aba em blocos de N linhas, com
  campo editável na página, nomes `_Recorte_NNN` e saída em `output/`.
- Seleção de abas por planilha: chips com “Todas”/“Limpar”, contador e aviso de
  leitura; `all_str`, `cnj` e `cut` processam apenas as abas marcadas,
  preservando os nomes na saída.
- Tipografia mínima de 12 px, sidebar de 260 px e fontes maiores em rótulos,
  ícones, logs e prévia.
- Lote de arquivos em todas as ferramentas: texto, CNJ e recorte processam cada
  origem e salvam saídas separadas, com prévia e log identificando o arquivo.
- Mesclagem de planilhas: concatena as abas selecionadas de um ou vários
  arquivos em `output/Merge.xlsx`, com a coluna `ORIGEM`, quadro de chips
  arrastáveis para juntar, separar e ordenar colunas e recusa de uma única aba
  útil. O primeiro chip define o cabeçalho; cada aba contribui com uma coluna
  por saída.
- Suíte de integração nos quatro formatos (`.xlsx`, `.xls`, `.csv` e `.html`):
  leitura, cabeçalhos, reparo de CSV cp1252, imutabilidade das origens e
  execução das quatro ferramentas, incluindo merge com origens mistas. O `.xls`
  usa uma fixture binária fictícia gerada com `xlwt`.
- Estrutura de contexto entre sessões (`AGENTS.md`, `CURRENT.md`, mapa em
  `docs/README.md`, roadmap `main` + histórico, specs, ADRs e check de docs).
- Log estruturado por execução (`RunLog`) com níveis e evento final, exibido no
  painel e copiável.
- “Copiar diagnóstico” com versões do app/Python/pandas/Flet, arquivos, abas,
  opções, resultado, tipo, mensagem, causa e traceback limitado.
- Erros da UI separados em leitura da planilha, seleção inválida e falha
  inesperada, sempre mantendo a mensagem original.
- Texto e CNJ sem checkboxes desabilitados: o comportamento fixo vira uma frase
  na entrada, e o card “2. Opções” só aparece em recorte e merge.
- Tipo real x extensão: `FormatCheck` mostra o formato detectado na entrada
  quando diverge do nome, bloqueia a execução quando nada é identificável e
  registra formato e divergência no log e no diagnóstico. Extensões trocadas são
  lidas pelo conteúdo sem renomear a origem.
- Saída escolhida: executar só calcula e mostra a prévia; “Salvar” abre o
  seletor nativo (arquivo único ou pasta para lote), “Salvar em output/”
  continua como atalho e cancelar não grava nada. Nomes existentes ganham
  sufixo e o log registra o caminho real.
- Publicação: a `main` passa a ser a versão com UI, a `main` antiga vira a
  branch `legacy` com aviso de descontinuação e `feat/ui` é removida depois de
  publicada; o README aponta para as duas.
- Branch `legacy` travada no GitHub: tag `legacy-v1` e rulesets que bloqueiam
  push, force-push e exclusão da branch e da tag.
- Code tour em `docs/guide/code-tour.md` e “Mapa do core” em
  `reference/architecture.md`, com docstrings e comentários do core/controllers
  em PT-BR.
- Comando global documentado (`uv tool install --editable .`) e ADR 0010 sobre
  leitura fiel de CSV/HTML.
- Execução em segundo plano nas quatro ferramentas: o handler roda fora do loop
  da página, com barra de progresso e “Arquivo X de Y”, entrada e chips
  bloqueados e atualizações de UI sempre no loop. Ver ADR 0011.
- Log ao vivo e cancelamento cooperativo: as linhas de cada arquivo chegam ao
  painel durante a execução, “Executar” vira “Cancelar” e a parada acontece
  entre arquivos, mantendo a prévia parcial sem liberar a gravação. Ver adendo
  do ADR 0011.
- Extração de CNJ tolerante a texto sujo: espaços, quebras, travessões, barras
  e caracteres invisíveis não impedem o achado; CPF e números maiores continuam
  fora. O dígito verificador não é validado e o valor inválido não é descartado.
  Ver ADR 0012.
- Recorte por quantidade de arquivos: a página alterna entre linhas por arquivo
  e arquivos por aba; a quantidade vale por aba, os blocos ficam equilibrados e
  o modo antigo continua igual.
- Mesclagem: `ORIGEM` agora é `<arquivo> - <aba>` (sem extensão) e a nova
  `LINHA_ORIGEM` numera as linhas de dados do resultado inteiro com zeros à
  esquerda, preservando a ordenação. Ver adendo do ADR 0005.
- Execução visível por etapa: as quatro ferramentas registram leitura, planilha
  carregada e cálculo no log ao vivo; a barra fica indeterminada durante cada
  arquivo e avança ao concluí-lo. O loop passa a renderizar entre eventos. Ver
  adendo do ADR 0011.
- Tema claro opcional, variante Alucard do Dracula (creme quente, sem branco
  puro): a paleta esclarece os tokens de `ui/theme.py`, a escolha fica em
  `shared/settings.py` (`%LOCALAPPDATA%/xl_utils/settings.json`) e o botão da
  sidebar troca na hora, recolorindo a árvore sem perder o estado nem os cantos
  arredondados. Ver ADR 0013.
- Vinculação AGENDA × PROCESSOS: a quinta ferramenta lê as duas planilhas
  padrão, compara CNJ, PASTA e PROTOCOLO pelo valor bruto na prioridade
  CNJ → PASTA → PROTOCOLO e grava `VINCULA?`. Sem vínculo, o protocolo é
  preservado na descrição e o campo vira `MIGRAÇÃO`; reexecução pede
  confirmação e não duplica a linha. Ver ADR 0014.
- Cabeçalhos padrão empacotados em `src/xl_utils/configs/headers.json`, lidos
  por `importlib.resources`, com override opcional em
  `%LOCALAPPDATA%/xl_utils/headers.json`. Segredos e tokens ficam fora do
  repositório e do wheel. Ver ADR 0015.
- Vinculação FINANCEIRO × PROCESSOS/CLIENTES: quatro entradas rotuladas,
  fluxos definidos pelos arquivos anexados (AGENDA exige PROCESSOS; FINANCEIRO
  exige PROCESSOS ou CLIENTES), `VINCULA?` e `VINCULA (POR NOME)?` no
  FINANCEIRO, com nomes de PROCESSOS (split cru por `;`) e CLIENTES. Só
  CLIENTES gera apenas a coluna de nome. Ver ADR 0016.
- Opções da vinculação: nome sem vínculo na descrição (FINANCEIRO) e manter
  apenas um campo vinculante (AGENDA e/ou FINANCEIRO), desligadas por padrão;
  os números perdedores vão para o fim da descrição e as colunas ficam vazias.
- Tela cheia no quadro de alinhamento do merge: botão ao lado do título, cards
  com largura fixa e sobra como espaçamento, “CONFIRMAR” no canto inferior
  direito e retorno pelo mesmo ícone sem perder grupos, seleção ou ordem.
- Entrada no Google Drive pelo navegador (S9a): cliente OAuth de app instalado
  com PKCE e `state`, redirecionamento em `127.0.0.1` com porta efêmera e
  timeout, contas por e-mail em `%LOCALAPPDATA%/xl_utils/drive/` com
  `refresh_token` protegido por DPAPI. Ver ADR 0018.
- Importação do cliente OAuth do Drive pelo seletor nativo (S9a1), sem edição
  manual de JSON: validação de tamanho, UTF-8, HTTPS e domínio do Google, com
  escrita atômica em `%LOCALAPPDATA%`. Teste offline de ponta a ponta com Google
  falso (PKCE e `state`) e `scripts/check-drive-login.py` para o consentimento
  real.
- Menu de perfis do Drive no canto superior direito (S9a2): hamburger fora da
  sidebar, ícone de perfil, conta ativa marcada, adicionar conta e sair. O
  cartão do Drive saiu do hub; o primeiro **Entrar com Google** pede o JSON do
  cliente uma única vez e depois abre o navegador direto.
- Site público no GitHub Pages (S9a3): página inicial e política de privacidade
  para a publicação do app OAuth no Google Auth Platform; os documentos
  internos ficam fora do site.
- Drive II (S9b): abrir planilha do Drive pelo Picker de apps desktop (OAuth com
  `trigger_onepick`, sem API key, JS ou webview) e processá-la como arquivo
  local, com cópia temporária de nome real em `%LOCALAPPDATA%`.
- Cliente REST da Drive API v3 com metadados, download, exportação de planilha
  nativa e renovação única do token; erros de permissão, cota e tamanho em
  PT-BR. Testes offline com transporte falso.
- Botão do Drive ao lado do seletor local, visível só com conta: uma abre direto
  e duas ou mais pedem qual conta usar.
- Drive III (S9c): salvar o resultado na pasta da planilha de origem, sem passar
  por `output/`, com concessão de pasta lembrada por conta
  (`drive/folders.json`), Picker restrito a pastas, upload multipart e nomes
  livres (`_001`). O painel troca “Salvar em output/” por “Salvar no Drive”
  quando a entrada veio do Drive, mostra “Abrir no Drive” e cai na raiz do Meu
  Drive se o usuário recusar a pasta.

### Changed

- Documentação: o histórico passou a ter uma pasta própria, `docs/history/`,
  com uma página de texto por ciclo fechado (ADR 0020). `docs/roadmap/` fica só
  com o ciclo ativo e o guia do processo; nada de `.7z` ou `.zip` de docs no
  repositório.
- O site público passa a ser publicado por workflow com filtro de caminho: só
  `docs/*.html` gera deployment, e a origem do Pages é GitHub Actions.
- CSV passa a detectar encoding e separador (`;`, tab e `|`); `NA`, `N/A` e
  `NULL` são preservados como texto.
- HTML com cabeçalho de dois níveis mantém zeros à esquerda e achata o
  cabeçalho; `.xlsm` deixou de ser tratado como divergência.
- `save_workbook` normaliza o sufixo para `.xlsx`; `save_chosen` recusa arquivo
  como destino de lote; `safe_file_part` e `summarize_cnjs` foram para o core.
- `save_workbook` reutiliza `dump_workbook`, que gera o `.xlsx` em memória para
  o Drive; `free_name` centraliza a convenção `_001` no disco e na pasta remota.
- Docstrings e comentários de `ui/`, `shared/`, shell e `__init__` passam para
  PT-BR; o diagnóstico foi revisado sem incluir conteúdo de célula.
- Documentação: o backlog passa a registrar o envio direto do Google Drive e a
  vinculação entre AGENDA, CLIENTES, FINANCEIRO e PROCESSOS, com decisões em
  aberto e protocolo detalhado; naquele momento, nenhuma das duas estava
  implementada.
- Documentação: o backlog passa a registrar o sistema de plugins — ferramentas
  opcionais em `.7z`, repositório privado para os plugins arriscados e
  documentação pública do contrato; nada implementado.
- Documentação: o backlog passa a registrar o seletor de arquivos integrado à UI
  e um fluxo do Drive que não repita o consentimento a cada escolha; os dois
  ficam para decisão de produto, sem sessão marcada.
- Ferramenta de vinculação renomeada para **Verificar Vínculos** na sidebar, no
  cabeçalho e na documentação; a descrição acompanha o novo vocabulário. O
  `id`, os módulos `link` e a regra não mudaram.
- Cabeçalho de vínculo casa sem espaços (`VINCULA(POR NOME)?` e
  `VINCULA (POR NOME)?` são a mesma coluna) e `MIGRAÇÃO` passa a ser sentinela:
  não entra na comparação e é limpa nas linhas que vinculam.
- Log da vinculação sem o nome do arquivo duplicado: leitura, planilha
  carregada, vinculação concluída e totais de CNJ/PASTA/PROTOCOLO/nome aparecem
  uma vez nos dois fluxos. O cartão do Início e o cabeçalho citam as quatro
  planilhas e o fluxo definido pelo anexo.
- Versão marcada como `0.2.0` no `pyproject.toml`, no lock, em `__version__` e no
  diagnóstico.

### Removed

- Specs das sessões dos ciclos 0001–0006 (14 arquivos) saíram do working tree no
  fechamento do ciclo; o resumo está em `docs/history/0006-backlog.md` e o texto
  completo continua no Git.
- `all_str.py`, `cnjs.py`, `cut.py` e `merge.py` da raiz, substituídos por
  core + controller + página. Nenhum script legado permanece na raiz.
- Branch `cli-app` e a tentativa de interface por linha de comando.
- Ferramentas `convert`, `quick_replace` e `remove_emoji` (emojis passam para o
  pipeline do `all_str`).
- Dependências `demoji`, `file-picker-py`, `xlsx2csv`, `click` e `xlrd`; o
  `.xls` passou a ler pelo engine `calamine` (`python-calamine`).

### Fixed

- A página **Verificar Vínculos** voltava a falhar ao abrir: a fábrica de opções
  não aceitava o parâmetro de overlay que o layout já passava. Um teste agora
  monta as cinco páginas e denuncia a quebra.
- Colunas de entrada e de resultado rolam sem barra visível; log limitado a
  160 px, prévia com 240 px e rolagem nos dois eixos. O conteúdo fica recortado
  no cartão e não cobre mais a linha divisória nem a barra de ação.
- HTML agora preserva zeros à esquerda: como `read_html` não aceita `dtype`, a
  leitura refaz a tabela com converters. As fixtures declaram UTF-8 para manter
  acentos.
- CSV exportado pelo Excel em pt-BR (`;`) não vira mais uma coluna, e os
  decimais com vírgula não quebram a linha.
- O reparo de `.xls` deixou de repetir a mesma leitura: o formato falha com
  mensagem de “sem leitor alternativo” quando o calamine não consegue abrir.
- Reexecução da AGENDA não confunde mais `MIGRAÇÃO` com um protocolo real do
  PROCESSOS; a sentinela é limpa nas linhas que vinculam.
- O atalho global `xl-utils` voltou a abrir: o ambiente do `uv tool` foi
  reinstalado com as dependências do Google. A posição da janela é escolhida
  pelo usuário e não é mais forçada.
- Flet atualizado para 1.1.2 no `.venv`, no lock e no atalho global; a suíte
  passa nessa versão.
- Cartões do Início e a página **Verificar Vínculos** pararam de estourar em
  largura estreita: o nome fica em uma linha com reticências, a descrição em até
  duas linhas com `…` e tooltip, e o cartão recorta o conteúdo — o atalho “Abrir
  ferramenta” continua dentro do cartão.
- E-mails longos no menu de perfis e no seletor de conta viram `…`; o valor
  completo aparece em tooltip com 3 s de atraso.

### Security

- Endurecimento do repositório público: `.gitignore` cobre variantes de `.env`,
  `.flet/`, chaves, bancos locais e lixo de sistema; `SECURITY.md` define o
  canal privado de relato; o CI declara `contents: read` e pina as actions por
  SHA; e o README passa a declarar todos os direitos reservados.
- Histórico reescrito e repositório recriado para eliminar metadados pessoais
  das refs públicas; o PR e os SHAs antigos deixaram de existir.
- Cliente OAuth do Drive importado só depois de validado (64 KB, UTF-8, HTTPS em
  `google.com`/`googleapis.com`); campos desconhecidos são descartados e o
  arquivo empacotado continua vazio, com teste de guarda. O `.gitignore` cobre
  `drive_client.json` local e os nomes de download do Google.
- O segredo do cliente OAuth importado é cifrado com DPAPI no Windows (campo
  `client_secret_dpapi`); em texto ele só existe em memória durante o login, e
  `ClientConfig` não o expõe em `repr`. O download original pode ser apagado
  depois da importação.
- Login do Drive: pede o escopo canônico
  `https://www.googleapis.com/auth/userinfo.email`; o Google devolve essa forma
  e o `oauthlib` não trata mais a diferença como erro.

## v0.1.0 — 2026-11-04

### Added

- Primeira versão em desenvolvimento: shell do app e utilitários em migração.

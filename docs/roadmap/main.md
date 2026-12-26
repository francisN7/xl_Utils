# Roadmap atual

Ciclo ativo: **0014 — erros de tela e acabamento**. Objetivo: erros de tela e
acabamento. Ciclos fechados: [`README.md`](README.md).

## Sessões

Estado: `[ ]` pendente · `[~]` em andamento · `[x]` concluída. Ao concluir,
a linha recebe entrega e aceite e a spec sai de `docs/sessions/`.

| Sessão | Entrega | Aceite | Estado |
|---|---|---|---|
| S49a | API 3 ao lado da 2 (`065bca5`), três telas prontas fora, área livre larga e aviso de plugin antigo (`a2ac347`); spike e galeria da página do plugin (ADR 0044) | Vínculo 1.2.0: 75 testes dele e a página no app; Deduplicar 1.1.0 mostra o aviso; área livre estreita e larga no `--web`; 1166 testes verdes | [x] |
| S49b | `[ui] page` no manifesto e no loader (`3c5d6e3`), `PluginPage` e opções lidas no loop (`54c5a35`), exemplo “Modelo de página” e testes (`2fe5fea`), docs e 0.6.1 sem release | Exemplo e página com erro no `--web`, dois temas, 1280 e 980 px: anexa, executa, prévia e salva; Cancelar não deu tempo de ver e o Sobre não foi aberto; 1192 testes verdes | [x] |
| S50 | Ícone do status muda com o estado (`ccda10c`); no `--web`, cada aba desenha com o próprio tema ao navegar e na lista de plugins | Duas abas e uma aba no `--web`; ícone em espera, pronto, salvando, sucesso e erro; testes de tema e ícone falham sem a correção | [x] |
| S51a | Documentos no padrão das skills (`6ab0cce`); no `agent-skills`, fechamento de ciclo sem perder o backlog e check das duas partes (`adb71e6`) | Lint, tipos, 1196 testes e docs verdes; regra nova testada nos três checks, com e sem os títulos; texto das skills em consenso de dois conselheiros | [x] |
| S51b | Hook lê os comandos declarados e só libera o commit com verde (`e326602` em `~/Apps/Rules`); aviso sem Python (`583acf5` no `agent-skills`) | 44 testes do hook e 5 do sync; revisão do diff em duas rodadas; commit negado ao vivo antes do `verificador` | [x] |
| S51c | Agentes e skills em qualquer stack, app nativo e projeto sem Git (`71c7f3c`, `2af7c15` em `~/Apps/Rules`; `adfcd27`, `775f1bc` no `agent-skills`) | 47 testes do hook e 5 do sync; dois checks em projeto fictício; `Explore` lê vários `.md` ao vivo | [x] |
| S52 | Botão do topo com o fundo da página: cartões rolados não se misturam mais com “Entrar com Google” | `--web`, dois temas, 800×600 e 1024×500: texto limpo e painel abre; 1196 testes verdes | [x] |
| S53 | Aviso de cópia quebra para a linha de cima e o ícone de copiar log fica no cartão | `--web` com cópia forçada a falhar, 800×700 (dois temas) e 1280×800; 1197 testes verdes | [x] |
| S54 | Aviso de imagem corrompida no Converter PDF sem inglês nem caminho completo | Imagem inválida e truncada em teste; aviso e log conferidos no `--web`, 1280×800; 1199 testes verdes | [x] |
| S55 | Seletor de arquivo do Converter PDF no desktop com título próprio, não “Selecione a planilha” | Título por tipo de ferramenta em teste; janela nativa não conferida na tela; 1202 testes verdes | [x] |
| S56 | Opção `int` de plugin aceita número negativo quando o `min` permite | Digitado de verdade no `--web` (-3 chega, -6 recusado, letra barrada), 1280×800; 1209 testes verdes | [x] |
| S57 | Marcas de abas sobrevivem à troca de arquivo antes de a leitura acabar, e a leitura antiga é descartada | Os dois casos reproduzidos em teste e corrigidos; não conferido na tela; 1212 testes verdes | [x] |
| S58 | Ferramenta de PDF/imagem volta ao estado vazio certo depois de remover o arquivo | Converter PDF no `--web`: texto igual ao da abertura e nenhum chip de aba; 1216 testes verdes | [x] |
| S59 | Plugin com mais de uma tela não pisca ao “Continuar”: a tela fica até a próxima e mostra o andamento após 0,3 s; “Cancelar” vale na espera (ADR 0043, adendo) | Plugin de duas telas no `--web`: sem a página por trás, contagem, erro e cancelamento; lint, tipos, testes e docs verdes | [x] |
| S60 | Destaque da engrenagem do menu da conta centrado no ícone (36 px, no meio do cabeçalho; ADR 0031, adendo); os 11 `IconButton` medidos, nada a corrigir | Galeria aprovada; desvio de até 1 px no `--web`, dois temas; 1230 testes verdes | [x] |
| S61 | Texto apagado da tela de Plugins legível no Dracula (token `SECONDARY_TEXT`, ADR 0013, adendo) | Galeria aprovada; escuro de 2,51:1 e 3,03:1 para 4,80:1 e 5,79:1 (claro segue 5,38:1 e 4,97:1); dois temas no `--web`; lint, tipos, testes e docs verdes | [x] |
| S62 | Janela estreita: ferramentas empilham abaixo de 700 px e Plugins se rearruma abaixo de 801 (itens 13, 14 e 16; ADR 0037, adendo) | Galeria aprovada; `--web` a 375, 600, 800 e 1200 px, dois temas; lint, tipos, testes e docs verdes | [x] |
| S63 | Plugin instalado com erro é substituído por “Instalar plugin”, mantendo a `data/` (item 15; ADR 0042, adendo) | Galeria aprovada; troca e cancelamento no `--web`, dois temas, 375 e 1200 px; lint, tipos, testes e docs verdes | [x] |
| S64 | Etiqueta do topo acompanha execução, gravação, falha e cancelamento; sem arquivo não aparece (itens 17 e 19; ADR 0003, adendo) | Galeria aprovada; `--web`, dois temas, 375 e 1200 px (execução e gravação só em teste); 1290 testes verdes | [x] |
| S65 | Diálogo de voltar versão diz o nome do plugin: “Voltar a versão de {nome}?” (item 18; ADR 0043, adendo) | Galeria aprovada; `--web`, 375 e 1200 px, dois temas, nome de 80 letras inteiro; 1291 testes verdes | [x] |
| S66 | Exceção em controle de plugin não mostra a mensagem nem derruba o app (item 20; ADRs 0043 e 0044, adendos) | Galeria aprovada; quatro casos no `--web`; testes com `Session` real; lint, tipos, testes e docs verdes | [x] |
| S67 | Publicar a `v0.7.0` (item 21) | — | [ ] |

Ordem: a das sessões acima; depois, os itens de **Do ciclo, em ordem**, na ordem
definida pelo dono. Ao fechar o ciclo, esta página vira `NNNN-titulo.md`.

## Backlog

Valor, custo e pré-requisito são estimativa do agente; o dono ajusta se
discordar.

### Do ciclo, em ordem

O que falta para o objetivo do ciclo. A ordem é a que os itens já tinham na
lista; o dono a ajusta. Item que vira sessão é anotado com `→ SNN`.

| # | Item | Valor | Custo | Pré-requisito |
|---|---|---|---|---|
| 1 | **[erros de tela]** App aberto já no tema claro mistura temas: barra lateral e fundo claros, cartões das ferramentas escuros e texto quase ilegível até trocar o tema duas vezes (visto pelo `verificador-visual` na S41h, `--web`, spike S28 com tema claro salvo); conferir `theme.apply` na abertura × `restyle` só na troca (`app.py:26,101-110`); na S48 a página Plugins também ficou com cores do tema anterior logo após a troca (título, nomes e botões; não confirmei se é anterior à S48) → S50 | alto | baixo | — |
| 2 | **[erros de tela]** Ícone do status do painel de resultado nunca muda (fica o “i” cinza): `StatusHeader.show` grava em `Icon.name`, mas no Flet 1.x o campo é `icon` (visto pelo pyright na S41h, `ui/components/result_status.py`); corrigir com teste que veja o ícone trocar → S50 | médio | baixo | — |
| 3 | **[erros de tela]** Início rolado: o botão “Entrar com Google” fica sem fundo por cima dos cartões e o texto embaralha (visto na S42f, 800 a 1024 px, dois temas) → S52 | médio | baixo | — |
| 4 | **[erros de tela]** Depois de “Não foi possível copiar.”, o aviso empurra o ícone de copiar log para fora do cartão a 800 px (`ui/components/result_log.py`, cabeçalho do log; visto na S41h) → S53 | baixo | baixo | — |
| 5 | **[erros de tela]** Converter PDF para XLSX com imagem corrompida: o aviso traz trecho em inglês (“cannot identify image file”) e o caminho completo (visto na S42f) → S54 | baixo | baixo | — |
| 6 | **[erros de tela]** Seletor de arquivos do Converter PDF para XLSX no desktop tem o título “Selecione a planilha” (visto na S42f, AppImage) → S55 | baixo | baixo | — |
| 7 | **[erros de tela]** Opção `int` de plugin com `min` negativo não pode ser digitada: a página filtra o `-` (`ui/pages/plugin_tool.py`, `NumbersOnlyInputFilter`), mas o formulário de `request.ui` aceita (achado na auditoria da S47, só lendo o código) → S56 | baixo | baixo | — |
| 8 | **[erros de tela]** Trocar arquivo antes de acabar a leitura das abas pode perder as marcas do que continua na lista (`ToolState.select_files`; visto só lendo o código na S47: reproduzir antes) → S57 | baixo | baixo | — |
| 9 | **[erros de tela]** Ferramenta que lê PDF/imagem: depois de remover o arquivo, a área de escolha diz “selecionar as planilhas”, e o seletor “Abas” aparece só com a pseudo-aba (visto na S42d) → S58 | baixo | baixo | — |
| 10 | **[erros de tela]** Plugin com mais de uma tela pisca ao “Continuar”: o app fecha a tela na hora (`ui/components/plugin_questions.py`, `_send` → `dismiss`) e a página, com a seleção de arquivos, aparece até o plugin pedir a próxima; manter a tela, parada, até a próxima pergunta ou o fim da execução (visto pelo dono no Deduplicar 1.2.0, 2026-12-24; o que mostrar na espera é visual) → S59 | médio | baixo | — |
| 11 | **[acabamento]** Alinhar detalhes visuais finos. Exemplo visto pelo dono (2026-12-07): o círculo de hover do botão de configurações (engrenagem do menu do topo, `ui/components/top_menu.py`) não fica centrado no ícone. Na sessão, varrer os outros botões de ícone atrás do mesmo tipo de desalinhamento → S60 | baixo | baixo | — |
| 12 | **[acabamento]** Contraste fraco do texto secundário (id · versão, caminho, ajuda do cabeçalho) no tema Dracula nos cartões de Plugins; medido só a olho (visto na S41f) → S61 | baixo | baixo | — |
| 13 | **[acabamento]** Layout de página em janela < 600 px: colunas das ferramentas (Entrada/Opções × Resultado) empilhadas e cabeçalho de Plugins com os botões abaixo do título (visto na S38, `--web` a 375 px: texto quebra letra a letra) → S62 | baixo | médio | S38 |
| 14 | **[acabamento]** Cabeçalho de Plugins a 800 px: o texto de apoio fica numa coluna de ~130 px e quebra em 9 linhas (visto na S41f; entra junto do item de janela < 600 px acima) → S62 | baixo | baixo | — |
| 15 | **[acabamento]** Atualizar um plugin instalado mas ilegível (ex.: feito para a API 1): hoje o pacote novo é recusado e é preciso apagar a pasta à mão; falta desenho do caso (dono, 2026-12-22, na S45d) → S63 | baixo | médio | galeria |
| 16 | **[erros de tela]** Página Plugins a 600×700 (`--web`): o cabeçalho quebra uma letra por linha e “Instalar plugin” e os cartões somem; a 1211 px a descrição já fica em coluna estreita (`ui/pages/plugins.py`, `_build_list`; visto na S45d) → S62 | médio | baixo | — |
| 17 | **[erros de tela]** Plugin executando: o selo do topo segue “Pronto” enquanto o resultado diz “Executando…” (visto na S45d) → S64 | baixo | baixo | — |
| 18 | **[acabamento]** Diálogo “Voltar para uma versão mais antiga?” não diz o nome do plugin (texto aprovado no ADR 0043; visto na S45d) → S65 | baixo | baixo | dono (texto) |
| 19 | **[erros de tela]** Página de plugin com erro: o selo do topo segue “Pronto” junto do aviso de falha (visto na S49b) → S64 | baixo | baixo | — |
| 20 | **[erros de tela]** Exceção em `on_click`/`on_change` de controle do plugin escapa do isolamento da página e cai no tratamento do Flet, que pode mostrar a mensagem (revisão da S49b, só lendo o código; documentado em `plugins/ui-e-opcoes.md`) → S66 | médio | médio | — |
| 21 | **[release]** Publicar a `v0.7.0`; é a última sessão do ciclo, depois de todos os outros itens (pedido do dono, 2026-12-24) → S67 | alto | médio | itens 1–20 |

### Sem ordem definida

O rótulo no começo do item é o ciclo previsto; a ordem dos ciclos foi aprovada
pelo dono em 2026-12-22.

| Item | Valor | Custo | Pré-requisito |
|---|---|---|---|
| **[0015, cara nova: pede galeria]** Páginas de retorno no navegador (login, “ok” e as demais) com a mesma identidade visual do app (pedido do dono, 2026-12-11; é mudança visual, pede galeria) | médio | baixo | — |
| **[0015, cara nova: pede galeria]** Início: título (“O que você precisa fazer hoje?”) e descrição abaixo dele sorteados a cada abertura do app, com muitas opções, cerca de 25 de cada (pedido do dono, 2026-12-11; o dono aprova as frases e a galeria confere se as longas cabem) | baixo | baixo | — |
| **[0015, cara nova: pede galeria]** Início e barra lateral com uma divisão própria para os plugins, separados abaixo das ferramentas nativas (pedido do dono na galeria da S42d, reafirmado na S45b, quando a barra passa a listar plugins; é mudança visual, pede galeria) | médio | médio | S42d |
| **[0015, cara nova: pede galeria]** Menu do topo (“Entrar com Google”) fica sobre os cartões ao rolar a página Plugins a 1280×640 (visto na S45b, `--web`; não conferido se é anterior; desde a S52 o botão tem fundo, falta conferir esta página) | médio | baixo | — |
| **[0015, cara nova: pede galeria]** Painel de resultado a 1280×800: a caixa do log não ocupa a largura do cartão (visto pelo `verificador-visual` na S53, `--web`; não conferido se é anterior) | baixo | baixo | — |
| **[0016, saúde do código]** Teste de desempenho das ferramentas nativas: medir, ver o que pode rodar melhor e mais rápido e separar o que é erro nosso do que é limite do Python (pedido do dono, 2026-12-11) | alto | médio | — |
| **[0016, saúde do código]** Arquivos e docs com mais de 500 linhas: listar e ver caso a caso se dá para resumir (docs), refatorar ou dividir melhor as responsabilidades, só se não aumentar a complexidade, porque o objetivo é facilitar a manutenção. Contar também linhas longas demais: juntar texto em linhas enormes para baixar a contagem é trapaça (pedido do dono, 2026-12-11) | médio | médio | — |
| **[0016, saúde do código]** Conferir se há quebra das regras de código, arquitetura e design (`docs/rules/`), como imports cíclicos e excesso de abstração (pedido do dono, 2026-12-11) | médio | médio | — |
| **[erros de tela]** Voltar à tela Plugins já montada gera no console o aviso “dropped a patch for unknown control”, também sem a S62; suspeita: `app.py` chama `refresh_data()` antes de `content.update()` (revisão da S62, `--web`; sem efeito visto) | baixo | baixo | — |
| **[0015, cara nova: pede galeria]** Janela estreita no `--web`, sobras da S62: nome de arquivo e “Limpar” quebram a 375 px em modo toque; topo de Plugins apertado entre 900 e 1000 px | baixo | baixo | — |
| **[estacionado]** Converter PDF para XLSX: tabela **sem grade** com célula muito longa não vira tabela, vai tudo para a aba `TEXTO`. Caso de teste proposital: na vida real planilhas costumam ter grade, então pode nem ser necessário. Ver depois se dá para resolver ou se é limitação real ([detalhes](#tabela-sem-grade-com-célula-longa)) | baixo | alto | — |
| Revisão de plugin a 500 px com linhas marcadas: a faixa de lote e os filtros deixam pouca altura para a tabela. Tentar corrigir, por exemplo rolando o passo inteiro no modo de blocos, sem perder o foco da busca (`ui/components/plugin_review.py`, `plugin_step.py`; visto na S45c, `--web`) | baixo | baixo | S45c |
| Tela de cópias salvas da `data/` dos plugins, com o botão que a abre: ver a última, restaurar, apagar (pedido do dono, 2026-12-23; depois da S49; é tela nova, pede galeria) | médio | médio | S48 (salvar a `data/`) |
| **[0016, saúde do código]** Rodar o doctor de docs (`docs-review`) depois; inclui o tamanho dos docs vivos, hoje perto de 4.000 linhas contra ~1.300 do padrão (dono, 2026-12-24) | médio | médio | pedido do dono |
| Paleta por sessão no `--web`: `theme.palette` é do processo, e o que é redesenhado fora da navegação pode pegar o tema de outra aba (revisão da S50; o desktop, com uma sessão, não é afetado) | baixo | alto | — |
| **[0015, cara nova: pede galeria]** Descrição do cabeçalho das ferramentas no tema Dracula tem contraste 3,03:1, abaixo de 4,5:1 (achado na galeria da S64) | médio | baixo | — |
| **[0015, cara nova: pede galeria]** Andamento real (barra com contagem e o que está sendo feito) onde for possível, inclusive nas ferramentas nativas (pedido do dono na galeria da S59) | médio | médio | S59 |
| **[0015, cara nova: pede galeria]** Cartão de plugin com erro no tema Dracula: o motivo em vermelho tem contraste 3,75:1, abaixo de 4,5:1 (achado na galeria da S63) | médio | baixo | — |
| Erro `ValueError` próprio do plugin dentro de `run` aparece como “Falha inesperada” com o nome da classe (Verificar Vínculos, planilha já processada; visto na S67; muda o contrato de plugin) | baixo | médio | — |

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

- `uv lock --upgrade` — no início do ciclo; aceite: pandas/Flet validados,
  testes verdes e app abrindo.
- Check de docs no CI — a cada mudança de documentação; aceite: verde.
- Code tour — quando um módulo do core mudar de papel; aceite: módulo descrito.
- Instalador e validação no Sandbox — quando a versão ou o ícone mudar; aceite:
  [`../guide/release-windows.md`](../guide/release-windows.md) cumprido.
- AppImage numa distro limpa (Podman) — quando a versão, o Flet ou o ícone
  mudar; aceite: [`../guide/release-linux.md`](../guide/release-linux.md)
  cumprido.

## Gatilhos (não são backlog)

- Suporte a macOS — só entra quando houver máquina para testar.
- Internacionalização — só entra se aparecer usuário fora do PT-BR.
- Drag & drop real de arquivos — implementar apenas quando houver solução viável
  e confiável.
- Auto-update e assinatura de código — só entram se o SmartScreen incomodar
  usuários de verdade.
- Sandbox/subprocesso de plugin — só entra com uma API nova e um motivo real.
- Atualizar o Pillow — quando sair versão que corrija o GHSA-rr9w-vmjp-9cg9
  (médio; o app não usa `ImageMath`).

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

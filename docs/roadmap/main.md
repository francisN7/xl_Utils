# Roadmap atual

Ciclo ativo: **0013 — API e contrato de plugins** (telas extras primeiro).
O ciclo 0012 fechou em 2026-12-11 com a release 0.5.0
([`0012-backlog-e-release-0-5-0.md`](0012-backlog-e-release-0-5-0.md)); os ciclos
fechados estão em [`README.md`](README.md), nesta mesma pasta.

## Sessões

Estado: `[ ]` pendente · `[~]` em andamento · `[x]` concluída. Ao concluir,
a linha recebe entrega e aceite e a spec sai de `docs/sessions/`.

| Sessão | Entrega | Aceite | Estado |
|---|---|---|---|
| S44 | Canal `request.ui.ask` (API 2.3, ADR 0042), atualização que mantém `data/` e galeria das 4 telas, aprovação pendente | Testes de canal, cancelamento e atualização; galeria conferida no navegador | [x] |
| S45a | ADR 0043, contrato da área livre (`CustomScreen`) e design das telas de plugin aprovado | Testes do contrato, medição de 5 mil linhas no desktop e web, aprovação do dono na galeria | [x] |
| S45b | Formulário e área livre no app; plugins na barra lateral com marca de pergunta esperando | Testes com thread e loop real, conferência no `--web` e fechamento no desktop; área livre e fechamento pelo X no executável conferidos pelo dono | [x] |
| S45c | Revisão em tabela para plugins (busca, filtros, lote, 50 por página) e `pending` no contrato | Testes da regra e da tela; 5 mil linhas no `--web`; galeria aprovada pelo dono (ADR 0043) | [x] |
| S45d | Atualizar plugin no app pelo “Instalar plugin”, com comparação e bloqueio do plugin em uso | Testes da comparação, do diálogo e do fluxo; conferência no `--web` | [x] |
| S46 | Confirmação de grupos e plugin de exemplo com as três telas | — | [ ] |
| S47 | Contrato e docs alinhados com o xl_U-Plugins, já com a 2.3 | — | [ ] |
| S48 | Página Plugins (versão da API, link, plugin repetido) | — | [ ] |
| S49 | Lançamento de nova versão (release do ciclo 0013; libera o andamento dos plugins novos) | — | [ ] |

## Backlog

Valor, custo e pré-requisito são estimativa do agente; o dono ajusta se
discordar.

### Do ciclo, em ordem

O que falta para o objetivo do ciclo 0013.

| # | Item | Valor | Custo | Pré-requisito |
|---|---|---|---|---|
| 1 | Telas extras para plugins: a API deixa o plugin perguntar ao usuário no meio da execução (formulário, revisão em tabela e confirmação de grupos) e atualizar sem perder `data/` ([detalhes](#telas-extras-para-plugins)) (pedido do dono, 2026-12-22; o Deduplicar clientes do xl_U-Plugins depende disto) → S44–S46 | alto | alto | — |
| 2 | Sessão conjunta xl_Utils + xl_U-Plugins para alinhar o contrato de plugins e deixar as docs dos dois repositórios em conformidade com o código ([detalhes](#contrato-de-plugins-sessão-conjunta)) (pedido do dono, 2026-12-15, visto na S06 do xl_U-Plugins) → S47 | alto | médio | — |
| 3 | Página Plugins mostra a versão atual da API de plugins e um link para a orientação de como criar plugins (pedido do dono, 2026-12-11; é mudança visual, pede galeria) → S48 | médio | baixo | — |
| 4 | Instalar plugin repetido mostra o código cru (desde a S45d, só quando o instalado está ilegível): “Não foi possível instalar: plugin_duplicate: Já existe…” (`ui/pages/plugins.py`, `_install_async`/`_fail`; visto na S41f) → S48 | baixo | baixo | — |

#### Contrato de plugins: sessão conjunta

Visto na S06 do xl_U-Plugins (2026-12-15): o contrato ficou confuso entre a doc
e o código. O dono abre a sessão aqui e ela também mexe nas docs de lá. Ponto de
partida, com o que já foi conferido no código:

- **Marcação inicial das abas:** `docs/plugins/ui-e-opcoes.md:65-66` diz que, sem
  `default_all_sheets`, um arquivo marca todas e dois ou mais marcam a primeira
  de cada. O código (`ui/state.py:52,93-97`, `core/tools/sheets.py:38-57`)
  também guarda as abas já marcadas de um arquivo que continua na lista
  (`kept_sheets`), então o resultado depende da ordem de anexar. Anexar a AGENDA
  antes do PROCESSOS abriu com todas as abas marcadas no app 0.5.0. Documentar a
  regra real (ou mudar o código) e conferir a ordem inversa, que não foi testada.
- **ADR 0035, Contexto:** diz que um plugin como o Vínculo lê sempre a primeira
  aba. O plugin e a ferramenta antiga (`4be82ef`) leem todas as abas e acham a
  aba pelo cabeçalho. Registrar a correção sem reescrever o histórico.
- **Chips × leitura do livro inteiro:** com `all_sheets=True` os chips não mudam
  a leitura, e `first_sheet_only` esconde as outras abas da saída
  (`reader.py:69-71`, `tool_layout.py:173`). Decidir se falta uma opção para
  esconder os chips, ou se basta documentar o efeito. O `vinculos` 1.2.0 usa os
  chips na busca e mantém todas as abas na saída.
- **Fonte única do contrato:** `docs/plugins/` daqui é a fonte; o xl_U-Plugins
  só linka. Conferir, nos dois repositórios, `api_version` (`2`, `"2.1"`,
  `"2.2"`), `min_app_version`, o `reader` (`read(path)` × `all_sheets`), o
  `request.sheets` e o guia `docs/guide/criar-plugin.md` de lá, e corrigir o que
  divergir do código.
- **Aceite sugerido:** cada afirmação do contrato com um teste ou uma linha de
  código citada; `xl_U-Plugins/docs/plugins/vinculos.md` e o guia sem
  contradição com `docs/plugins/` daqui.

#### Telas extras para plugins

Pedido do dono em 2026-12-22. Quem precisa primeiro é o plugin **Deduplicar
clientes** (xl_U-Plugins, ciclo 0003): depois de ler a planilha, ele pergunta a
prioridade, mostra os nomes limpos para revisão e pede a confirmação das
duplicidades, antes de gerar o resultado.

Hoje não dá: o `run` roda em `asyncio.to_thread` (`ui/components/tool_run.py`),
sem canal de volta para a tela, e as opções saem do manifesto antes da leitura
(`ui/pages/plugin_tool.py`). A ADR 0023 recusou controle Flet vindo do plugin,
então a proposta segue declarativa: o plugin descreve a tela com dados e o host
a desenha.

O que o plugin precisa:

1. **Perguntar durante o `run`**, por exemplo `request.ui.ask(tela)`, que espera
   e devolve a resposta. Várias telas em sequência na mesma execução.
2. **Formulário** com opções montadas em tempo de execução: lista (ex.: as
   colunas da planilha anexada) e escolha única (crescente, decrescente ou
   manter a ordem da planilha).
3. **Tabela de revisão:** colunas só de leitura (nome original) e editáveis
   (texto do nome sugerido, caixa de aceitar, lista de ações).
4. **Confirmação de grupos:** linhas candidatas a duplicidade juntas, lado a
   lado, com decisão por grupo (mesclar, não mesclar) e a opção de tirar uma
   linha do grupo.
5. **Volume:** milhares de linhas sem travar (paginação ou lista virtual),
   busca, filtro e ação em lote (ex.: aceitar todas as sugestões filtradas). O
   que foi editado continua ao mudar de página. A prévia atual
   (`ui/components/preview_table.py`) é só de leitura.
6. **Cancelar:** o botão de cancelar e o fechar da tela soltam a espera e o
   plugin fica sabendo; a thread nunca fica presa. Voltar à tela anterior é
   desejável, não obrigatório.
7. **Testar sem tela:** um modo de fornecer as respostas nos testes do plugin.
8. **Privacidade:** o valor das células aparece na tela e nunca vai para o log.
9. **Visual do app:** temas e layout do host; a tela nova pede galeria.
10. **Atualizar sem perder `data/`:** o plugin guarda ali as correções que
    aprende com o usuário. Hoje instalar o mesmo `id` dá `plugin_duplicate`
    (`shared/plugins/install.py`), e desinstalar apaga a `data/`.

Onde provavelmente mexe: `shared/plugins/api.py`, `controllers/plugins.py`,
`ui/pages/plugin_tool.py`, `core/plugins/api_version.py` (campo novo, API 2.3),
`ui/components/overlay_host.py` (reaproveitar), CLI `pack`/`check` e
`docs/plugins/`.

Aceite sugerido: um plugin de exemplo abre as três telas com 5 mil linhas
fictícias, recebe as respostas, cancela em cada uma sem travar o app e, depois
de atualizado, ainda lê o que gravou em `data/`.

### Sem ordem definida

O rótulo no começo do item é o ciclo previsto; a ordem dos ciclos foi aprovada
pelo dono em 2026-12-22.

| Item | Valor | Custo | Pré-requisito |
|---|---|---|---|
| **[0014, erros de tela]** App aberto já no tema claro mistura temas: barra lateral e fundo claros, cartões das ferramentas escuros e texto quase ilegível até trocar o tema duas vezes (visto pelo `verificador-visual` na S41h, `--web`, spike S28 com tema claro salvo); conferir `theme.apply` na abertura × `restyle` só na troca (`app.py:26,101-110`) | alto | baixo | — |
| **[0014, erros de tela]** Ícone do status do painel de resultado nunca muda (fica o “i” cinza): `StatusHeader.show` grava em `Icon.name`, mas no Flet 1.x o campo é `icon` (visto pelo pyright na S41h, `ui/components/result_status.py`); corrigir com teste que veja o ícone trocar | médio | baixo | — |
| **[0014, erros de tela]** Início rolado: o botão “Entrar com Google” fica sem fundo por cima dos cartões e o texto embaralha (visto na S42f, 800 a 1024 px, dois temas) | médio | baixo | — |
| **[0014, erros de tela]** Depois de “Não foi possível copiar.”, o aviso empurra o ícone de copiar log para fora do cartão a 800 px (`ui/components/result_log.py`, cabeçalho do log; visto na S41h) | baixo | baixo | — |
| **[0014, erros de tela]** Converter PDF para XLSX com imagem corrompida: o aviso traz trecho em inglês (“cannot identify image file”) e o caminho completo (visto na S42f) | baixo | baixo | — |
| **[0014, erros de tela]** Seletor de arquivos do Converter PDF para XLSX no desktop tem o título “Selecione a planilha” (visto na S42f, AppImage) | baixo | baixo | — |
| **[0014, erros de tela]** Ferramenta que lê PDF/imagem: depois de remover o arquivo, a área de escolha diz “selecionar as planilhas”, e o seletor “Abas” aparece só com a pseudo-aba (visto na S42d) | baixo | baixo | — |
| **[0014, acabamento]** Alinhar detalhes visuais finos. Exemplo visto pelo dono (2026-12-07): o círculo de hover do botão de configurações (engrenagem do menu do topo, `ui/components/top_menu.py`) não fica centrado no ícone. Na sessão, varrer os outros botões de ícone atrás do mesmo tipo de desalinhamento | baixo | baixo | — |
| **[0014, acabamento]** Contraste fraco do texto secundário (id · versão, caminho, ajuda do cabeçalho) no tema Dracula nos cartões de Plugins; medido só a olho (visto na S41f) | baixo | baixo | — |
| **[0014, acabamento]** Layout de página em janela < 600 px: colunas das ferramentas (Entrada/Opções × Resultado) empilhadas e cabeçalho de Plugins com os botões abaixo do título (visto na S38, `--web` a 375 px: texto quebra letra a letra) | baixo | médio | S38 |
| **[0014, acabamento]** Cabeçalho de Plugins a 800 px: o texto de apoio fica numa coluna de ~130 px e quebra em 9 linhas (visto na S41f; entra junto do item de janela < 600 px acima) | baixo | baixo | — |
| **[0015, cara nova: pede galeria]** Páginas de retorno no navegador (login, “ok” e as demais) com a mesma identidade visual do app (pedido do dono, 2026-12-11; é mudança visual, pede galeria) | médio | baixo | — |
| **[0015, cara nova: pede galeria]** Início: título (“O que você precisa fazer hoje?”) e descrição abaixo dele sorteados a cada abertura do app, com muitas opções, cerca de 25 de cada (pedido do dono, 2026-12-11; o dono aprova as frases e a galeria confere se as longas cabem) | baixo | baixo | — |
| **[0015, cara nova: pede galeria]** Início e barra lateral com uma divisão própria para os plugins, separados abaixo das ferramentas nativas (pedido do dono na galeria da S42d, reafirmado na S45b, quando a barra passa a listar plugins; é mudança visual, pede galeria) | médio | médio | S42d |
| **[0015, cara nova: pede galeria]** Menu do topo (“Entrar com Google”) fica sobre os cartões ao rolar a página Plugins a 1280×640 (visto na S45b, `--web`; não conferido se é anterior) | médio | baixo | — |
| **[0016, saúde do código]** Teste de desempenho das ferramentas nativas: medir, ver o que pode rodar melhor e mais rápido e separar o que é erro nosso do que é limite do Python (pedido do dono, 2026-12-11) | alto | médio | — |
| **[0016, saúde do código]** Arquivos e docs com mais de 500 linhas: listar e ver caso a caso se dá para resumir (docs), refatorar ou dividir melhor as responsabilidades, só se não aumentar a complexidade, porque o objetivo é facilitar a manutenção. Contar também linhas longas demais: juntar texto em linhas enormes para baixar a contagem é trapaça (pedido do dono, 2026-12-11) | médio | médio | — |
| **[0016, saúde do código]** Conferir se há quebra das regras de código, arquitetura e design (`docs/rules/`), como imports cíclicos e excesso de abstração (pedido do dono, 2026-12-11) | médio | médio | — |
| **[0014, acabamento]** Atualizar um plugin instalado mas ilegível (ex.: feito para a API 1): hoje o pacote novo é recusado e é preciso apagar a pasta à mão; falta desenho do caso (dono, 2026-12-22, na S45d) | baixo | médio | galeria |
| **[0014, erros de tela]** Página Plugins a 600×700 (`--web`): o cabeçalho quebra uma letra por linha e “Instalar plugin” e os cartões somem; a 1211 px a descrição já fica em coluna estreita (`ui/pages/plugins.py`, `_build_list`; visto na S45d) | médio | baixo | — |
| **[0014, erros de tela]** Plugin executando: o selo do topo segue “Pronto” enquanto o resultado diz “Executando…” (visto na S45d) | baixo | baixo | — |
| **[0014, acabamento]** Diálogo “Voltar para uma versão mais antiga?” não diz o nome do plugin (texto aprovado no ADR 0043; visto na S45d) | baixo | baixo | dono (texto) |
| **[estacionado]** Converter PDF para XLSX: tabela **sem grade** com célula muito longa não vira tabela, vai tudo para a aba `TEXTO`. Caso de teste proposital: na vida real planilhas costumam ter grade, então pode nem ser necessário. Ver depois se dá para resolver ou se é limitação real ([detalhes](#tabela-sem-grade-com-célula-longa)) | baixo | alto | — |
| Revisão de plugin a 500 px com linhas marcadas: a faixa de lote e os filtros deixam pouca altura para a tabela. Tentar corrigir, por exemplo rolando o passo inteiro no modo de blocos, sem perder o foco da busca (`ui/components/plugin_review.py`, `plugin_step.py`; visto na S45c, `--web`) | baixo | baixo | S45c |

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

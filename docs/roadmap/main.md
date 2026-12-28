# Roadmap atual

Ciclo ativo: **0016 — cara nova**.
Objetivo: acertar o visual do app: contraste e layout, Início, andamento real e
páginas de retorno no navegador. Toda mudança visual passa por galeria.
Ciclos fechados: [`README.md`](README.md).

## Sessões

Estado: `[ ]` pendente · `[~]` em andamento · `[x]` concluída. Ao concluir,
a linha recebe entrega e aceite e a spec sai de `docs/sessions/`.

| Sessão | Entrega | Aceite | Estado |
|---|---|---|---|
| S69 | Cinco consertos visuais: contraste, botão da conta que rola, log na largura do painel e janela estreita | Galeria aprovada; testes verdes e conferência no `--web`, dois temas | [x] |
| S70 | Simbologia de cores do app e padrão escrito (item 10) | — | [ ] |

Ordem: a das sessões acima; depois, os itens de **Do ciclo, em ordem**, na ordem
definida pelo dono. Ao fechar o ciclo, esta página vira `NNNN-titulo.md`.

## Backlog

Valor, custo e pré-requisito são estimativa do agente; o dono ajusta se
discordar.

### Do ciclo, em ordem

O que falta para o objetivo do ciclo. Item que vira sessão é anotado com `→ SNN`.

| # | Item | Valor | Custo | Pré-requisito |
|---|---|---|---|---|
| 1 | Descrição do cabeçalho das ferramentas no tema Dracula tem contraste 3,03:1, abaixo de 4,5:1 (achado na galeria da S64) → S69 | médio | baixo | — |
| 2 | Cartão de plugin com erro no tema Dracula: o motivo em vermelho tem contraste 3,75:1, abaixo de 4,5:1 (achado na galeria da S63) → S69 | médio | baixo | — |
| 3 | Menu do topo (“Entrar com Google”) fica sobre os cartões ao rolar a página Plugins a 1280×640 (visto na S45b, `--web`; não conferido se é anterior; desde a S52 o botão tem fundo, falta conferir esta página) → S69 | médio | baixo | — |
| 4 | Painel de resultado a 1280×800: a caixa do log não ocupa a largura do cartão (visto pelo `verificador-visual` na S53, `--web`; não conferido se é anterior) → S69 | baixo | baixo | — |
| 5 | Janela estreita no `--web`, sobras da S62: nome de arquivo e “Limpar” quebram a 375 px em modo toque; topo de Plugins apertado entre 900 e 1000 px → S69 | baixo | baixo | — |
| 10 | Rever toda a simbologia de cores do app (o que cada cor quer dizer, onde é usada, avisos da janela de atualizar plugin e o × do Drive inclusive), decidir em galeria e escrever o padrão, com cores extras para casos futuros (pedido do dono na galeria da S69, 2026-12-28) → S70 | médio | médio | S69 |
| 6 | Início e barra lateral com uma divisão própria para os plugins, separados abaixo das ferramentas nativas (pedido do dono na galeria da S42d, reafirmado na S45b, quando a barra passa a listar plugins; é mudança visual, pede galeria) | médio | médio | S42d |
| 7 | Início: título (“O que você precisa fazer hoje?”) e descrição abaixo dele sorteados a cada abertura do app, com muitas opções, cerca de 25 de cada (pedido do dono, 2026-12-11; o dono aprova as frases e a galeria confere se as longas cabem) | baixo | baixo | — |
| 8 | Andamento real (barra com contagem e o que está sendo feito) onde for possível, inclusive nas ferramentas nativas (pedido do dono na galeria da S59) | médio | médio | S59 |
| 9 | Páginas de retorno no navegador (login, “ok” e as demais) com a mesma identidade visual do app (pedido do dono, 2026-12-11; é mudança visual, pede galeria) | médio | baixo | — |

### Sem ordem definida

O rótulo no começo do item é o ciclo previsto; a ordem dos ciclos foi aprovada
pelo dono em 2026-12-22; o 0015 entrou na frente em 2026-12-26.

| Item | Valor | Custo | Pré-requisito |
|---|---|---|---|
| **[0017, saúde do código]** Teste de desempenho das ferramentas nativas: medir, ver o que pode rodar melhor e mais rápido e separar o que é erro nosso do que é limite do Python (pedido do dono, 2026-12-11) | alto | médio | — |
| **[0017, saúde do código]** Arquivos e docs com mais de 500 linhas: listar e ver caso a caso se dá para resumir (docs), refatorar ou dividir melhor as responsabilidades, só se não aumentar a complexidade, porque o objetivo é facilitar a manutenção. Contar também linhas longas demais: juntar texto em linhas enormes para baixar a contagem é trapaça (pedido do dono, 2026-12-11) | médio | médio | — |
| **[0017, saúde do código]** Conferir se há quebra das regras de código, arquitetura e design (`docs/rules/`), como imports cíclicos e excesso de abstração (pedido do dono, 2026-12-11) | médio | médio | — |
| **[erros de tela]** Voltar à tela Plugins já montada gera no console o aviso “dropped a patch for unknown control”, também sem a S62; suspeita: `app.py` chama `refresh_data()` antes de `content.update()` (revisão da S62, `--web`; sem efeito visto) | baixo | baixo | — |
| **[estacionado]** Converter PDF para XLSX: tabela **sem grade** com célula muito longa não vira tabela, vai tudo para a aba `TEXTO`. Caso de teste proposital: na vida real planilhas costumam ter grade, então pode nem ser necessário. Ver depois se dá para resolver ou se é limitação real ([detalhes](#tabela-sem-grade-com-célula-longa)) | baixo | alto | — |
| Revisão de plugin a 500 px com linhas marcadas: a faixa de lote e os filtros deixam pouca altura para a tabela. Tentar corrigir, por exemplo rolando o passo inteiro no modo de blocos, sem perder o foco da busca (`ui/components/plugin_review.py`, `plugin_step.py`; visto na S45c, `--web`) | baixo | baixo | S45c |
| Tela de cópias salvas da `data/` dos plugins, com o botão que a abre: ver a última, restaurar, apagar (pedido do dono, 2026-12-23; depois da S49; é tela nova, pede galeria) | médio | médio | S48 (salvar a `data/`) |
| **[0017, saúde do código]** Rodar o doctor de docs (`docs-review`) depois; inclui o tamanho dos docs vivos, hoje perto de 4.000 linhas contra ~1.300 do padrão (dono, 2026-12-24) | médio | médio | pedido do dono |
| Paleta por sessão no `--web`: `theme.palette` é do processo, e o que é redesenhado fora da navegação pode pegar o tema de outra aba (revisão da S50; o desktop, com uma sessão, não é afetado) | baixo | alto | — |
| Erro `ValueError` próprio do plugin dentro de `run` aparece como “Falha inesperada” com o nome da classe (Verificar Vínculos, planilha já processada; visto na S67; muda o contrato de plugin) | baixo | médio | — |
| Entrar com Google: fechar o navegador no meio do login deixa o aviso esperando. Pôr um botão **Cancelar** no aviso, porque 3 min de espera é muito (pedido do dono no teste da v0.7.0, 2026-12-26; falta conferir se o limite de `drive_auth.py` funciona) | médio | médio | — |
| Pacotes sem os avisos de licença de terceiros (Pillow, lxml, tesserocr, pypdfium2, python-calamine, msgpack, PyYAML, Flet; conferir a lista e a origem da `libjbig`, GPL): copiar os textos nos dois builds (achado dos conselheiros na S67; a 0.6.0 também não os leva) | alto | médio | — |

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

- Hotfix `v0.7.1` — cancelado pelo dono em 2026-12-26: nenhum alerta aponta
  `src/` e o app sairia igual à 0.7.0.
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

# Roadmap atual

Ciclo ativo: **0011 — Plugins no Início e correções**. Objetivo: validar o
sistema de plugins com um plugin real, mostrar plugins no Início e corrigir o
salvar com nome trocado e o corte de texto nos cartões. O ciclo 0010 fechou em 2026-12-04
([`0010-drive-e-ajuda-no-app.md`](0010-drive-e-ajuda-no-app.md)); os ciclos
fechados estão em [`README.md`](README.md), nesta mesma pasta.

## Sessões

Estado: `[ ]` pendente · `[~]` em andamento · `[x]` concluída. Ao concluir,
a linha recebe entrega e aceite e a spec sai de `docs/sessions/`.

| Sessão | Entrega | Aceite | Estado |
|---|---|---|---|
| S28 | Verificação do sistema de plugins com o plugin de Vínculo | — | [~] |
| S29 | Plugin instalado como cartão no Início | — | [ ] |
| S30 | Salvar com nome trocado sem arquivo vazio nem `_001` | — | [ ] |
| S31 | Cartões do Início sem corte de texto | — | [ ] |

A S28 segue ([spec](../sessions/S28-verificar-plugins-com-vinculos.md)).

## Backlog

Valor e custo ainda não foram definidos pelo dono: ficam como "a definir"
e "a estimar".

### Do ciclo, em ordem

Escolhidos e ordenados pelo dono em 2026-12-04.

| # | Item | Valor | Custo | Pré-requisito |
|---|---|---|---|---|
| 1 | Verificação do sistema de plugins com o plugin de Vínculo → S28 | a definir | a estimar | plugin pronto no `xl_U-Plugins` (dono, 2026-12-04) |
| 2 | Plugin instalado como cartão no Início → S29 | a definir | a estimar | — |
| 3 | Salvar com nome trocado gera um arquivo vazio e um `_001` → S30 | a definir | a estimar | — |
| 4 | Cartões do Início sem corte de texto → S31 | a definir | a estimar | — |

#### 1. Verificação do sistema de plugins com o plugin de Vínculo → S28

Era gatilho; o dono avisou em 2026-12-04 que o plugin está pronto no
`xl_U-Plugins`. Instalar, conferir permissões, executar com arquivo real e
anotar o que o sistema de plugins não cobriu.

#### 2. Plugin instalado como cartão no Início → S29

Hoje o plugin instalado só aparece dentro da área “Plugins”. Cada plugin
válido deve virar também um cartão na tela inicial, igual aos das ferramentas
nativas, que abre direto a ferramenta. O cartão é do plugin, não da área
“Plugins”, que continua só no rodapé da sidebar. Hoje o `home.py` monta os
cartões uma única vez, a partir do `TOOLS` fixo; eles precisam passar a
acompanhar a instalação e a remoção sem reiniciar o app. O cartão sai do
manifesto, sem importar o código do plugin na abertura (ADR 0024).

#### 3. Salvar com nome trocado gera um arquivo vazio e um `_001` → S30

Ao trocar o nome no diálogo “Salvar” antes de gravar, saem dois arquivos:
`115009 - Agenda concluídos.xlsx` vazio e `115009 - Agenda concluídos_001.xlsx`
com o conteúdo (visto no Mesclar). Hipótese a confirmar: o seletor nativo do
Linux cria o arquivo vazio ao confirmar, e `core/save.save_item` não
sobrescreve, então desvia para `_001`. Se for isso, não é só do Mesclar: vale
para toda saída única (`ToolLayout._pick_and_save` → `save_chosen`). O
diálogo já pergunta antes de substituir, então o caminho escolhido nele
deveria ser gravado como está; o “nunca sobrescrever” continua valendo para
“Salvar em output” e para várias saídas na pasta. Conferir no Windows também.

#### 4. Cartões do Início sem corte de texto → S31

Nos cartões do Início, o título sai cortado (“Tratamento...”) e a descrição
corta na 2ª linha mesmo com espaço sobrando no cartão. O título deve quebrar
linha, sem reticências; a descrição deve quebrar e usar o espaço do cartão,
com reticências só quando o texto não couber mais. Hoje `ui/pages/home.py`
fixa `max_lines=1` no título e `max_lines=2` na descrição, ambos com
`ELLIPSIS`. Conferir em janela estreita e larga, nos dois temas.

### Sem ordem definida

| Item | Valor | Custo | Pré-requisito |
|---|---|---|---|
| Revisão completa do código | a definir | a estimar | — |
| OCR: PDF escaneado ou imagem para planilha | a definir | a estimar | — |
| Extrator de CNJ aceitar PDF | a definir | a estimar | — |
| Prévia do resultado expansível e com 15 linhas | a definir | a estimar | — |
| Reordenar antes de recortar | a definir | a estimar | — |
| Prévia com largura de coluna limitada | a definir | a estimar | — |
| Aviso de “Lendo as abas...” não some nem mostra progresso | a definir | a estimar | — |

#### Revisão completa do código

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

#### OCR: PDF escaneado ou imagem para planilha

Ferramenta nova: recebe PDF escaneado ou imagem, sem texto selecionável,
reconhece o texto por OCR e gera `.xlsx` ou `.csv`. O motor de OCR, o peso dele
no instalador e o formato da saída se decidem na sessão. Para aceitar PDF do
Drive, a ferramenta passa `(*SPREADSHEET_MIMES, PDF_MIME)` em `mimetypes` até
`DriveSession.open_from_drive` (o catálogo já tem `PDF_MIME`, S24); imagem pede
MIME novo no catálogo de `shared/drive.py`.

#### Extrator de CNJ aceitar PDF

O extrator de CNJ passa a aceitar PDF com texto selecionável, lendo somente o
texto, sem OCR. A leitura deve cobrir CNJ quebrado entre linhas. PDF ou página
sem texto gera aviso, para não parecer que não há CNJ. Um PDF real de 1852
páginas, convertido por fora com `pdftotext`, mostrou dois cuidados: aguentar
arquivo grande (107 MB, 185 mil linhas de texto) e CNJ fora do padrão na origem,
com dígito faltando, que o extrator ignora sem avisar. Para o PDF vir do Drive,
a ferramenta passa `(*SPREADSHEET_MIMES, PDF_MIME)` em `mimetypes` até
`DriveSession.open_from_drive`; o filtro do Picker e a recusa antes de baixar
já respeitam a lista (S24).

#### Prévia do resultado expansível e com 15 linhas

Com a janela em meia tela, o painel “3. Resultado” fica pequeno demais para a
prévia da planilha de saída. Acrescentar a opção de expandir a prévia, como o
botão de tela cheia (`FULLSCREEN`/`FULLSCREEN_EXIT`) que o Mesclar já tem em
`ui/pages/merge.py`, valendo para todas as ferramentas que usam o
`result_panel`. A prévia passa a mostrar só as 15 primeiras linhas (hoje
`MAX_ROWS = 100` em `ui/components/preview_table.py`).

#### Reordenar antes de recortar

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

#### Prévia com largura de coluna limitada

Na prévia, uma coluna de texto longo (ex.: `DESCRIÇÃO`) estica a célula por
todo o conteúdo e a tabela fica impossível de ler. Limitar a largura das
colunas em `ui/components/preview_table.py` e cortar com reticências só na
prévia; a célula da planilha de saída não muda. Combina com o item “Prévia do
resultado expansível e com 15 linhas” e pode entrar na mesma sessão.

#### Aviso de “Lendo as abas...” não some nem mostra progresso

Clicar em “Executar” enquanto as abas carregam mostra “Lendo as abas...” no
painel de resultado, mas o aviso fica lá depois que a leitura termina, sem
dizer que acabou e sem progresso. Visto num plugin, mas o aviso sai de
`ToolLayout._run` (`ui/components/tool_layout.py`), comum a todas as
ferramentas e aos plugins; o Mesclar tem outro em `ui/pages/merge.py`.
Decidir na sessão: limpar o aviso (ou executar sozinho) quando a leitura
terminar e mostrar o andamento da leitura.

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
- Drag & drop real de arquivos — só entra se migrar para PySide6 ou houver hook
  Windows-only.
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

# Roadmap atual

Ciclo ativo: **0010 — Drive e ajuda no app**. Objetivo: escolher arquivos do
Drive sem consentimento repetido (ADR 0026) e explicar o app dentro dele. Os
ciclos fechados estão em [`README.md`](README.md), nesta mesma pasta.

## Sessões

Estado: `[ ]` pendente · `[~]` em andamento · `[x]` concluída. Ao concluir,
a linha recebe entrega e aceite e a spec sai de `docs/sessions/`.

| Sessão | Entrega | Aceite | Estado |
|---|---|---|---|
| S24 | Picker JavaScript do Drive no navegador, com o token do login (ADR 0026) | — | [ ] |

A S24 abre o ciclo
([spec](../sessions/S24-seletor-do-drive.md)). As próximas sessões saem do
backlog abaixo, na ordem que o dono definir.

## Backlog

Valor e custo ainda não foram definidos pelo dono: ficam como "a definir"
e "a estimar". A ordem do ciclo segue a lista anterior e o dono pode trocá-la.

### Do ciclo, em ordem

| # | Item | Valor | Custo | Pré-requisito |
|---|---|---|---|---|
| 1 | Picker do Drive só com planilhas | a definir | a estimar | S24 (mesmo Picker; pode entrar nela) |
| 2 | Credenciais do Google no build | a definir | a estimar | S24 |
| 3 | Sobre o app | a definir | a estimar | — |
| 4 | Ajuda ( i ) em cada ferramenta | a definir | a estimar | — |

#### 1. Picker do Drive só com planilhas

Hoje o Picker de abrir aceita qualquer arquivo (vídeo, `.rar`, `.zip`…). Ele
deve mostrar e deixar escolher só planilhas (`.xlsx`, `.xls`, `.csv` e Planilha
Google), com as pastas visíveis para navegar. O Picker de desktop
(`shared/drive_pick.py`) já usa o parâmetro `mimetypes` na escolha de pasta;
falta passar a lista de MIME de planilha na escolha de arquivo e conferir que
as pastas continuam navegáveis. No Picker JS (S24) o equivalente é
`DocsView.setMimeTypes`. Rede de segurança: rejeitar com aviso o arquivo
escolhido que não for planilha, antes de baixar.

#### 2. Credenciais do Google no build

O build não embute o cliente OAuth: quem recebe o instalador teria de importar
o JSON. Embutir cliente, API key e número do projeto no build, sem commitar
nada, antes de distribuir para terceiros (ADR 0026).

#### 3. Sobre o app

Mostrar o número da versão, os créditos, a licença e o link para o repositório
no GitHub. O menu hambúrguer saiu na S21a; o lugar (painel de perfil ou rodapé
da sidebar) se decide na sessão.

#### 4. Ajuda ( i ) em cada ferramenta

Botão ( i ) em cada ferramenta que abre uma página web local explicando o uso
(a UI) e a lógica aplicada por trás. Tema Dracula e Alucard, acompanhando o
escuro e o claro do app, com animação de cara tecnológica e transições.

Quando virar sessão, segue as [regras de design](../rules/regras-de-design.md):
galeria de opções antes de escolher e pergunta sobre movimento constante.

### Sem ordem definida

| Item | Valor | Custo | Pré-requisito |
|---|---|---|---|
| Revisão completa do código | a definir | a estimar | — |
| Plugin instalado como cartão no Início | a definir | a estimar | — |
| OCR: PDF escaneado ou imagem para planilha | a definir | a estimar | — |
| Extrator de CNJ aceitar PDF | a definir | a estimar | — |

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

#### Plugin instalado como cartão no Início

Hoje o plugin instalado só aparece dentro da área “Plugins”. Cada plugin
válido deve virar também um cartão na tela inicial, igual aos das ferramentas
nativas, que abre direto a ferramenta. O cartão é do plugin, não da área
“Plugins”, que continua só no rodapé da sidebar. Hoje o `home.py` monta os
cartões uma única vez, a partir do `TOOLS` fixo; eles precisam passar a
acompanhar a instalação e a remoção sem reiniciar o app. O cartão sai do
manifesto, sem importar o código do plugin na abertura (ADR 0024).

#### OCR: PDF escaneado ou imagem para planilha

Ferramenta nova: recebe PDF escaneado ou imagem, sem texto selecionável,
reconhece o texto por OCR e gera `.xlsx` ou `.csv`. O motor de OCR, o peso dele
no instalador e o formato da saída se decidem na sessão.

#### Extrator de CNJ aceitar PDF

O extrator de CNJ passa a aceitar PDF com texto selecionável, lendo somente o
texto, sem OCR. A leitura deve cobrir CNJ quebrado entre linhas. PDF ou página
sem texto gera aviso, para não parecer que não há CNJ. Um PDF real de 1852
páginas, convertido por fora com `pdftotext`, mostrou dois cuidados: aguentar
arquivo grande (107 MB, 185 mil linhas de texto) e CNJ fora do padrão na origem,
com dígito faltando, que o extrator ignora sem avisar.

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
- Verificação do sistema de plugins com o plugin de Vínculo — só vira sessão
  quando o dono avisar que terminou o plugin no `xl_U-Plugins`.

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
- Migrar a stack para PySide6 ou embutir webview só para ter seletor de arquivos
  — preterido no ADR 0025.
- Seletor do Drive em Flet e escopo `drive`/`drive.readonly` — exigiriam escopo
  restrito e verificação anual; ver ADR 0026.

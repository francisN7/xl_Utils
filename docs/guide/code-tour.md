# Code tour — como ler o código

**O que responde:** por onde começar, em que ordem ler cada camada e onde mexer
para cada tipo de mudança. **O que não responde:** a arquitetura em detalhe
(ver [`../reference/architecture.md`](../reference/architecture.md)), a UI (ver
[`ui.md`](../reference/ui.md)) nem o porquê das decisões (ver [`../adr/`](../adr/)).

## Antes de começar

```bash
uv sync
uv run pytest
uv run xl-utils
```

Abra uma ferramenta e execute uma planilha pequena. O tour faz mais sentido
depois de ver o fluxo funcionando uma vez.

## Mapa em uma tela

```text
app.py                          monta a janela e a navegação
└─ ui/pages/registry.py         lista as ferramentas
   └─ ui/pages/<ferramenta>.py  conecta a página ao controller
      └─ ui/components/tool_layout.py
         │                      monta a tela; tool_inputs → tool_run → tool_save/tool_drive_save
         └─ controllers/<ferramenta>.py
            │                   orquestra leitura, seleção e SaveItem
            └─ core/tools/all_str.py
               │                leitura segura + remoção de emojis
               ├─ core/io.py    lê/grava cada formato
               ├─ core/mime.py  descobre o formato real
               ├─ core/tools/sheets.py  filtra as abas escolhidas
               └─ core/tools/<regra>.py regra pura da ferramenta
                  └─ core/save.py          grava só depois da escolha

core/plugins/                   manifesto e pacote .tar.xz, sem Flet
  manifest.py                   parse_manifest; reexporta o modelo
  api_version.py                versão da API e SemVer (base, sem ciclo)
  manifest_model.py             dataclasses e limites do manifesto
  manifest_fields.py            leitores de campo do TOML
  manifest_options.py           [[options]], uma função por tipo
  package.py                    fachada do pacote .tar.xz
  sidecar.py                    SHA-256 e sidecar
  package_rules.py              limites e regras de entrada
  archive.py                    inspeção e extração em streaming
  build.py                      empacotamento
shared/plugins/install.py       instala, descobre e remove plugins
shared/plugins/loader.py        importa lib/ sob demanda
shared/plugins/reader.py        request.reader: lê pelo pipeline all_str
controllers/plugins.py          monta o request e valida o resultado
ui/pages/plugins.py             área: lista, instala, atualiza e remove
ui/components/plugin_cards.py   cartões e diálogos da área Plugins
ui/pages/plugin_tool.py         página declarativa montada do manifesto
ui/components/plugin_page.py    corpo desenhado pelo plugin ([ui] page)
ui/plugin_events.py             contém exceção em controle de plugin
```

## As paradas

### 1. Shell e navegação — `src/xl_utils/app.py`

`main` monta a sidebar, o hub e o conteúdo. Antes de qualquer controle, lê o
tema de `shared/settings.py` e chama `theme.apply(mode)`; `show(page_id)` troca
a página pelo `id` e `TOOLS`, em `ui/pages/registry.py`, é a única lista de
ferramentas. Para
entender por que a sidebar não é `NavigationRail`, leia o ADR 0003.

**Observe:** o estado de cada ferramenta vive em `ui/state.py`, não na página.

### 2. Ciclo de uma ferramenta — `ui/components/tool_layout.py`

O `ToolLayout` só monta a tela e compõe os controladores, que falam entre si
pelo layout: `InputController` (`tool_inputs.py`: arquivos, formato e abas),
`RunController` (`tool_run.py`), `SaveController` (`tool_save.py`) e
`DriveSaveFlow` (`tool_drive_save.py`); o estado ocupado único (`run`, `save`,
`pick`), o log e o diagnóstico ficam em `ToolBusy` (`tool_busy.py`). A etiqueta
de situação do cabeçalho é `ui/components/tool_badge.py`: a regra pura
`badge_state` escolhe o texto, e o layout a acerta a cada redesenho. O pedido
de menos movimento do sistema é lido em `ui/motion.py`.

`RunController._run` é o coração: valida o `ToolState`, chama `check_formats`, bloqueia
formato não identificado e entrega o handler a `_execute_async`. Com página, o
trabalho vai para `asyncio.to_thread`; sem página, roda no próprio loop. Os
marcos de `shared/progress.py` e as etapas dos controllers voltam por uma fila
e atualizam barra, texto e log no loop. Enquanto um arquivo roda, a barra fica
indeterminada; entre arquivos, ela avança. O botão vira “Cancelar” durante a
execução e aciona o `CancelToken` entregue ao handler. A gravação fica em
`SaveController._save_clicked`/`_pick_and_save`, que só gravam depois da escolha.

**Observe:** `InputController.check_formats` é o gate de formato; ele não renomeia o arquivo.
`_fail` separa `WorkbookReadError`, `ValueError` e falha inesperada. Nenhum
`update` de UI parte da thread de trabalho: `ResultPanel` e `PreviewTable` usam
o dispatcher do loop. O `ResultPanel` (`result_panel.py`) guarda o estado
(`PanelKind`; todo `set_*` passa por `_apply_state`) e compõe partes que não
chamam `update()`: `StatusHeader` (`result_status.py`: ícone, status e
progresso), `SaveActions` (`result_actions.py`: salvar, caminho e abrir) e
`LogSection` (`result_log.py`: log, diagnóstico e copiar).

### 3. Uma página — `ui/pages/all_str.py`

A página só coleta a entrada, chama o controller e mostra o resultado. Em
ferramentas de lote, `run_each` (`ui/pages/batch.py`) roda o controller arquivo
por arquivo, confere o `CancelToken` entre eles e passa o reporter; o mesmo
módulo junta logs e prévias. Os controllers abrem cada arquivo com
`load_selected` (`controllers/loading.py`), que fixa a ordem do log. Assim as etapas viram log ao vivo sem a página conhecer os detalhes
de leitura e cálculo.

**Observe:** nenhuma regra de planilha mora aqui.

### 4. Controller — `controllers/all_str.py`

`run_all_str` recebe o caminho, as abas escolhidas e o reporter, chama
`prepare_workbook`, filtra com `filter_sheets` e devolve `AllStrOutcome` com
`SaveItem` e `RunLog`. As etapas são registradas com `reporter.note(...)`: vão
para o log final e aparecem durante a execução. Os demais controllers seguem o
mesmo desenho: `CnjOutcome`, `CutOutcome` e `MergeOutcome`.

**Observe:** nada é gravado; o controller devolve dados em memória.

### 5. Leitura segura — `core/tools/all_str.py`

`prepare_workbook` é a porta de entrada de todas as ferramentas. Ele lê com
`dtype=str`, aplica `remove_emojis` célula a célula (texto ASCII passa direto)
e, só no CSV, tenta um leitor alternativo quando a leitura normal falha. O arquivo original nunca é tocado.

**Observe:** a leitura distingue “falhou” de “leu errado”. CSV com `;` e HTML com
cabeçalho de dois níveis são tratados em `core/io.py`; `.xls` não tem leitor
alternativo e falha com mensagem clara.

### 6. Formatos — `core/io.py` e `core/mime.py`

`mime.resolve_suffix` decide o leitor pelo conteúdo; `check_format` alimenta o
aviso da UI. Em `io.read_workbook`, cada formato tem seu caminho: openpyxl
(`.xlsx`/`.xlsm`), calamine (`.xls`), CSV com separador/encoding detectados e
HTML com duas passadas de converters.

**Observe:** `keep_default_na=False` mantém `NA`, `N/A` e `NULL` como texto;
célula vazia vira `""`. `read_headers` lê só o necessário para a UI.

### 7. Regras puras — `core/tools/`

- `sheets.py`: `filter_sheets` e `default_selection`.
- `cnj.py`: regex com lookarounds, normalização e `summarize_cnjs` em uma passada.
- `cut.py`: `split_frame`/`split_workbook` e `split_frame_by_parts`/
  `split_workbook_by_parts`, sem tocar no disco.
- `merge.py`: `ColumnRef`/`ColumnGroup`, `move_column`, `reconcile_groups` e
  `merge_sheets`; o resultado abre com `ORIGEM` (`stem - aba`) e `LINHA_ORIGEM` (linha de dados
  numerada no total, com zeros à esquerda).

**Observe:** nenhum módulo daqui importa Flet ou abre diálogo.

### 8. Saída — `core/save.py` e `core/paths.py`

`SaveItem` guarda o nome sugerido, as abas e a pasta `output/` da origem.
`save_chosen` grava um arquivo ou vários em uma pasta; `save_to_output` usa o
atalho. Saída única pelo diálogo substitui o arquivo escolhido (o Flet o cria
vazio ao confirmar); no resto, `paths.unique_path` resolve colisão
(`saida_001.xlsx`) e
`safe_file_part` prepara nome de arquivo a partir do nome da aba. Para o Drive,
`io.dump_workbook` gera o `.xlsx` em memória e `paths.free_name` escolhe um nome
livre na pasta remota com a mesma convenção.

**Observe:** `SaveError` embrulha qualquer falha; a prévia não é apagada.

### 9. Plugins — `shared/plugins/` e `ui/pages/plugins.py`

`install.py` valida, promove e apaga pacotes sem importar código. `loader.py` é
o único ponto que importa `lib/`: cria um pacote sintético em `sys.modules`
(imports relativos funcionam; `sys.path` não muda), confere a assinatura de
`run` e guarda o módulo em cache até instalar ou remover. `controllers/plugins.py`
monta o `PluginRequest` (com o `WorkbookReader` de `reader.py`, que lê cada
livro uma vez por `prepare_workbook`), chama `run` e valida o `PluginResult`.

Na UI, `PluginsPage` lista manifestos e pastas inválidas, instala pelo seletor
(confirma permissões antes) e remove com aviso sobre `data/`; guarda a página
de cada plugin (`tool_page`) e avisa o app por callbacks (`on_open`, `on_back`,
`on_change`). O `app.py` mostra essa página fora da área e refaz os cartões do
`HomePage` a cada mudança (ADR 0036). `plugin_tool.py`
monta o `ToolLayout` a partir de `[ui]`/`[[options]]` e converte os controles
com `core/plugins/page.py`. Com `[ui] page`, o corpo vem de
`ui/components/plugin_page.py`, montado quando a página fica à vista (ADR 0044).

**Observe:** abrir a área, listar e montar a página não importam `lib/`; só o
primeiro Executar importa. Falha de import vira erro na página, não derruba o
app — plugin é código confiável, sem sandbox.

### 10. Drive — `shared/` e `ui/drive.py`

`drive_auth.py` e `accounts.py` cuidam do OAuth e das contas;
`drive_web_pick.py` faz o Picker JavaScript (página efêmera em `127.0.0.1` com o
token da conta) e `drive_pick.py`, o Picker de desktop usado sem API key;
`DriveService.pick` (`drive_service.py`) escolhe entre os dois; `drive.py` é o cliente REST (leitura,
`files.create` multipart, nomes livres e `webViewLink`); `drive_cache.py` grava
a cópia local e o manifesto de origem; `drive_store.py` guarda as pastas
autorizadas por conta; `profiles.py` guarda o apelido e a foto (PNG 256 px)
de cada conta. `drive_service.py` tem a regra de I/O (abrir, pasta, gravar);
`ui/drive.py` é o estado compartilhado e o `DriveSession.save_to_drive` chama o
serviço fora da UI thread. `ToolLayout` decide entre
“Salvar em output/” e “Salvar no Drive” e mostra o diálogo de concessão.

**Observe:** nada de token em log ou mensagem; a pasta só é concedida uma vez e
nada é sobrescrito.

### 11. Testes — `tests/`

| Arquivo | Prova que… |
|---|---|
| `test_formats.py` | os quatro formatos leem texto, cabeçalhos, `NA` e CSV com `;` |
| `test_all_str.py` | o pipeline remove emojis e preserva zeros/quebras |
| `test_cnj.py` | a regex não pega CPF e a deduplicação ordena |
| `test_cut.py` | o recorte mantém o resto e nomes seguros |
| `test_merge.py` | ordem, `ORIGEM`, lacunas e colunas repetidas |
| `test_save.py` | nada é gravado antes da escolha e o lote usa pasta |
| `test_format_check.py` | conteúdo vence o nome e `.xlsm` não é divergência |
| `test_progress.py` | contagem, log ao vivo, token e cancelamento entre arquivos |
| `test_layout.py` | o layout alterna cartões e preserva o estado do quadro |
| `test_layout_busy.py` | estado ocupado único (executar, salvar, escolher pasta) e Cancelar da pasta |
| `test_layout_inputs.py` | painel parado, `InputError`, handler sem resultado e seleção de abas por caminho |
| `test_result_panel_s41c.py` | paleta sem hex repetido, log final no loop, últimas linhas e clipboard |
| `test_merge_page.py` | a tela cheia preserva grupos, seleção e ordem |
| `test_theme.py` | contraste e troca de tema sem perder a estrutura |
| `test_settings.py` | a preferência de tema persiste e cai no escuro |
| `test_ui_state.py` | trocar o arquivo reseta o resultado sem perder opções |
| `test_integration.py` | as ferramentas de lote rodam nos quatro formatos |
| `test_drive_api.py` | metadados, download, export, multipart e erro de pasta |
| `test_drive_pick.py` | Picker de desktop: arquivo, pasta, filtro, PKCE/`state` e cancelamento |
| `test_drive_web_pick.py` | config do Picker JS, página, nonce, Host, cancelar, timeout e token fora de log |
| `test_drive_session.py` | login, contas, leitura e cópia no cache |
| `test_drive_write.py` | gravação, sufixo `_001`, pasta e diálogo de concessão |
| `test_layers.py` | contrato de camadas por `ast`: imports proibidos e ciclos |
| `test_plugin_loader.py` | import sob demanda, pacote sintético e erros isolados |
| `test_plugin_events.py` | exceção em controle de plugin, com `Session` real do Flet |
| `test_plugin_page.py` | tipos de opção, defaults, validação e permissões |
| `test_plugin_page_host.py` | página desenhada pelo plugin: manifesto, montagem e erros |
| `test_plugins_ui.py` | lista, instalar/remover, execução e falha de import |
| `test_plugins_busy.py` | uma ação por vez na pasta de plugins (clique duplo, remover durante instalação) |
| `test_plugin_examples.py` | os exemplos dos docs empacotam e executam |
| `test_core.py` | ida e volta de leitura e gravação no core |
| `test_sheets.py` | `filter_sheets` e a seleção padrão por ferramenta |
| `test_all_str_bulk.py` | 1.000 linhas fictícias passam pelo pipeline sem perder nada |
| `test_save_split.py` | aba acima de `ROW_LIMIT` sai em `_parte1`, `_parte2`… |
| `test_log.py` | `RunLog` e o diagnóstico sem conteúdo de célula |
| `test_app_args.py` | `--web` e `--port` do app |
| `test_home.py` | cartões do Início (nativas e plugins) e o e-mail curto |
| `test_sidebar_navigation.py` | navegação por `id` e Plugins no rodapé |
| `test_sidebar_icon.py` | ícone do app no dev, no executável e na janela |
| `test_top_menu.py` | painel de perfis: abrir, trocar, sair e engrenagem |
| `test_file_input_drive.py` | botão do Drive ao lado da dropzone |
| `test_accounts.py` | contas, conta selecionada e cofre (DPAPI ou chaveiro) |
| `test_drive_auth.py` | importação do cliente OAuth e login sem vazar segredo |
| `test_drive_flow.py` | login de ponta a ponta contra um Google falso |
| `test_embed_credentials.py` | credenciais só na cópia do build, sem valor em saída |
| `test_config_models.py` | os modelos de `configs/` no Git seguem vazios |
| `test_no_secrets.py` | nenhum arquivo versionado tem credencial com formato real |
| `test_drive_cache.py` | cópia local do Drive com nome seguro e limpeza |
| `test_profiles.py` | apelido e foto em `drive/profiles/` |
| `test_plugin_manifest.py` | validação pura do `plugin.toml` |
| `test_plugin_package.py` | inspeção, hash, extração e empacotamento |
| `test_plugin_install.py` | instalação atômica, descoberta e remoção |
| `test_plugin_controller.py` | request montado pelo host e resultado validado |
| `test_plugin_reader.py` | `request.reader` igual às ferramentas nativas |
| `test_plugin_cli.py` | o CLI de autoria de ponta a ponta |

## Onde mexer para…

| Quero… | Vá a |
|---|---|
| suportar um formato novo | `core/mime.py` + `core/io.py` + teste em `test_formats.py` |
| criar uma ferramenta | `core/tools/<nova>.py` + controller + página + `ui/pages/registry.py` |
| criar ou validar um plugin | `docs/plugins/` + `core/plugins/` + `shared/plugins/` |
| mudar a área Plugins ou a página declarativa | `ui/pages/plugins.py` + `plugin_tool.py` + `controllers/plugins.py` |
| mudar o carregamento de plugin | `shared/plugins/loader.py` + teste em `test_plugin_loader.py` |
| mudar a leitura de texto/emojis | `core/tools/all_str.py` + `core/text.py` |
| mudar nome de arquivo de saída | `controllers/cut.py` ou `core/paths.py` |
| mudar a tela de salvar | `ui/components/result_actions.py` + `ui/components/tool_save.py` + `core/save.py` |
| mudar a gravação no Drive | `shared/drive.py` + `drive_service.py` + `drive_web_pick.py` + `drive_store.py` + `ui/drive.py` + `ui/components/tool_drive_save.py` |
| mudar a regra do merge | `core/tools/merge.py` |
| mudar a regra do recorte | `core/tools/cut.py` + `controllers/cut.py` + `ui/pages/cut.py` |
| mudar o aviso de formato | `core/mime.py` + `ui/components/tool_inputs.py` |
| mudar a barra de progresso | `shared/progress.py` + `ui/components/result_status.py` |
| mudar o log ao vivo ou o cancelamento | `shared/progress.py` + `ui/components/tool_run.py` + páginas |
| mudar o painel de perfis, a foto ou o apelido | `ui/components/top_menu.py` + `account_settings.py` + `account_label.py` + `shared/profiles.py` |
| mudar o Sobre ou a versão no rodapé | `shared/about.py` + `ui/components/about_dialog.py` + `ui/components/sidebar.py` |
| mudar tema ou preferência salva | `ui/theme.py` + `shared/settings.py` + `ui/components/sidebar.py` |
| mudar o Início ou a navegação | `ui/pages/home.py` + `ui/pages/registry.py` + `app.py` |
| mudar o login ou as contas do Drive | `shared/drive_auth.py` + `shared/accounts.py` + `shared/drive_service.py` + `ui/drive.py` + teste em `test_drive_flow.py` |
| mudar o limite de linhas por arquivo | `core/save.py` (`ROW_LIMIT`, `split_item`) + teste em `test_save_split.py` |
| mudar o CLI de plugins | `plugin_cli.py` + teste em `test_plugin_cli.py` |
| acrescentar um módulo | o módulo + uma linha em `architecture.md` → **Mapa dos módulos** (o check cobra) |

## Invariantes

- `core/` não importa Flet, não abre diálogo e não imprime.
- Toda ferramenta lê por `prepare_workbook`, antes da regra específica.
- A leitura é texto (`dtype=str`) e preserva zeros, CNJ, quebras e `NA`.
- O arquivo do usuário nunca é renomeado nem alterado.
- Nada é gravado antes da escolha; `SaveItem` vive em memória.
- Erros de leitura e escrita são tipados (`WorkbookReadError`, `SaveError`).
- A UI só é atualizada no loop da página; a thread de trabalho usa fila.

## Limites conhecidos

Estão em [`architecture.md` → **Limites conhecidos**](../reference/architecture.md#limites-conhecidos).

# Arquitetura

**O que responde:** camadas, fluxo de dados, leitura segura, detecção de
formato e convenções do core. **O que não responde:** a interface (ver
`ui.md`) nem o porquê das decisões (ver `../adr/`). Para uma ordem de leitura
guiada, comece pelo [`guide/code-tour.md`](../guide/code-tour.md).

## Camadas

| Camada | Pasta | Regra |
|---|---|---|
| Core | `src/xl_utils/core/` | Regra pura, sem Flet, sem diálogo, sem `print`. |
| Controllers | `src/xl_utils/controllers/` | Orquestra o core e devolve dados em memória. |
| UI | `src/xl_utils/ui/` | Coleta entrada, executa em segundo plano e exibe resultado; não contém regra. |
| Shared | `src/xl_utils/shared/` | Log, diagnóstico, progresso, abertura de pasta, contas, pastas do Drive e plugins. |

Uma ferramenta = um módulo em `core/tools/` + um controller + uma página.

```mermaid
flowchart LR
    subgraph UI["ui/ — Flet"]
        pages["pages/ + registry.py"]
        components["components/ (ToolLayout, painéis, menu)"]
        drive_ui["drive.py (DriveSession)"]
    end
    subgraph CTRL["controllers/"]
        tools_ctrl["all_str · cnj · cut · merge · pdf_xlsx"]
        plugins_ctrl["plugins.py"]
    end
    subgraph CORE["core/ — regra pura, sem Flet"]
        io["io · mime · pdf · paths · text · save"]
        rules["tools/ (all_str, sheets, cnj, cut, sort, merge)"]
        contract["plugins/ (manifesto, pacote, página)"]
    end
    subgraph SHARED["shared/ — serviços"]
        infra["log · progress · settings · system"]
        drive["accounts · drive* · profiles"]
        plug["plugins/ (install, loader, reader, api)"]
    end
    pages --> components --> CTRL
    tools_ctrl --> rules --> io
    plugins_ctrl --> plug --> contract
    plug --> rules
    components --> infra
    drive_ui --> drive
    components --> drive_ui
    drive --> io
```

As setas mostram quem importa quem: `core/` não importa ninguém de fora dele;
`shared/` pode usar o core (o `reader` dos plugins lê pelo `prepare_workbook`);
a UI é a única camada que conhece o Flet. O teste `tests/test_layers.py`
verifica isso por `ast` (ADR 0002): `core` sem `shared`/`controllers`/`ui`,
`controllers` e `shared` sem `ui` e sem Flet, e sem ciclos em tempo de execução.

## Mapa do core

| Módulo | Papel | Superfície principal |
|---|---|---|
| `core/io.py` | lê e grava cada formato | `read_workbook`, `read_html_tables`, `list_sheets` (PDF → `PDF_SHEET`), `read_headers`, `save_workbook`, `dump_workbook` |
| `core/mime.py` | decide o formato pelo conteúdo | `detect_suffix`, `resolve_suffix`, `check_format`, `FormatCheck`, `PDF_ACCEPTED`, `IMAGE_SUFFIXES`, `OCR_ACCEPTED`, `picker_suffixes`, `picker_label` (seletor) |
| `core/errors.py` | erros tipados do core | `InputError` (entrada recusada), `WorkbookReadError` (leitura) |
| `core/pdf.py` | texto de PDF página a página (pypdfium2, sem OCR) | `iter_pdf_pages`, `pdf_page_count`, `clean_text`, `PdfPage`, `PdfReadError` |
| `core/ocr.py` | OCR de PDF escaneado e imagem página a página (tesserocr, `por` em `ocr_data/`) | `iter_ocr_pages`, `tessdata_dir`, `image_frames`, `OcrPage`, `OcrError` |
| `core/table/words.py` | palavras com caixa, do PDF textual e do OCR (um motor por arquivo) | `Word`, `pdf_words`, `ocr_words`, `open_word_engine` |
| `core/table/layout.py` | tabela de uma página a partir de palavras: grade, posição, junção de célula | `PageTable`, `OutsideLine`, `grid_table`, `position_table`, `implicit_bounds`, `join_cell`, `drop_excel_band`, `text_only` |
| `core/table/image.py` | pixels da página: endireitar, achar as linhas da grade e apagá-las (único com numpy de imagem) | `deskew`, `grid_lines`, `erase_lines` |
| `core/table/page.py` | uma página vira tabela: imagem com OCR ou PDF com texto; grade com recuo para posição | `table_from_image`, `table_from_words` |
| `core/paths.py` | caminhos e nomes seguros | `unique_path`, `free_name`, `default_output_dir`, `safe_file_part` |
| `core/save.py` | grava só depois da escolha | `SaveItem`, `save_chosen`, `save_to_output`, `save_item`, `split_item`, `ROW_LIMIT` |
| `core/text.py` | limpeza de texto e texto de célula | `remove_emojis`, `cell_text` |
| `core/tools/all_str.py` | pipeline de leitura | `prepare_workbook` |
| `core/tools/sheets.py` | seleção de abas | `filter_sheets`, `default_selection` |
| `core/tools/cnj.py` | regra do CNJ | `extract_cnjs`, `extract_cnjs_wrapped`, `extract_near_cnjs`, `normalize_cnj`, `summarize_cnjs`, `PdfCnjCollector` |
| `core/tools/pdf_xlsx.py` | PDF ou imagem inteiros viram tabela, página a página (texto direto; OCR quando precisa), emendada e com o texto de fora | `iter_page_tables`, `PageResult`, `PdfTableCollector`, `pdf_to_tables` |
| `core/tools/cut.py` | regra do recorte | `split_frame`, `split_workbook` |
| `core/tools/sort.py` | ordenação antes do recorte | `SortKey`, `SortKind`, `sort_frame` |
| `core/tools/merge.py` | regra do merge | `ColumnRef`, `ColumnGroup`, `merge_sheets`, `move_column`, `reconcile_groups` |
| `core/plugins/manifest.py` | manifesto de plugin: `parse_manifest` e as tabelas `[plugin]`, `[permissions]`, `[ui]`; reexporta o modelo | `parse_manifest`, `PluginManifest`, `OptionSpec` |
| `core/plugins/api_version.py` | versão da API (`API_*`, retiradas) e SemVer; base da cadeia, sem importar a validação | `API_VERSION`, `api_label`, `parse_semver` |
| `core/plugins/manifest_model.py` | modelo tipado e limites de tamanho do manifesto | `PluginManifest`, `OptionSpec`, `MAX_*` |
| `core/plugins/manifest_fields.py` | leitores de campo (tabela, texto, chave, booleano) | `read_table`, `required_text`, `read_key` |
| `core/plugins/manifest_options.py` | `[[options]]`, uma função por tipo | `parse_options` |
| `core/plugins/package.py` | fachada do pacote `.tar.xz`: só reexporta a superfície pública | `inspect_package`, `extract_package`, `build_package`, `verify_sidecar` |
| `core/plugins/sidecar.py` | SHA-256 e sidecar `.sha256` | `sha256_file`, `write_sidecar`, `verify_sidecar` |
| `core/plugins/package_rules.py` | limites, nomes seguros e conteúdo proibido das entradas | `PackageLimits`, `validate_name`, `check_content` |
| `core/plugins/archive.py` | leitura do `.tar.xz` em streaming: inspeção e extração | `PackageInfo`, `inspect_package`, `extract_package` |
| `core/plugins/build.py` | empacota a pasta de origem com sidecar | `build_package` |
| `core/plugins/screens.py` | telas de plugin e respostas, com validação | `FormScreen`, `ReviewScreen`, `GroupsScreen`, `check_answer` |
| `core/plugins/review.py` | estado da revisão: filtro, busca, páginas, seleção e lote | `ReviewState`, `RowFilter`, `PAGE_SIZE` |
| `core/plugins/groups.py` | estado da confirmação de grupos: linhas tiradas e o que mesclar | `GroupsState` |
| `core/plugins/custom_screen.py` | área livre desenhada pelo plugin (ADR 0043) | `CustomScreen`, `CustomView`, `CustomAnswer`, `ScreenContext` |
| `core/plugins/page.py` | página declarativa | `PageSpec`, `validate`, `coerce`, `describe_permissions` |
| `core/plugins/errors.py` | erros do contrato | `PluginError`, `ManifestError`, `PackageError`, `InstallError` |
| `core/plugins/naming.py` | nomes reservados do Windows (pacote e id) | `WINDOWS_RESERVED`, `is_windows_reserved` |

## Mapa dos módulos

Tudo o que não é core, com o caminho relativo a `src/xl_utils/`. O check de docs
falha se um módulo novo não aparecer aqui ou no code tour.

| Módulo | Papel |
|---|---|
| `__main__.py` | `python -m xl_utils` chama `app.run` |
| `app.py` | shell Flet: sidebar, topo, hub e troca de página (`--web`, `--port`) |
| `plugin_cli.py` | CLI `xl-utils-plugin`: `pack`, `check`, `install`, `list`, `uninstall` |
| `controllers/all_str.py` | pipeline de texto → `AllStrOutcome` |
| `controllers/cnj.py` | extração de CNJ → `CnjOutcome` |
| `controllers/cut.py` | recorte → `CutOutcome` (um `SaveItem` por bloco) |
| `controllers/pdf_xlsx.py` | PDF ou imagem → `PdfXlsxOutcome` (abas `TABELA`/`TEXTO`), com progresso por página e cancelar |
| `controllers/merge.py` | mesclagem → `MergeOutcome`; `inspect_columns` lê só cabeçalhos |
| `controllers/loading.py` | prelúdio único: `load_selected` lê, filtra abas e registra Arquivo → lendo → carregada → Tipo detectado |
| `controllers/plugins.py` | monta o `PluginRequest`, chama `run`, valida o `PluginResult` e define a saída padrão (`save_items_for`) |
| `shared/log.py` | `RunLog` e `build_diagnostics` |
| `shared/progress.py` | `ProgressReporter`, `ProgressEvent`, `CancelToken` |
| `shared/appdata.py` | pasta do app (`app_dir`) e gravação atômica (`write_atomic`, `write_json_atomic`) |
| `shared/settings.py` | preferência de tema em `settings.json` |
| `shared/system.py` | abrir pasta e URL no sistema operacional |
| `shared/about.py` | versão, créditos, licença e endereços do Sobre (repositório, licença, ajuda) |
| `shared/accounts.py` | contas do Drive, cofre do token (DPAPI ou chaveiro) e conta selecionada |
| `shared/drive_auth.py` | cliente OAuth, importação do JSON e login no navegador |
| `shared/drive_pick.py` | Picker de apps desktop (arquivo e pasta), fallback sem API key |
| `shared/drive_web_pick.py` | Picker JavaScript em `127.0.0.1` com o token da conta (ADR 0026) |
| `shared/drive.py` | cliente REST da Drive API (ler, exportar, criar) |
| `shared/drive_cache.py` | cópia local do arquivo aberto e `_origins.json` |
| `shared/drive_service.py` | `DriveService` e `DriveDeps`: escolher, abrir, autorizar pasta e gravar no Drive, fora da UI thread (S41j) |
| `shared/drive_store.py` | pastas concedidas por conta (`folders.json`) |
| `shared/profiles.py` | apelido e foto locais de cada conta |
| `shared/plugins/api.py` | API pública do plugin: `PluginRequest`, `PluginResult`, `ReadError` |
| `shared/plugins/install.py` | instalar, descobrir e remover plugins |
| `shared/plugins/swap.py` | atualiza o plugin preservando `data/` e recupera troca interrompida |
| `shared/plugins/backups.py` | copia a `data/` de um plugin para `backups/` na pasta do app |
| `shared/plugins/loader.py` | importa `lib/` no primeiro Executar |
| `shared/plugins/ui_bridge.py` | canal `request.ui.ask` entre o `run` e a tela |
| `shared/plugins/reader.py` | `WorkbookReader`: leitura dos plugins pelo pipeline nativo |
| `ui/state.py` | `ToolState`, estado de cada ferramenta entre navegações (`start_run`, `fail`) |
| `ui/theme.py` | `Palette` (tokens Dracula/Alucard, acesso `theme.palette.TOKEN`), `apply` e `restyle` |
| `ui/assets.py` | acha `assets/` no dev e no executável |
| `ui/icons.py` | resolve o `[ui] icon` do plugin para um ícone Flet (`extension` se faltar) |
| `ui/drive.py` | `DriveSession`: estado do Drive, login e ocupação; chama o `DriveService` em `to_thread` |
| `ui/pages/registry.py` | `TOOLS` e `FOOTER_PAGES`: a lista do que a navegação mostra |
| `ui/pages/home.py` | `HomePage`: hub com um cartão por nativa e por plugin válido |
| `ui/pages/all_str.py` | página do Tratamento de Texto |
| `ui/pages/cnj.py` | página do Extrair CNJs |
| `ui/pages/cut.py` | página do Recortar Planilha e suas opções |
| `ui/pages/merge.py` | página do Mesclar Planilhas e o quadro de colunas |
| `ui/pages/pdf_xlsx.py` | página do Converter PDF para XLSX |
| `ui/pages/batch.py` | auxiliares das ferramentas de lote |
| `ui/pages/plugins.py` | área Plugins: lista, instala, remove e guarda a página de cada plugin |
| `ui/pages/plugin_tool.py` | página declarativa montada do manifesto |
| `ui/components/tool_layout.py` | `ToolLayout` e `OptionsPanel`: monta a tela de uma ferramenta e compõe os controladores |
| `ui/components/tool_inputs.py` | `InputController`: entradas (simples ou rotuladas), formato real e leitura das abas |
| `ui/components/tool_run.py` | `RunController`: Executar e Cancelar, handler na thread e log final no loop |
| `ui/components/tool_save.py` | `SaveController`: Salvar (seletor nativo) e Salvar em `output/`, fora da UI thread |
| `ui/components/tool_drive_save.py` | `DriveSaveFlow`: Salvar no Drive, conta de origem e concessão de pasta |
| `ui/components/tool_busy.py` | `ToolBusy`: estado ocupado único (`run`/`save`/`pick`), log e diagnóstico |
| `ui/components/overlay_host.py` | `OverlayHost`: área que cobre a página (opções e prévia em tela cheia) |
| `ui/components/option_fields.py` | `labeled_field` e `checkbox_row`: campo com rótulo que quebra linha |
| `ui/components/plugin_questions.py` | `PluginQuestions`: abre a tela pedida pelo plugin, responde, cancela e falha (`ScreenFailed`) |
| `ui/components/plugin_step.py` | `PluginStep`: moldura do passo (trilha, contexto, rodapé) |
| `ui/components/plugin_form.py` | `PluginForm`: campos do `FormScreen` → `FormAnswer` |
| `ui/components/plugin_free_area.py` | `FreeArea` e `HostContext`: caixa da tela desenhada pelo plugin |
| `ui/components/plugin_cells.py` | células e linhas comuns às tabelas de plugin (`read_only`, `row_box`, `minimum`) |
| `ui/components/plugin_review.py` | `PluginReview`: revisão em tabela (busca, filtros, lote, linhas e páginas) |
| `ui/components/plugin_groups.py` | `PluginGroups`: confirmação de grupos (blocos, busca, filtros e páginas) |
| `ui/components/file_input.py` | dropzone, lista de arquivos e botão do Drive |
| `ui/components/sheet_selector.py` | chips de abas, “Todas”/“Limpar” |
| `ui/components/result_panel.py` | `ResultPanel`: estado (`PanelKind`, `_apply_state`) e composição de status, salvar, log e prévia |
| `ui/components/result_status.py` | `StatusHeader`: ícone, status, detalhe e barra de progresso |
| `ui/components/result_stats.py` | `StatsRow`: números em destaque do resultado pronto |
| `ui/components/result_actions.py` | `SaveActions`: Salvar, `output/` ou Drive, caminho gravado, Abrir pasta e Abrir no Drive |
| `ui/components/result_log.py` | `LogSection`: últimas linhas do log, Copiar log e Copiar diagnóstico |
| `ui/components/plugin_cards.py` | cartões, lista vazia e diálogos de instalar e remover da área Plugins (construtores puros, sem `update()`) |
| `ui/components/preview_table.py` | prévia somente leitura |
| `ui/components/sidebar.py` | barra lateral, rodapé e troca de tema |
| `ui/components/top_menu.py` | painel de perfis do Drive |
| `ui/components/account_label.py` | nome, e-mail curto e avatar de uma conta |
| `ui/components/account_settings.py` | diálogo “Configurar conta” |
| `ui/components/about_dialog.py` | diálogo Sobre (versão, créditos, licença, ajuda) |
| `ui/components/client_import.py` | seletor do JSON do cliente OAuth |

Erros tipados: `WorkbookReadError` (leitura) e `InputError` (seleção, opção
ou coluna recusada), ambos em `core/errors.py` e subclasses de `ValueError`,
e `SaveError` (gravação). O contrato de plugins usa `PluginError`, `ManifestError`,
`PackageError` e `InstallError`, com códigos estáveis.

## Plugins

O contrato vive em duas camadas: `core/plugins/` valida o manifesto, o pacote e
as opções sem executar código; `shared/plugins/` instala, descobre, desinstala e
importa o `lib/` sob demanda. `controllers/plugins.py` monta o `PluginRequest`,
chama `run(request)` e valida o `PluginResult`; `ui/pages/plugins.py` lista e
administra, `ui/pages/plugin_tool.py` monta a página declarativa.

A descoberta lê só `plugin.toml`. O import acontece na primeira execução, em
pacote sintético (fora do `sys.path`), e fica em cache por `id`, versão e pasta.
Guia do autor: [`../plugins/README.md`](../plugins/README.md).

## Fluxo de dados

```mermaid
flowchart TD
    A["arquivo escolhido<br/>(local ou cópia do Drive)"] --> B["controller"]
    B --> C["all_str.prepare_workbook<br/>leitura segura + emojis"]
    C --> D["sheets.filter_sheets<br/>abas escolhidas"]
    D --> E["regra em core/tools/"]
    E --> F["SaveItem em memória<br/>(nada gravado)"]
    F --> G["ResultPanel<br/>prévia e “Pronto para salvar”"]
    G --> H{"escolha do usuário"}
    H -->|Salvar / output/| I["core/save.py<br/>grava, divide em _parteN"]
    H -->|Salvar no Drive| J["ui/drive.py → shared/drive_service.py<br/>upload na pasta de origem"]
```

## Leitura segura

As regras de uso (formatos, abas, texto, salvar e garantias) estão na ajuda do
site, [`ajuda.html#comum`](../ajuda.html#comum), fonte única para o usuário (ADR
0034). Esta seção e as próximas descrevem só como o código as cumpre.

Toda ferramenta começa pelo pipeline do `all_str`, sempre antes da regra
específica:

1. lê todas as abas com `dtype=str`;
2. remove emojis com `emoji.replace_emoji`;
3. preserva o texto da célula, inclusive quebras de linha;
4. mantém `NA`, `N/A`, `NULL` e `None` como texto (`keep_default_na=False`);
5. só tenta reparo quando a leitura falha, sem `shell=True`.

Excel é lido com `openpyxl` para `.xlsx`/`.xlsm` e com `calamine` para `.xls`
(pacote `python-calamine`). `core/tools/all_str.py` expõe
`prepare_workbook(path)`, que devolve `{nome_da_aba: DataFrame}` já limpo. As
demais ferramentas importam essa função antes de aplicar a própria regra.
`controllers/all_str.py` orquestra a leitura, monta o `SaveItem` em memória e o
log; `ui/pages/all_str.py` só conecta a página.

CSV não confia na vírgula padrão: o Excel em pt-BR exporta com `;`, e ler com
vírgula transformaria a linha inteira em uma coluna **sem levantar erro**.
`core/io.py` decodifica uma amostra (`utf-8-sig`, depois `cp1252`, depois
`latin-1`) e usa `csv.Sniffer` para escolher entre `,`, `;`, tab e `|`. Se a
leitura rápida falhar, o motor Python infere o separador linha a linha.
`read_headers` usa a mesma rotina com uma amostra curta.

Quando a leitura normal de um `.csv` falha, o pipeline tenta **um** leitor mais
tolerante (`_read_csv_loose`: codificações alternativas e separador inferido
linha a linha). Os demais formatos não têm leitor de fato diferente (o pandas já
lê o xlsx com `openpyxl` somente leitura e o HTML com `lxml` e depois `bs4`; o
`.xls` só tem o calamine), então a falha sobe direto com a causa original
(ADR 0004, adendo da S41b). Tudo vira `WorkbookReadError`; nunca renomeia nem
altera o arquivo do usuário.

O objetivo é não perder zeros à esquerda, CNJ/CPF e valores que o Excel
converteria em notação científica. A ferramenta “Tratamento de texto” também
expõe esse pipeline sozinha, para conversão e reparo explícitos. O `read_html`
do pandas não aceita `dtype`; para HTML, a leitura faz uma segunda passada com
converters nas **chaves reais** das colunas — inclusive tuplas de cabeçalho em
dois níveis — e só depois achata o cabeçalho (`Grupo - cod`) com desempate
`_2`. Assim `000123` continua texto.

## Seleção de abas

`core/io.list_sheets(path)` devolve os nomes na ordem do arquivo. Excel lê só os
metadados com `pd.ExcelFile` e o engine do formato real; CSV devolve
`["Planilha1"]`; HTML precisa ser lido, porque cada tabela vira `PáginaN`.
Falha de leitura sobe como `ValueError` com o nome do arquivo.

`core/tools/sheets.filter_sheets(sheets, selected)` mantém apenas as abas
escolhidas, na ordem original e com os mesmos nomes. `None` significa todas;
conjunto vazio ou nome inexistente levanta `ValueError`.
`default_selection` define o padrão conforme a ferramenta: no lote (texto, CNJ
e recorte) todas as abas de todos os arquivos; no merge, a primeira de cada um.
Ver ADR 0006.

A seleção vive em `ToolState.sheet_names` e `ToolState.selected_sheets`, por
arquivo; trocar a lista de arquivos recarrega os nomes e reaplica o padrão. Os
controllers recebem `selected` e filtram logo depois do `prepare_workbook`,
antes da regra da ferramenta.

## Lote de arquivos

Texto, CNJ e recorte aceitam vários arquivos. A página monta a lista de
`(origem, abas)` com `ui/pages/batch.py` e `run_each` chama o controller uma vez
por arquivo (o CNJ pode parar dentro de um PDF: o log parcial entra, a lista
não); a página junta logs e prévias. Cada `SaveItem` carrega o `output/` da própria origem
para o atalho “Salvar em output/”; o destino escolhido no seletor vence. O merge
continua sendo o único que produz uma saída única. Ver ADR 0006 e ADR 0008.

## Detecção de formato

`core/mime.py` usa `puremagic` no conteúdo e nunca renomeia o arquivo do
usuário. Quando o detectado é genérico (`.txt`) e a extensão original é
suportada, a extensão original vence. Formatos: `.xlsx`, `.xlsm`, `.xls`,
`.csv`, `.html` e `.htm`; `.pdf` só onde a ferramenta passa `PDF_ACCEPTED`
(Extrair CNJs). `check_format` e `resolve_suffix` recebem esse conjunto
(`accepted`); fora dele, o PDF fica “não identificado”.

`check_format` devolve um `FormatCheck` imutável com o tipo detectado, a
extensão declarada, o tipo efetivo de leitura e os estados `identified` e
`diverges`. A UI mostra `conteúdo: .xlsx · nome: .xls` somente quando dois
formatos suportados divergem. Formatos equivalentes (`.xlsx`/`.xlsm` e
`.htm`/`.html`) não contam como divergência, porque usam o mesmo leitor.
`ToolLayout._run` bloqueia antes de ler quando `identified` é falso, mostra
“Não foi possível identificar o formato” e registra o motivo no log e no
diagnóstico. A leitura continua usando `resolve_suffix`, então o conteúdo vence
o nome sem tocar no arquivo.

## Saída

Os controllers não gravam: cada execução devolve `SaveItem` com o nome sugerido,
as abas em memória e a pasta `output/` da origem. `core/save.py` concentra a
gravação depois da escolha: `save_chosen` grava um item no arquivo escolhido ou
vários na pasta escolhida; `save_to_output` usa o atalho. Com vários itens, um
destino que existe e não é pasta é recusado com `SaveError`, em vez de virar uma
pasta com nome de arquivo. Com um item, o caminho do diálogo é gravado como
está (`save_workbook(..., overwrite=True)`), porque o diálogo do sistema já
confirmou e o Flet cria o arquivo vazio ao confirmar; o vazio que não recebe o
livro (partes, nome sem `.xlsx`) é apagado. `output/`, pastas e partes nunca
sobrescrevem. `SaveError` embrulha qualquer falha de escrita sem
apagar a prévia.

`core/paths.py` cria a pasta e devolve um nome livre (`saida_001.xlsx`).
`core/io.py` grava todas as abas em um `.xlsx` — o sufixo do destino é sempre
normalizado para `.xlsx` — com nomes saneados (limite de 31 caracteres e
caracteres inválidos do Excel). O arquivo de origem nunca é alterado e nada é
criado antes da escolha do usuário.

Aba com mais de `ROW_LIMIT` (1.000.000) linhas faz `split_item` quebrar o
`SaveItem` em partes, cada uma com o cabeçalho e até esse limite, gravadas como
`<nome>_parte1.xlsx`, `<nome>_parte2.xlsx`…; vale para `output/`, para o
arquivo escolhido e para o Drive. O limite fica abaixo do teto do Excel
(1.048.576) de propósito.

Para o Google Drive, `core/io.dump_workbook` gera os mesmos bytes em memória,
sem tocar no disco; `core/paths.free_name` aplica a mesma convenção `_001` a um
nome de pasta remota. O upload e o destino ficam em `shared/drive.py` e
`shared/drive_service.py`.

## Logging e erros

`shared/log.py` define `RunLog`, uma lista ordenada de eventos `(nível, texto)`
com helpers `info`, `success`, `warning` e `error`. `to_text()` devolve uma linha
por evento (`[INFO]`, `[OK]`, `[AVISO]`, `[ERRO]`) e a iteração continua
compatível com listas de strings, então `join_logs` e as prévias seguem iguais.
Os controllers registram arquivo, tipo, abas, linhas, colunas e saída; a página
anexa os logs ao `ToolState.log`, e o `ToolLayout` grava o evento final.

`ToolLayout._run` distingue `WorkbookReadError` (“Não foi possível ler a
planilha”), `InputError` (“Confira a seleção”) e falhas inesperadas, inclusive
`ValueError` interno do pandas. Handler que termina sem mostrar resultado vira
erro (“A ferramenta terminou sem resultado”), não fica em “Executando...”. A mensagem
original fica no painel, o traceback em `ToolState.error_detail` e o log recebe
o evento de erro. `build_diagnostics` monta o texto de “Copiar diagnóstico” com
versões do app, Python, pandas e Flet, arquivos e abas, formato detectado e
divergência, opções, resultado, tipo, mensagem, causa e traceback limitado a
4.000 caracteres. Versão ausente vira “desconhecida”; nenhum conteúdo de célula
entra no diagnóstico.

## Execução e progresso

`ToolLayout._run` valida o formato no loop da página e, quando existe página com
`run_task`, agenda `_execute_async`. O handler roda em `asyncio.to_thread`; os
marcos de `shared/progress.py` (`start`, `file_started`, `file_done`, `finish`)
viram `ProgressEvent` e chegam ao loop por uma `asyncio.Queue` alimentada com
`call_soon_threadsafe`. A barra e o texto “Arquivo X de Y” ficam no painel de
resultado. `ResultPanel` e `PreviewTable` recebem um dispatcher para que o
`update` também seja agendado no loop; a thread de trabalho nunca chama a UI.

A fila também leva `ProgressEvent(kind="stage")`: cada controller recebe o
reporter e chama `note(log, texto)`, que acrescenta a etapa ao `RunLog` e a
emite ao vivo. O painel atualiza o texto de andamento e anexa a linha formatada
ao log; assim o usuário vê “lendo”, “planilha carregada”, “procurando CNJs” etc.
antes de o arquivo terminar. O `ToolState` mantém a versão canônica usada no fim
e no diagnóstico.

A barra fica **indeterminada** enquanto um arquivo está em andamento e assume a
fração concluída ao terminar cada arquivo. Depois de aplicar um evento, o loop
cede com `asyncio.sleep(0)` para a atualização ser renderizada antes do próximo;
sem isso, lotes rápidos acumulam eventos e a tela só muda no fim.

`CancelToken` (mesmo módulo) expõe `cancel()` e `cancelled`. O layout cria um
token por execução, entrega ao handler e troca “Executar” por “Cancelar”. As
páginas checam o token entre arquivos: a chamada em curso termina, a prévia
parcial permanece e `ResultPanel.set_cancelled` marca “Execução cancelada” sem
liberar salvar nem gravar. Merge emite etapas por fonte, mas continua uma única
chamada de controller; o cancelamento só vale antes de começar.

Sem página (testes headless), o handler roda no próprio loop com um reporter
síncrono. O estado da ferramenta é preenchido durante a execução, mas a entrada,
os chips de abas e “Executar” ficam desabilitados até `_finish`. Ver ADR 0011.

## Ferramentas

| Ferramenta | Módulo | Estado |
|---|---|---|
| Tratamento de texto | `core/tools/all_str.py` | pronta |
| Extrair CNJs | `core/tools/cnj.py` | pronta |
| Recortar planilha | `core/tools/cut.py` | pronta |
| Mesclar planilhas | `core/tools/merge.py` | pronta |
| Converter PDF para XLSX | `core/tools/pdf_xlsx.py` | pronta (build na S42e) |

## Converter PDF para XLSX

`core/tools/pdf_xlsx.py` lê uma página por vez (`iter_page_tables`): PDF com
texto é lido direto; página escaneada e imagem passam pelo OCR de
`core/table/`. `PdfTableCollector` emenda as tabelas e junta o resto na aba
`TEXTO`. `controllers/pdf_xlsx.run_pdf_xlsx` decide PDF ou imagem pelo conteúdo
do arquivo, informa “página i de N”, para entre páginas quando cancelam (nada é
salvo), traduz erro de leitura em `InputError` e devolve as abas `TABELA` e
`TEXTO` só quando têm linhas, no arquivo `<nome> tabela.xlsx`. Esta ferramenta
não passa pelo pipeline do `all_str`.

## Extração de CNJ

O que conta como CNJ e o que sai: [`ajuda.html#cnj`](../ajuda.html#cnj).
`core/tools/cnj.py` faz isso com uma regex sobre uma cópia da célula da qual
tirou invisíveis (zero-width, BOM), trocou NBSP por espaço e uniformizou
travessões. `normalize_cnj` devolve sempre o formato pontuado;
`summarize_cnjs` percorre todas as abas e célula a célula **uma vez** e devolve
`(achados, únicos ordenados)`. `collect_cnjs` e `count_cnjs` continuam como
atalhos. `controllers/cnj.py` prepara `SaveItem` com `<nome> lista cnj.xlsx` na
coluna `PROCESSOS` e registra encontrados, duplicados e únicos no log.

**PDF (S40, ADR 0039).** Entre as ferramentas de planilha, só o Extrair CNJs
aceita `.pdf`: a página passa `accepted=PDF_ACCEPTED` ao `ToolLayout`, que o
usa no `check_format`,
`.pdf` no seletor nativo e `PDF_MIME` no Drive; `core/io.list_sheets(path,
accepted)` dá ao PDF a pseudo-aba `PDF` (`PDF_SHEET`). `controllers/cnj.run_cnj` desvia para `_run_pdf` quando
`resolve_suffix(source, PDF_ACCEPTED)` é `.pdf`: `core/pdf.iter_pdf_pages`
(pypdfium2, uma página por vez, texto com `\n` e sem emojis) alimenta um
`PdfCnjCollector`, com “página i de N” a cada 25 páginas e cancelamento entre
páginas (PDF cancelado no meio não entra no resultado). Na página, além dos
matches normais, `_scan` junta as quebras de linha entre caracteres de CNJ e
aceita o que atravessa uma quebra só no formato pontuado. O “quase CNJ”
(`_NEAR_PATTERN`: pontuado, um bloco com um dígito a menos) não se sobrepõe a
um válido. Saída: `PROCESSOS` (`PROCESSOS`, `PÁGINAS`) e, se houver,
`REVISAR` (`VALOR`, `PÁGINA`); PDF sem nenhuma página com texto vira aviso, não
“nenhum CNJ”.

## Drive

`shared/drive_auth.py` monta o cliente OAuth (`configs/drive_client.json`
empacotado, override em `%LOCALAPPDATA%/xl_utils/drive_client.json`), roda o
fluxo de app instalado com PKCE e `state` da `google-auth-oauthlib` em
`127.0.0.1` numa porta efêmera e devolve uma `Account` com e-mail e nome lidos
do `id_token`. `import_client` aceita o JSON baixado do Google Cloud Console,
recusa arquivo acima de 64 KB, exige HTTPS em `google.com`/`googleapis.com` e
grava só os campos usados, de forma atômica; `is_configured` diz se há cliente
válido. `shared/accounts.py` grava uma conta por e-mail em
`%LOCALAPPDATA%/xl_utils/drive/accounts/`, com o `refresh_token` cifrado por
DPAPI (fora do Windows, no chaveiro do sistema via `KeyringVault`, ADR 0030) e
escrita atômica; o e-mail selecionado fica em `drive/active.json`. `ui/drive.py`
é o estado compartilhado pelo menu de perfis no canto superior direito, e o
login roda fora da thread da UI (ADR 0018).

A leitura de planilhas usa três peças. A escolha é do Picker JavaScript
(`shared/drive_web_pick.py`, ADR 0026) quando há API key e número do projeto em
`drive_picker.json`: um servidor efêmero em `127.0.0.1` serve, num caminho com
nonce e `no-store`, uma página que recebe o token da conta já renovado
(`setOAuthToken`); os IDs, o cancelar e a falha de carga voltam por POST no
mesmo caminho, que confere `Host` e `Origin`; fechar a aba avisa por
`sendBeacon`, e há tempo-limite e cancelar pelo app. Sem a config,
`shared/drive_pick.py` faz o Picker de apps desktop: uma autorização separada,
só com `drive.file` e sem acesso offline, escuta um único redirecionamento em
`127.0.0.1`, confere `state` e PKCE e devolve os `picked_file_ids`.
`DriveSession._pick` decide entre os dois. Os dois mostram só os tipos que a
ferramenta lê (`SPREADSHEET_MIMES`; o PDF está no catálogo, desligado) e
`DriveFile.accepted_by` recusa o resto antes de baixar. `shared/drive.py` é o cliente REST (metadados,
`alt=media`, `files.export` para planilha nativa, renovação única em 401), com
transporte injetável para os testes. `shared/drive_cache.py` grava os bytes em
`%LOCALAPPDATA%/xl_utils/drive/cache/<sessão>/` com o nome real, limpa a pasta
na abertura do app e diz se um caminho veio do Drive — usado para recusar
“Salvar em `output/`” sem pasta de origem. O mesmo cache grava `_origins.json`
com arquivo, pasta e conta de origem, para a gravação voltar ao lugar certo.

A gravação usa o caminho inverso. `drive_pick` aceita `folders=True`: pede
`allow_folder_selection=true` e restringe o seletor ao MIME de pasta. `drive.py`
cria o arquivo por upload multipart, lista nomes para não sobrescrever e devolve
`webViewLink`; `drive_store.py` guarda `drive/folders.json` por conta e pasta.
`profiles.py` guarda o perfil local de cada conta em `drive/profiles/` (apelido
em JSON e foto em PNG 256 px, nomeados pelo hash do e-mail; ADR 0031).
`shared/drive_service.py` resolve a pasta, gera o `.xlsx` em memória e grava; o
`DriveSession` (`ui/drive.py`) só o chama fora da UI thread; `ToolLayout` mostra o diálogo de concessão quando a pasta ainda
não foi autorizada e cai na raiz se o usuário recusar. Ver o adendo da S9c ao
ADR 0018.

Com `drive.file`, a Drive API só enxerga o que o app criou ou o usuário
escolheu; listar o Drive com o token do login devolve 0 itens, e dentro de uma
pasta concedida só aparece o que o app criou ou o Picker concedeu (adendo S24 do
ADR 0026). Por isso não há seletor próprio: o Picker JavaScript tira o
`prompt=consent` de cada escolha sem mudar escopo.

## Recorte

Modos, nomes de saída e casos-limite: [`ajuda.html#recortar`](../ajuda.html#recortar).
`core/tools/cut.py` implementa os dois modos: `split_frame` (N linhas) e
`split_frame_by_parts` (N arquivos, equilibrados). `controllers/cut.py` lê pelo
`prepare_workbook`, filtra as abas escolhidas e prepara um `SaveItem` por bloco;
o nome da aba passa por `core/paths.safe_file_part`. O seletor de modo e os dois campos numéricos
vivem em `ToolState.options`; só o campo do modo ativo aparece.

Antes do recorte, `run_cut(..., sort_plan={aba: [SortKey…]})` ordena cada aba
do plano com `core/tools/sort.sort_frame`: o tipo (texto, número, data BR ou
EUA) só gera uma chave derivada, então a célula gravada é o texto original;
vazios e não convertidos vão para o fim, nos dois sentidos, e a ordenação é
estável. `sheet_columns` lista as colunas de cada aba via `read_headers`, para a
página montar as prioridades sem ler os dados (ADR 0038).

## Mesclagem

Regras de alinhamento, `ORIGEM`, `LINHA_ORIGEM` e desempates:
[`ajuda.html#mesclar`](../ajuda.html#mesclar). `core/tools/merge.py` recebe uma
sequência de `(arquivo, aba, DataFrame)` e uma lista de `ColumnGroup` (cada
grupo é uma coluna de saída feita de `ColumnRef`s); `group_by_name` monta os
grupos iniciais por nome. O núcleo valida os grupos, preenche lacunas com
`pd.NA` e insere as duas colunas de origem.

`controllers/merge.py` lê cada fonte pelo `prepare_workbook`, filtra as abas com
`filter_sheets` e chama `merge_sheets`; exige ao menos duas abas com dados e
prepara `SaveItem` com `Merge.xlsx` na pasta da primeira origem. `inspect_columns`
usa `core/io.read_headers` para devolver os `ColumnRef`s sem carregar as linhas; a
página monta o quadro arrastável e guarda os grupos em `ToolState.options`.
`move_column` concentra a regra de mover/juntar chips e `reconcile_groups`
ajusta o alinhamento manual quando as abas marcadas mudam (trocar os arquivos
recomeça do quadro vazio, que dá o mesmo agrupamento por nome). A página lê as colunas em `asyncio.to_thread`,
com cache por seleção.

## Testes

O core é testado com `pytest` e `tmp_path`; a UI tem testes headless, além do
smoke manual para o visual. O que cada arquivo de teste prova está no
[code tour](../guide/code-tour.md#11-testes--tests); como rodar e escrever, em
[`guide/testing.md`](../guide/testing.md).

## Limites conhecidos

- Datas do Excel chegam como texto ISO (`2024-01-02 00:00:00`), não no formato
  exibido na planilha.
- O `.xls` não tem leitor alternativo: se o calamine falhar, o erro é final.
- A detecção de separador de CSV pode errar em arquivo atípico com aspas
  inconsistentes; nesse caso o motor Python tenta inferir linha a linha.
- HTML sem tabela e planilha sem aba útil falham com mensagem, nunca em
  silêncio.

## Decisões

- [ADR 0001](../adr/0001-stack-ui-e-ambiente.md) — stack, uv e Flet.
- [ADR 0002](../adr/0002-arquitetura-core-ui.md) — camadas.
- [ADR 0004](../adr/0004-leitura-segura-e-emojis.md) — leitura segura e emojis.
- [ADR 0008](../adr/0008-saida-escolhida.md) — saída escolhida depois da prévia.
- [ADR 0010](../adr/0010-leitura-fiel-csv-html.md) — CSV/HTML fiéis e `NA` como
  texto.
- [ADR 0011](../adr/0011-execucao-fora-da-ui.md) — execução fora da UI thread e
  progresso por arquivo.
- [ADR 0015](../adr/0015-config-empacotada.md) — config empacotada e estado por
  máquina.
- [ADR 0027](../adr/0027-vinculacao-vira-plugin.md) — Verificar Vínculos sai do
  app e vira plugin privado.

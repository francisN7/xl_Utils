# Revisão do código (S41)

**O que responde:** o que a revisão completa de `src/xl_utils/` achou, com evidência,
gravidade e correção proposta, e em que sessões isso vira trabalho. **O que não
responde:** como o código é organizado (ver [`architecture.md`](architecture.md))
nem as regras usadas como checklist (ver [`../rules/`](../rules/README.md)).

Fotografia de 2026-12-07, sobre `abfe645`. As linhas citadas valem para esse
commit; cada sessão de correção confere o trecho antes de mexer e marca aqui o
que resolveu (coluna **Sessão**).

## Método

- **Checklist:** `docs/rules/manifesto-de-codigo.md`, `docs/rules/clean-code-rules.md`
  e as convenções do `AGENTS.md` (`core/` sem Flet, pipeline do `all_str`, PT-BR).
- **Leitura:** seis lotes com subagentes de leitura, cada um lendo os arquivos
  inteiros: A `core/` sem plugins; B `core/plugins/` e `plugin_cli.py`; C
  `controllers/` e `shared/`; D `ui/components/tool_layout.py`; E1 `ui/pages/`;
  E2 o resto de `ui/` e `app.py`.
- **Triagem:** todo achado alto foi reproduzido ou conferido no código; os
  médios marcados com ✔ também. Achado sem reprodução está como **suspeita**.
- **Evidência:** R = reproduzido executando o código; C = conferido no código;
  L = relatado pelo lote, com trecho citado, sem nova conferência.

## Medições

| Medida | Resultado |
|---|---|
| Tamanho | 15 207 linhas; 5 arquivos acima de 500 (`tool_layout` 1157, `manifest` 855, `package` 685, `pages/plugins` 564, `result_panel` 558) e `shared/drive.py` com 521 |
| Testes e cobertura | 860 passam, 3 pulados; cobertura 88%. Abaixo de 80%: `plugin_cli.py` 0%, `shared/system.py` 37%, `core/tools/all_str.py` 50% (os reparos de leitura não têm teste), `client_import.py` 55%, `pages/plugins.py` 60%, `pages/merge.py` 69%, `pages/cnj.py` 77% |
| Ruff com regras extras (C90, PLR, N, RUF, ERA, PTH, RET, ARG) | 103 ocorrências: 26 `noqa` sem uso, 20 números mágicos, 14 funções com mais de 5 argumentos, 12 com complexidade acima de 10, 9 `os.*` em vez de `pathlib`, 3 argumentos sem uso. Nenhum código comentado (ERA) |
| Pyright 1.1.414, modo básico, com o venv | 243 erros. 173 são cores de `ui.theme` criadas por `globals().update(...)` (`theme.py:62`, `:125`), invisíveis ao verificador; 29 fora de `ui/` (ver T1) |
| Camadas | `core/` não importa Flet, `controllers`, `shared` nem `ui`; `controllers/` e `shared/` não importam Flet nem `ui`. Um ciclo, só de tipos: `tool_layout` → `result_panel` → `preview_table` → `tool_layout` (`OverlayHost` sob `TYPE_CHECKING`) |
| Funções acima de 50 linhas | 40. Maiores: `ToolLayout.__init__` 246, `ResultPanel.__init__` 186, `app.main` 148, `manifest._options` 132, `MergePage.__init__` 107, `manifest._build` 103 |

## Alto

Perdem ou alteram dados do usuário, ou quebram um fluxo comum.

| ID | Onde | Problema e gatilho | Correção | Ev. | Sessão |
|---|---|---|---|---|---|
| A1 | `core/io.py:232` | `_sniff_csv` decodifica os primeiros 64 KiB inteiros; se o byte 65 536 cai no meio de um acento, o UTF-8 falha e o CSV é lido como cp1252. Todo acento sai corrompido (`são` → `sÃ£o`), sem erro | decodificar a amostra com decoder incremental (`final=False`) ou descartar até 3 bytes finais incompletos | R | S41a feito |
| A2 | `core/io.py:190` | `ExcelWriter(engine="xlsxwriter")` com as opções padrão: texto que começa com `=` vira fórmula (`=1+1` mostra 2; `=== titulo ===` corrompe a célula) e URL acima de 2079 caracteres é descartada | `engine_kwargs={"options": {"strings_to_formulas": False, "strings_to_urls": False}}`; teste com as duas entradas | R | S41a feito |
| A3 | `core/tools/sort.py:131-134` | data nativa do xlsx chega do pipeline como `2024-03-01 00:00:00`; `_ISO_DATE` exige o fim logo após o dia, então nenhuma data real de Excel converte e a ordenação por data não faz nada | aceitar a hora zerada (`( 00:00:00)?`) no ISO, que é o que o pipeline produz; manter a recusa de hora digitada (ADR 0038) | R | S41a feito |
| A4 | `core/tools/cnj.py:16` | `_SEPARATOR` aceita qualquer quantidade de espaço ou quebra entre blocos: `"Conta 1234567 8920248260100"` vira CNJ. Contradiz a docstring de `cnj.py:89-90` e o `_NEAR_SEPARATOR` (1–3 caracteres). Gera falso positivo em PDF com tabelas numéricas | limitar o separador e exigir `-`/`.` no formato pontuado quando houver espaço entre blocos; testes com os casos do lote | R | S41a feito |
| E1-1 | `ui/pages/plugins.py:120`, `:128` | `install()` e `remove()` rodam em `asyncio.to_thread` e chamam `read()`, que dá `update()` na lista e dispara `on_change` → `home.set_plugins` e troca de página, tudo fora do loop. É a armadilha do Início (cartão duplicado, `IndexError`) | na thread, só `install_package`/`uninstall_plugin`; `forget`, `pop` e `read()` depois do `await` | C | S41a feito |

## Médio

Bugs de borda, regra duplicada ou fora da camada, desempenho real e divisão de
arquivo. ✔ = conferido por mim no código.

### Core, controllers, shared e plugins

| ID | Onde | Problema e gatilho | Correção | Ev. | Sessão |
|---|---|---|---|---|---|
| A5 ✔ | `core/tools/all_str.py:72-82` | o “reparo” de xlsx relê com openpyxl e `read_only/data_only`, que são os padrões do pandas 3.1.2: repete a leitura que falhou, no dobro do tempo, contra o comentário de `:42-43` | remover o retry de xlsx ou usar leitor de fato diferente (calamine) | C | S41b feito |
| A6 | `core/tools/all_str.py:85-121` | `_read_csv_encodings` copia `io._read_csv_loose` (`io.py:260-283`) com a tupla de encodings repetida; `_read_html_flavors` tenta `lxml` e depois `None`, que já começa por lxml | reusar `_read_csv_loose` e `_CSV_ENCODINGS`; retry de HTML só com `bs4` | L | S41b feito |
| A7 | `core/text.py:11-13` | `remove_emojis` roda em toda célula, em Python puro, mesmo nas ASCII | atalho `if value.isascii(): return value` | L | S41b feito |
| A8 ✔ | `core/tools/sort.py:93-96` | `-R$ 10,00` não converte (`R$ -10,00` converte); vai para o fim como “não convertido” | tirar o sinal antes do símbolo da moeda | R | S41b feito |
| A9 | `core/tools/merge.py:154-156` | **suspeita:** grupo com uma referência de coluna velha (arquivo relido) chega a `frame[column]` e dá `KeyError` cru | ignorar ou recusar com `ValueError` em PT-BR as referências que não estão em `frame.columns` | L | S41b feito (suspeita confirmada) |
| B1 ✔ | `core/plugins/package.py:430-440` | `build_package` recusa symlink antes de testar `_is_excluded`: pasta com `.venv/` (symlinks no Linux) falha no `pack`, e o `rglob` percorre `.venv` e `node_modules` | testar a exclusão antes; `os.walk` podando as pastas excluídas | C | S41b feito |
| B2 | `core/plugins/package.py:673-685` | **suspeita:** xz truncado em fronteira de bloco do tar termina sem erro (`_fill` só marca `_eof`) e `unused_data` é ignorado; `inspect_package` e o `check` da CLI não pegam | erro `archive_corrupt` se o arquivo acabar com `not decompressor.eof` ou sobrar `unused_data` | L | S41b feito (suspeita confirmada) |
| B4 ✔ | `plugin_cli.py:116-117` | o `check` inspeciona antes de `verify_sidecar`; UI (`pages/plugins.py:104`) e `install.py:125` fazem o contrário. Pacote sem sidecar é descomprimido inteiro e o erro sai errado | inverter as duas linhas | C | S41b feito |
| B5 | `plugin_cli.py:103`, `core/plugins/package.py:423-483` | `pack` só trata `PluginError`; `OSError` (destino sem permissão) sai como traceback, e falha no `write_sidecar` deixa `.tar.xz` sem sidecar | embrulhar `OSError` em `PackageError` no `build_package` | L | S41b feito |
| B6 ✔ | `core/plugins/manifest.py:533-550` | opção `text` aceita `min`/`max` e os ignora (choice e bool recusam) | um teste único de `min`/`max` para todo tipo que não é `int` | C | S41b feito |
| C1 ✔ | `shared/drive_pick.py:223-225` | o `Handler` do Picker de desktop não tem `timeout`; pré-conexão do navegador trava `handle_request()` e o cancelar e o prazo de 180 s param de valer. `drive_web_pick.py:338-340` já corrigiu isso | `timeout = 5`, como no Picker web | C | S41b feito |
| C2 ✔ | `controllers/cnj.py:152-169` | PDF cancelado registra “Leitura cancelada” e depois `[OK] Pronto para salvar`, embora a página descarte o resultado | com `cancelled`, fechar o log com aviso de lista incompleta, sem `success` | C | S41b feito |
| C3 ✔ | `controllers/cnj.py:57-60`, `:177` | `without_text` usa `>=` sobre as páginas **lidas**: com 0 lidas (cancelar na 1ª página, PDF vazio) dá `True`. Duplica `PdfCnjCollector.has_text` (`core/tools/cnj.py:251`) | fonte única: guardar `has_text` do coletor no outcome | C | S41b feito |
| C4 ✔ | `shared/accounts.py:217-227` | `list()` engole `AccountsError`: com o chaveiro trancado, todas as contas somem (“sem contas”), a mensagem útil do `KeyringVault` se perde e o usuário refaz o login por cima | separar falha do chaveiro (propagar) de JSON corrompido (ignorar) | C | S41b feito |

### Interface

| ID | Onde | Problema e gatilho | Correção | Ev. | Sessão |
|---|---|---|---|---|---|
| D0 ✔ | `ui/components/tool_layout.py:411` | arquivo recusado por formato: o painel diz “Pronto para executar.” ao lado do erro vermelho, porque `_idle_message` não olha `identified` (visto na S40) | considerar `self._formats` no texto parado | C | S41c feito |
| D1 ✔ | `ui/components/tool_layout.py:936-945`, `ui/drive.py:281-282` | `authorize_folder` devolve `None` também quando a sessão está ocupada, e o resultado vai para a raiz do Meu Drive sem o usuário escolher. A queda na raiz ao **recusar** é decisão da ADR 0018; o dono decidiu na S41 que o Cancelar da barra **não** grava | ocupado avisa; Cancelar volta a “pronto para salvar”; raiz só na recusa (adendo à ADR 0018) | C | S41c feito |
| D2 ✔ | `ui/components/tool_layout.py:610-627` | durante a escolha de pasta o Executar segue ativo; um Cancelar serve aos dois fluxos e cancela a pasta em vez da execução | estado único “ocupado” (executando, salvando, escolhendo pasta) | C | S41c feito |
| D3 | `ui/components/tool_layout.py:947-1030` | **suspeita:** gravar em `output/` e clicar Executar ou trocar o arquivo durante a gravação: o “Salvo com sucesso” cai sobre o estado novo | o mesmo estado “ocupado” ou um contador de geração | L | S41c feito (suspeita confirmada) |
| D4 ✔ | `ui/components/tool_layout.py:691-696` | todo `ValueError` (inclusive interno do pandas) vira “Confira a seleção”; `WorkbookReadError` mora em `core/tools/all_str.py` | erro de entrada próprio no core; `WorkbookReadError` em `core/io` | C | S41c feito |
| D5 | `ui/components/tool_layout.py:700-706` | **suspeita:** handler (plugin) que não chama `result.set_*` deixa o painel em “Executando...” com os botões liberados | se o painel ainda está `running` no fim, marcar erro | L | S41c feito (suspeita confirmada) |
| D6 | `ui/components/tool_layout.py:359-391` | `_files_changed` e `_labeled_changed` divergem: o segundo não limpa a falha de abas (mensagem vermelha velha fica), o primeiro ignora o `hint` e habilita Executar sem `_ready()` | uma rotina única `_inputs_changed` | L | S41c feito |
| D8 | `ui/components/tool_layout.py:380`, `ui/state.py:45-57` | **suspeita:** com entradas rotuladas, escolher o arquivo B zera as abas já marcadas no A | guardar a seleção por caminho entre recargas | L | S41c feito (suspeita confirmada) |
| E1-2 | `ui/pages/plugins.py:362`, `:397`, `:464` | **suspeita:** `_busy` só é conferido no primeiro clique; clique duplo no diálogo, ou remover durante uma instalação, dispara duas tarefas na pasta de plugins | conferir e marcar `_busy` no `confirm`; desabilitar a lista | L | S41c feito (suspeita confirmada) |
| E1-7 ✔ | `ui/pages/merge.py:168-169` | `inspect_columns` relê todas as abas marcadas, na UI thread, a cada clique de aba, sem cache (o Recortar tem cache) | cache por assinatura e leitura em `to_thread` | C | S41c feito |
| E1-8 | `ui/pages/merge.py:147-148` | qualquer mudança de colunas (marcar mais uma aba) refaz os grupos por nome e perde o alinhamento manual, sem aviso | `reconcile_groups(old, refs)` pura no core | L | S41c feito |
| E1-9 | `ui/pages/merge.py:191-197`, `:414-436` | **suspeita:** na tela cheia, o `update()` só atinge o quadro compacto; o do `OverlayHost` pode não refletir o arraste | atualizar o painel da tela cheia quando visível; testar no `--web` | L | S41c feito (suspeita confirmada) |
| E1-11 | `ui/pages/cnj.py:42-49` | cancelar no 2º de 3 PDFs: o log parcial do 2º entra antes do log do 1º | anexar o parcial depois de `outcomes` | L | S41c feito |
| E2-1 ✔ | `ui/theme.py:41-42`, `:173-177` | na paleta clara `SUBTLE_TEXT` e `CHIP_TEXT` têm o mesmo hex; o mapeamento por hex não é injetivo e, ao voltar ao escuro, todo texto sutil vira cor de chip | mapear por token ou testar que a paleta não repete valores | C | S41c feito |
| E2-3 | `ui/components/result_panel.py:490-513` | **suspeita:** `set_log` roda na thread de trabalho enquanto o loop ainda anexa eventos de log da fila; as últimas linhas podem sair duplicadas | aplicar o log final pelo loop, depois do evento `finish` | L | S41c feito (suspeita confirmada) |
| E2-4 | `ui/components/result_panel.py:509-517` | cada linha nova refaz a string inteira e reenvia o log todo: O(n²) em lote longo | lista de linhas e exibição das últimas N | L | S41c feito |
| E2-5 ✔ | `ui/components/result_panel.py:538-548` | “Copiar log/diagnóstico” engole qualquer exceção do `pyperclip`: no `--web` ou no Linux sem `xclip`/`wl-copy` não copia nada e não avisa | clipboard do Flet; aviso de copiado ou falhou | C | S41c feito |
| E2-6 | `ui/components/result_panel.py:294-313` | `set_running` e `set_info` não escondem o caminho e o “Abrir pasta” da execução anterior | um `_apply_state` que zera os campos de saída (ver E2-17) | L | S41c feito |
| E2-7 ✔ | `ui/drive.py:359-382` | falha no 2º de 3 uploads descarta a lista `saved`: a tela diz que nada foi salvo, embora o 1º esteja no Drive, e repetir duplica arquivos | erro de gravação parcial que carrega `saved` | C | S41c feito |
| E2-9 | `ui/components/top_menu.py:94-99`, `:135-139` | o topo diz “Conectando ao Google…” em qualquer operação ocupada (salvar, abrir, autorizar pasta) | `busy_reason` na `DriveSession` | L | S41c feito |
| E2-10 | `ui/components/account_settings.py:167-176` | o diálogo fecha antes de `save_profile`; se gravar falha, o erro some no painel fechado | salvar antes e fechar só sem erro | L | S41c feito |

### Fonte única e camadas

| ID | Onde | Problema | Correção | Ev. | Sessão |
|---|---|---|---|---|---|
| C5 | `shared/accounts.py:329`, `drive_auth.py:128`, `drive_cache.py:128`, `drive_store.py:116`, `settings.py:47` | escrita atômica copiada 5 vezes (`.tmp` fixo + `os.replace`), embora `profiles.py` já reuse `write_atomic` | um `write_atomic` único, com temporário único e limpeza em erro | L | S41d feito |
| C6 | `shared/settings.py:16`, `accounts.py:179`, `drive_auth.py:82`, `plugins/install.py:92` | a pasta do app (`%LOCALAPPDATA%/xl_utils` ou `~/.xl_utils`) é calculada 4 vezes | `app_dir()` único | L | S41d feito |
| B3 | `core/plugins/package.py:69-94`, `manifest.py:47-72` | `_WINDOWS_RESERVED` e o teste de nome reservado copiados nos dois arquivos | `core/plugins/naming.py` | L | S41d feito |
| E2-12 ✔ | `ui/components/file_input.py:16`, `:68` | `ALLOWED_EXTENSIONS` repete `core/mime.py` e o texto do seletor omite `.xlsm` e `.htm` | derivar lista e texto de `core.mime` | C | S41d feito |
| E1-13 | `ui/pages/all_str.py:33-43`, `cnj.py:33-49`, `cut.py:347-372` | o mesmo esqueleto de lote três vezes; só o CNJ cancela dentro do arquivo | `batch.run_each(...)` | L | S41d feito |
| C18 | `controllers/all_str.py:46`, `cut.py:68`, `cnj.py:71`, `merge.py:72` | o prelúdio (leitura, filtro de abas, log “Arquivo:”/“Tipo detectado”) repetido em ordens diferentes: o log de diagnóstico muda de ferramenta para ferramenta | `load_selected(...)` único | L | S41d feito |
| D10 | `ui/components/tool_layout.py:514-520` | a regra “PDF é a pseudo-aba `PDF`” e a nova detecção do formato estão na UI | `core.io.list_sheets(path, accepted)` devolve `[PDF_SHEET]` | L | S41d feito |
| D11 | `ui/components/tool_layout.py:686-739`, `:998-1064` | o bloco “log do estado + `set_log` + diagnóstico” repetido 5 vezes; a limpeza de estado, 2 | `_record(...)`; `ToolState.start_run()`/`fail()` | L | S41d feito |
| E1-15 | `ui/pages/cut.py:93-97`, `:424-470` | o Recortar guarda controles Flet em `state.options` e lê `.value` na thread; a validação “> 0” fica na página (o Mesclar guarda dados) | gravar valores no estado; validar no controller | L | S41d feito |
| E1-17 | `ui/pages/plugin_tool.py:256-276` | a regra de saída do plugin (nome, pasta, `Path.cwd()/output` sem entrada) está na UI | levar para `controllers/plugins.execute_plugin` | L | S41d feito |
| E2-8 | `ui/drive.py` | não importa Flet e concentra regra de I/O do Drive (tipos, cache, divisão, 403/404): é serviço, não UI; `__init__` com 11 argumentos | mover para `shared/` e agrupar as dependências | L | S41j feito |
| B22 | `plugin_cli.py:30` | a CLI importa `ui.icons` e com ele o Flet em todo subcomando | importar só dentro do `check` ou levar a resolução do ícone para fora da UI | L | S41j feito |

### Estrutura (arquivos acima de 500 linhas)

| ID | Arquivo | Proposta | Sessão |
|---|---|---|---|
| D-div | `ui/components/tool_layout.py` (1157) | `overlay_host.py` (desfaz o ciclo de tipos); `ToolLayout` só monta a tela e compõe `InputController` (entradas e abas), `RunController` (execução), `SaveController` (gravação local) e `DriveSaveFlow` (gravação no Drive), com um estado único “ocupado” | S41e feito (mais `tool_busy.py` para o estado ocupado) |
| E2-17 | `ui/components/result_panel.py` (558) | nove `set_*` repetem 8–12 atribuições; dividir em cabeçalho de status, ações de salvar e seção de log, com um `_apply_state` e `kind` como `Literal` | S41h feito |
| B25 | `core/plugins/manifest.py` (855) | modelo e limites; versão da API (`API_*`, `parse_semver`); helpers de campo; validação, com `_options` partido por tipo | S41f feito |
| B26 | `core/plugins/package.py` (685) | `sidecar.py`, regras de entrada, `build.py` e leitura/extração; o `__init__` mantém a superfície | S41f feito |
| E1-div | `ui/pages/plugins.py` (564) | cartões e diálogos para `ui/components/plugin_cards.py` | S41f feito |

## Tipos e camadas no CI (recomendação)

Decisão do dono na S41: só medir e recomendar; ligar no CI numa sessão de
correção (S41g).

- **T1 — pyright (paleta tipada: S41g feito; tipos fora do tema e CI: S41i feito):** os 173 erros de tema somem com uma paleta tipada (objeto com
  um campo por token, trocado por `apply`) no lugar de `globals().update`; isso
  também resolve a restauração manual da paleta nos testes (`test_theme.py:12`,
  `test_about.py:16`, `test_merge_page.py:69`, `test_top_menu.py:307`). Os 29
  erros fora da UI incluem tipos reais: `controllers/cut.py:79` (`int | None`
  para `int`), `controllers/plugins.py:58` e `shared/plugins/api.py:31`
  (`NullReporter` × `ProgressReporter`), `core/io.py:37` (`dtype: str | None = str`),
  `core/mime.py:119`, `core/plugins/manifest.py:855`, `shared/log.py:207-208`.
  Com isso a zero, ligar `pyright` básico no CI e no `verificador`.
- **T2 — camadas:** contratos de `import-linter` (ou um teste com `ast`, como
  o script desta revisão): `core` independente; `controllers` e `shared` sem
  `ui` e sem Flet; sem ciclos, inclusive de tipos. Antes, resolver o ciclo do
  `OverlayHost` (S41e), E2-8 e B22.
- **T3 — ruff:** vale ligar `RUF100` (26 `noqa` sem uso) e `ARG`; `C901`/`PLR`
  ficam como sinal, não como bloqueio.

## Baixo

Nomes, comentários e bordas raras. Cada um entra na sessão que já mexe no
arquivo (regra do escoteiro); o que sobrar fica para o backlog.

- **Core:** A10 `core/io.py:175-178` e `core/save.py:133-162` (`with_suffix` em “Agenda v1.2”; usar `xlsx_path`); A11 `core/pdf.py:67-74` (`OSError` cru contra a docstring); A12 `core/pdf.py:29-32` (`PdfPage.has_text` sem uso); A13 `core/pdf.py:81` (ramo morto); A14 `core/tools/cnj.py:105-148` (`_scan` com dois blocos quase iguais); A15 `cnj.py:106` (posição é no texto sanitizado); A16 `cnj.py:55` (`\r\n` não junta quebra); A17 `cnj.py:207-214` (planilha sem quebra nem quase CNJ: registrar o porquê); A18 `core/tools/merge.py:150` (`LINHA_ORIGEM` é contador global); A19 `core/tools/sheets.py:39` (`all_sheets` × `first_only`); A20 `core/io.py:37` (anotação de `dtype`).
- **Plugins e CLI:** B7 `package.py:277,513,590` (`plugin.toml` diretório checado 3 vezes); B8 `package.py:663,683` (buffer copiado a cada leitura); B9 `package.py:430-475` (FIFO trava o `pack`); B10 `package.py:425-483` (tar gravado direto no destino); B11 `package.py:349` (extração compara só o nome); B12 `manifest.py:727,808` (controles bidi aceitos nos textos); B13 `manifest.py:227` (limite em caracteres × bytes); B14 `manifest.py:219` (BOM vira “TOML inválido”); B15 `package.py:119` (`max_name_length` mede o caminho); B16 `manifest.py:426` (`duplicate_option` para entrada); B17 `manifest.py:18,187` (ADR 0036 e mensagem “autor.ferramenta”); B18 `manifest.py:845` (`field` encobre `dataclasses.field`); B19 `package.py:271,345` (margem de 64 MiB sem porquê); B20 `plugin_cli.py:112` (usar `sidecar_path`); B21 `plugin_cli.py:36` (`prog` errado, `--root` 3 vezes); B23 `core/plugins/page.py:24` (`OptionError` fora de `errors.py`); B24 `package.py:393-397` (`FileExistsError` vira “corrompido”).
- **Controllers e shared:** C7 `drive_store.py:50-129`, `drive_cache.py:119-134` (suspeita: ler-mudar-gravar sem trava); C8 `shared/plugins/install.py:187-192` (symlink para pasta: `rmdir` cru); C9 `install.py:155-160` (`ENOTEMPTY`); C10 `shared/drive.py:53` (`EXPORT_LIMIT` sem uso); C11 `drive.py:271-274` (mensagem ignora o PDF); C12 `drive.py:517-521` (sufixo de “Vendas 03.2024”); C13 `drive_pick.py:78-103` (servidor não fechado em erro); C14 `drive_auth.py:199-216` (login sem cancelar); C15 `shared/plugins/api.py:31` (tipo do `progress`); C16 `controllers/plugins.py:79-93` (contêiner do resultado não validado); C17 `controllers/plugins.py:30-42` (10 argumentos); C19 `controllers/cnj.py:86,143` (nome de saída repetido); C20 `controllers/cnj.py:69-75` (`token` só no PDF); C21 `controllers/merge.py:107` (“Merge.xlsx”); C22 `shared/log.py:166-179` (causa encadeada no diagnóstico); C23 `drive_store.py:52,82`, `drive_cache.py:126` (e-mail em texto como chave).
- **Interface:** D7 `tool_layout.py:364-374` (dois `update` com estado errado); D9 `:481-487` (leitura obsoleta por lista, sem `finally`); D12 `:952` (`retry` invertido); D13 `:500-504` (estado pelo prefixo do texto); D14 `:1055-1058` (`format_exc` fora de `except`); D15 `:567-572` (“Ferramenta em migração” morto); D16 `:231-245` (selo “Pronto” estático); D17 `:1111` (`expand` sem uso); D18 `:54` (texto repetido); D19 `:1029` (falta `else`); D20 `:442,562` (`check_format` na UI thread); E1-3 `pages/plugins.py:386-388` (aviso que não some); E1-4 `:178,190` (raiz exibida ≠ `self._root`; S41f feito); E1-5 `:559` (fábrica morta no registro); E1-6 `:510-522` (abrir pasta duplica `shared/system.open_folder`, que trata o macOS; S41f feito); E1-10 `pages/merge.py:451` (mínimo de duas abas não validado); E1-12 `pages/cnj.py:54-70`; E1-14 `pages/cut.py:354-369`; E1-16 `cut.py:153-163`; E1-18 `pages/plugin_tool.py:236-242` (cancelar sem `report_cancelled`); E1-19 `:36` (página quebrada sem Voltar); E1-20 `:175-178` (“De — a 10.”); E1-21 `pages/home.py:54`; E1-22 `pages/registry.py:97`; E1-23 `cut.py:248-250`; E1-24 `pages/batch.py` (não é página); E2-2 `theme.py:196-200` (`restyle` recria toda lista); E2-11 `ui/drive.py:434-438`; E2-13 `preview_table.py:200-210` (colunas sem limite); E2-14 `sheet_selector.py:101,222-238`; E2-15 `ui/state.py:45-98`; E2-16 helpers de UI repetidos (`_dialog_width`, `_muted`, `Dispatcher`, `_page`, `FilePicker`, `_refresh`); E2-18 `app.py:24-171` (`main` de 148 linhas); E2-19 `app.py:98`, `theme.py:237,244` (exceções engolidas); E2-20 `file_input.py:158-170`; E2-21 nomes (`short_email`, fonte `Consolas`, `padding` sobrescrito, `notify` sem isolamento).

## O que está bem

- Camadas respeitadas: nada de Flet, diálogo ou `print` no `core/`; controllers
  e `shared/` sem UI; erros tipados com mensagens em PT-BR.
- Pacote de plugin seguro: sem `extractall`; recusa symlink, hardlink, dispositivo,
  `..`, nome reservado e duplicata por caixa; limites de bytes e de razão;
  sidecar SHA-256 conferido antes de instalar; manifesto estrito.
- Token do Drive nunca em `repr`, log, URL ou tela; Picker web com nonce,
  checagem de `Host`/`Origin` e JSON escapado.
- Trabalho pesado fora da UI thread nas ferramentas, com fila,
  `call_soon_threadsafe` e comentários do porquê nos pontos difíceis.

## Sessões de correção

Recorte por gravidade (decisão do dono), com as refatorações grandes em sessões
próprias. Custo: P (≤ meio dia), M (um dia), G (mais de um dia).

| Ordem | Sessão | Conteúdo | Custo |
|---|---|---|---|
| 1 | S41a | Altos: A1, A2, A3, A4, E1-1, cada um com teste que falha antes | M |
| 2 | S41b | Médios de core, controllers, shared e plugins: A5–A9, B1, B2, B4–B6, C1–C4 | M |
| 3 | S41c | Médios da UI: D0–D6, D8, E1-2, E1-7–E1-9, E1-11, E2-1, E2-3–E2-7, E2-9, E2-10 | G |
| 4 | S41d | Fonte única: C5, C6, B3, E2-12, E1-13, C18, D10, D11, E1-15, E1-17 | M |
| 5 | S41e, S41h | Divisão do `tool_layout.py` com o `OverlayHost` próprio (D-div, S41e) e do `result_panel.py` (E2-17, S41h) | M + M |
| 6 | S41f | Divisão de `manifest.py`, `package.py` e `pages/plugins.py` (B25, B26, E1-div) | M |
| 7 | S41g | Tipos e camadas no CI: paleta tipada, pyright a zero, contratos de camada, E2-8, B22, `RUF100` (T1–T3; S41g–S41k feitos) | G |

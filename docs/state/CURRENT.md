# Estado atual

> Handoff entre sessões. Atualizar no fim de toda sessão. Manter ≤60 linhas.

## Sessão

- **Última concluída:** S42e — OCR no AppImage e no build do Windows (ADR 0041)
- **Próxima:** S42f — teste completo do Converter PDF para XLSX (`docs/sessions/S42f-teste-completo-pdf-xlsx.md`); depois S43
- **Ciclo:** 0012 — Backlog inteiro (do mais simples ao mais difícil) e release 0.5.0 na S43 (0011 em `docs/roadmap/0011-plugins-no-inicio-e-correcoes.md`)
- **Retorno:** `034a3e2` — docs: regras gerais para design 1.2 (último antes da S42e)
- **Decisões:** ADRs 0015–0041 (adendos: 0004 S41b, 0007 S41c, 0018 S25/S41c, 0019 S22b, 0021 S23b, 0026 S24, 0030 S41b, 0038 S41a). **Em aberto:** o dono não tem mais Windows (2026-12-10); decidir antes da S43 se a 0.5.0 sai com o instalador sem teste manual.

## Pronto

- S41 relatório `docs/reference/code-review-s41.md` (S41a–S41g antes da S42); S41a: 5 altos corrigidos com teste (CSV, xlsx literal, data nativa, falso CNJ, Plugins no loop). S41b: 14 médios de core/serviços. S41c: 21 médios da UI em 5 lotes (8 suspeitas confirmadas). S41d: 10 duplicações com fonte única em 4 lotes; relatório marca “feito” na coluna Sessão. S41e: `tool_layout` dividido em 4 lotes (D-div feito). S41h: `result_panel` dividido em 4 lotes (E2-17 feito). S41f: contrato de plugins dividido em 3 lotes (B25, B26, E1-div feitos). S41g: paleta tipada (T1, parte da UI: pyright sem erro de tema). S41i: 70 erros de pyright a zero em `src/`; CI e `verificador` rodam `uv run pyright`. S41j: E2-8 e B22 feitos; camadas verificadas por teste. S41k: T3 feito, 24 `noqa` sem uso fora e `ARG` zerado. S42a: `core/ocr.py` (`iter_ocr_pages`, `OcrPage`, `OcrError`), `clean_text` público, `IMAGE_SUFFIXES`/`OCR_ACCEPTED`; D1 tesserocr e D2 tessdata_best (~8 MB) fechadas. S42b: `accepts_pdf` virou `accepted: frozenset[str]`; `mimes_for` (Drive) e aba `IMAGEM`; ferramenta é “Converter PDF para XLSX” (tabela, não texto corrido), dividida em S42c1/S42c2 (core), S42d (UI), S42e (build); spike: grade com recuo para posição, 98% na captura do dono. S42c1: `core/table/{words,layout,image,page}.py` (`table_from_image`, `table_from_words`, `PageTable`); numpy direto; print do dono 11×14 e 98% a `scale=4`; célula multilinha de imagem sai junta por espaço. S42c2: `iter_page_tables`, `PdfTableCollector`, `pdf_to_tables`; escaneado 98,7%. S42d: `controllers/pdf_xlsx.py`, `ui/pages/pdf_xlsx.py`, `result_stats.py`; `iter_page_tables(path, suffix)`; ferramentas em ordem alfabética. S42e: os dois builds levam o OCR e falham se faltar arquivo; AppImage conferido no Ubuntu limpo (97,6 MiB); ajuda em ordem alfabética.

## Próximo passo

S42f em andamento (ver “Andamento” na spec): falta só o dono testar o Drive com imagem e PDF no desktop; depois, encerramento. Release no CI verde nos dois (2026-12-10, run 48610367686), com os segredos no Environment `release`. Dono: reenviar `session-start` e `project-context-init` (`agent-skills/dist/`) em claude.ai → Skills; testar o Converter PDF para XLSX no desktop com arquivo real. Dono: conferir Copiar log/diagnóstico no desktop (clipboard do Flet; no `--web` do painel interno avisou “Não foi possível copiar.”). Dono: testar o CNJ com o PDF real de 1852 páginas (tempo e aba REVISAR). Dono: conferir a S30 no desktop (Linux) com arquivo real, trocando o nome no “Salvar”. Dono, no `xl_U-Plugins`: nota do Vínculo × “só CLIENTES”; Vínculo e `_molde` com `"2.2"` + `first_sheet_only` e `icon`. Dono, após o push: `ajuda.html`, home e privacidade no Pages e o link do Sobre; login no artefato limpo.

## Arquivos-chave

- Versão: `pyproject.toml`, `__init__.py` (o Sobre lê), `installer/xl_utils.iss`; licença: `LICENSE` (FSF, não editar), `LICENSE-EXCEPTION`
- Release: `.github/workflows/release.yml`, `scripts/build_{windows.ps1,linux.sh}`, `packaging/linux/`, `docs/guide/release-{windows,linux}.md`
- Contas: `shared/{accounts,profiles}.py`, `ui/components/{top_menu,account_settings}.py`

## Armadilhas

- Tela nova ou mudança visual: galeria e aprovação do dono antes do código (regras de design 1.2; a spec tem a linha **Design:**). S42d: `prefixed_frames` usa o nome inteiro quando o nome base repete; OCR que falha no meio de uma página (`RuntimeError`) ainda cai em “Falha inesperada”.
- `PopupMenuItem` sem submenu; `SubmenuButton` sem `close()`: diálogo via `MenuItemButton` (`--web`: ~1 s).
- Cabeçalhos (ferramentas, Plugins, Início, plugin ilegível, tela cheia da prévia) reservam a faixa do menu só via `theme.menu_band(...)` (some abaixo de 600 px; estado de módulo, zerado no `conftest`); nome/apelido no topo ≤16; `account_for` sem a conta de origem dá `None`; fakes de sessão têm `profile_for`.
- `drive.file` só vê o que o app criou ou o Picker concedeu (até em pasta concedida); `drive_picker.json` vazio = Picker de desktop; testes isolam `LOCALAPPDATA`; Picker JS com token ruim: 403.
- Linux: tudo em `~/.xl_utils/`, token no chaveiro; testes nunca o tocam (`conftest` usa `KeyringVault` em memória). Google exige `client_secret` no cliente Desktop mesmo com PKCE (S25).
- `check_docs.py` exige todo `src/xl_utils/**/*.py` citado em `architecture.md` (Mapa dos módulos) ou no code tour.
- Flet `save_file` sem `src_bytes` cria o arquivo vazio no desktop: saída única usa `overwrite=True` (`core/save.py`); não voltar ao `unique_path` ali.
- `OverlayHost` tem slot único: o das opções é do quadro do Mesclar; a prévia usa o seu. Painel de tela cheia reserva `TOP_MENU_RESERVE` à direita, senão o botão fica sob o menu do topo. Sem Esc (o app não trata teclado).
- Mudou `disabled`/`visible` e vai esperar trabalho assíncrono? Chame `_refresh()` antes: sem `update()` o cliente segue com o estado velho (bug da S37). Spike S28 aceita atraso de leitura: `web.py PORTA SEGUNDOS` (`s37-slow`, 8562).
- Tooltip de `DataCell`/`DataColumn` não aparece: vai no controle de dentro. Spikes em `artifacts/` (fora do Git): `spike_s28/web.py` (`--web` isolado, `picks.txt`; `ficticias/DESCRICOES.xlsx` = coluna longa), `spike_s28a/`, `spike_s29/web.py` (porta 8559, cópia 2.2 com `icon`), `spike_s31/` (8561, plugin de nome longo).
- `docs/assets/` e `docs/*.html` (site) republicam o Pages (ADR 0019); regra de uso mudou: `docs/ajuda.html`, não a prosa do `architecture.md` (ADR 0034).
- `assets/` na raiz, fora do wheel; `ft.Image` recebe bytes. Diálogo: largura por `page.width`.
- Início: `set_plugins` refaz o `HomePage.control` inteiro; mexer na grade fora da tela dessincroniza o Flet (cartão duplicado, `IndexError`).
  Flutter só põe `…` com `max_lines`: sem limite, texto em caixa fixa corta ao meio. Cartão: `TITLE_MAX_LINES`/`DESCRIPTION_MAX_LINES` medidos para 200 px.
  `label` de `Checkbox`/`TextField`/`Dropdown` não quebra: rótulo longo vai num `ft.Text` (opção de plugin: máx. 60 caracteres). O `Dropdown` das opções fica estreito (não estica).
- Plugins: `check` recebe o `.tar.xz`; só o primeiro Executar importa `lib/`; sem sandbox; sidecar SHA-256; nada de `extractall`. `api_version` = major + `api_minor` (ADR 0035).
- `xl-utils-plugin check`, ruff e pytest inteiro só pelo `verificador` (hook).
- `flet pack` apaga `build/`; exige `_lzma.pyd` e `python3t.dll`; `.iss` é
  UTF-8 com BOM. Flet não é thread-safe: trabalho pesado fora da UI thread.
- AppImage: piso glibc 2.39; janela é `com.appveyor.flet` (Flet ignora
  `FLET_APP_ID`); sem `--web` no executável; teste limpo via Podman + X11
  (`--ipc=host`, `XAUTHORITY`). Print do desktop só da janela do app.
- Documento (S42c2): OCR repete a 4× se a palavra tem < 12 px; `deskew` só roda sem grade na imagem original (girava 0,25° página reta). Limites: linha de fora que é só um número vira “numeração de página”; página com texto, imagem ≥ 25% e sem tabela é lida por OCR no lugar do texto. Tabela (S42c1): `core/table/` usa um motor Tesseract por arquivo (`open_word_engine`, quem chama fecha); em modo posição, continuação de célula exige 1ª coluna vazia (multilinha na 1ª coluna e coluna vazia sem borda ficam fora); testes de imagem desenham a tabela com `tests/table_helpers.draw_table` (fonte padrão do Pillow); medir o print do dono é script fora do Git. PDF só onde a ferramenta passa `accepts_pdf` (`PDF_ACCEPTED` em `check_format`/`resolve_suffix`); PDF tem pseudo-aba `PDF`. Testes escrevem PDF à mão (`tests/pdf_helpers.write_pdf`); spike S28 tem `PROCESSOS.pdf` (60 p.) e `ESCANEADO.pdf`.
- Revisão S41: linhas valem para `abfe645`; conferir o trecho e marcar “SNN feito” na coluna **Sessão**. Pyright: `uv run pyright` (dev, `[tool.pyright]` básico, venv em `.venv`).
- S41b: reparo de leitura só no CSV (ADR 0004); `VaultError` sobe de `AccountStore.list` e vai para `error` no `reload`. S41c: `ToolLayout._busy` (`run`/`save`/`pick`) é o estado ocupado único; erro de entrada é `InputError` (`core/errors.py`), `ValueError` cru é falha inesperada; o log final entra pelo loop (`_show_final_log`), nunca na thread; Mesclar lê colunas em `to_thread` com cache por seleção.
- S41d: pasta do app e gravação atômica só em `shared/appdata.py` (temporário único `nome.XXXX.tmp`); prelúdio e ordem do log em `controllers/loading.load_selected`; lote em `batch.run_each`; Recortar guarda valores em `state.options` (o `on_change` grava; teste dispara o evento); PDF → pseudo-aba em `core.io.list_sheets(path, accepted)`. S41e: `ToolLayout` só monta a tela; `inputs`/`runner`/`saver`/`drive_flow`/`busy` (`tool_*.py`) falam entre si pelo layout (`host._page()`, `host._refresh()`), senão os testes que trocam esses métodos no layout quebram; testes usam `layout.runner._run` etc. S41h: `ResultPanel` guarda o estado (`PanelKind`, `_apply_state` único) e compõe `header`/`actions`/`log` (`result_*.py`), que não chamam `update()`: `LogSection` recebe `page`/`refresh` como lambdas do painel (o `monkeypatch` em `_page`/`_update_now` do painel segue valendo); `set_saving` usa `kind` `running` e `set_save_error` usa `ready`. Pyright acusa `Icon.name` (bug do ícone, no backlog). S41g: cores só por `theme.palette.TOKEN` (`Palette` congelada; `apply` troca o objeto; nunca `from theme import palette`); `conftest` fixa a paleta escura em cada teste, então teste que chama `apply("light")` não restaura. S41f: `manifest.py` reexporta o modelo e `package.py` é só fachada; o `monkeypatch` de `write_sidecar` mira `build`. `plugin_cards` só constrói controles (sem `update()`). Spike S28: `picks.txt` esvazia a cada seletor.  S41j: a regra de I/O do Drive mora em `shared/drive_service.py` (`DriveService`; `DriveDeps` mutável, defaults por `default_factory`); testes trocam `session.service.deps.<campo>`; `plugin_cli` importa `known_icon` só no `check`; `tests/test_layers.py` falha em import proibido (inclusive em função e `TYPE_CHECKING`) e em ciclo, com lista fechada dos 5 ciclos de tipo `tool_*`. S41k: `ARG` em `tests/`: fixture só pelo efeito vira `usefixtures`, posicional ganha `_`, argumento que o código real passa por nome (`multiple`, `mimetypes`, `new`, `autoraise`) fica e leva `# noqa: ARG00x  # motivo`; sem ignore por pasta (o `RUF100` acusa `noqa` velho). `noqa` removido deixa o motivo como comentário. S41i: `# pyright: ignore[regra]  # motivo` só com regra e motivo; `Outcome` (`source`, `log`) e `Logged` (só `log`) são Protocols somente leitura em `ui/pages/batch.py`; `Dispatcher` devolve `object`; `OptionsPanel.control` é propriedade. O `.claude/agents/verificador.md` é cópia das regras gerais: o pyright entra pela tabela Comandos do `AGENTS.md`.
- `.gitignore` tem `*temp*`: arquivo com "temp" no nome (ex.: templates) some do Git.
- Build usa as versões do `uv.lock` (subir o Flet: rodar o Release no CI);
  `.ps1` com BOM, senão o PowerShell 5.1 lê como ANSI.

## Como rodar
`uv run xl-utils` (`--web`) · `uv run ruff check src tests` · `uv run ruff format --check src tests` · `uv run pyright` · `uv run pytest` · `uv run python scripts/check_docs.py` · `uv run xl-utils-plugin --help` · `powershell -ExecutionPolicy Bypass -File scripts/build_windows.ps1` · `bash scripts/build_linux.sh`

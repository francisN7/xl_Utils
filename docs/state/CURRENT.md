# Estado atual

> Handoff entre sessões. Atualizar no fim de toda sessão. Manter ≤60 linhas.

## Sessão

- **Última concluída:** S38 — Sidebar que recolhe em janela estreita
- **Próxima:** S39 — Reordenar antes de recortar (`docs/sessions/S39-reordenar-antes-de-recortar.md`)
- **Ciclo:** 0012 — Backlog inteiro (do mais simples ao mais difícil) e release 0.5.0 na S43 (0011 em `docs/roadmap/0011-plugins-no-inicio-e-correcoes.md`)
- **Retorno:** `dfcf657` — S37 (último antes da S38)
- **Decisões:** ADRs 0015–0037 (adendos: 0018 S25, 0019 S22b, 0021 S23b, 0026 S24).

## Pronto

- S38: `Sidebar.set_compact` (trilho de 72 px abaixo de 900 px) e faixa do menu do topo abaixo de 600 px (`place_menu` em `app.py`, `theme.menu_band`/`set_menu_band_reserved`); `page.on_resize` só redesenha quando o modo muda (ADR 0037).

## Próximo passo

Executar a S39 (questionário de tipos, não convertidos e ordem por aba no início). Dono: conferir a S30 no desktop (Linux e Windows) com arquivo real, trocando o nome no “Salvar”.
Dono, no `xl_U-Plugins`: nota do Vínculo × “só CLIENTES”; Vínculo e `_molde` com `"2.2"` + `first_sheet_only` e `icon`.
Dono, após o push: `ajuda.html`, home e privacidade no Pages e o link do Sobre; Environment `release` + `release.yml` e login no artefato limpo.

## Arquivos-chave

- Versão: `pyproject.toml`, `__init__.py` (o Sobre lê), `installer/xl_utils.iss`; licença: `LICENSE` (FSF, não editar), `LICENSE-EXCEPTION`
- Release: `.github/workflows/release.yml`, `scripts/build_{windows.ps1,linux.sh}`, `packaging/linux/`, `docs/guide/release-{windows,linux}.md`
- Contas: `shared/{accounts,profiles}.py`, `ui/components/{top_menu,account_settings}.py`

## Armadilhas

- `PopupMenuItem` sem submenu; `SubmenuButton` sem `close()`: diálogo via `MenuItemButton` (`--web`: ~1 s).
- Cabeçalhos (ferramentas, Plugins, Início, plugin ilegível, tela cheia da prévia) reservam a faixa do menu só via `theme.menu_band(...)` (some abaixo de 600 px; estado de módulo, zerado no `conftest`); nome/apelido no topo ≤16; `account_for` sem a conta de origem dá `None`; fakes de sessão têm `profile_for`.
- `drive.file` só vê o que o app criou ou o Picker concedeu (até em pasta concedida); `drive_picker.json` vazio = Picker de desktop; testes isolam `LOCALAPPDATA`; Picker JS com token ruim: 403.
- Linux: tudo em `~/.xl_utils/`, token no chaveiro; testes nunca o tocam (`conftest` usa `KeyringVault` em memória).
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
- Plugins: `check` recebe o `.tar.xz`; só o primeiro Executar importa `lib/`; sem sandbox;
  sidecar SHA-256; nada de `extractall`. `api_version` = major + `api_minor` (ADR 0035).
- `xl-utils-plugin check`, ruff e pytest inteiro só pelo `verificador` (hook).
- `flet pack` apaga `build/`; exige `_lzma.pyd` e `python3t.dll`; `.iss` é
  UTF-8 com BOM. Flet não é thread-safe: trabalho pesado fora da UI thread.
- AppImage: piso glibc 2.39; janela é `com.appveyor.flet` (Flet ignora
  `FLET_APP_ID`); sem `--web` no executável; teste limpo via Podman + X11
  (`--ipc=host`, `XAUTHORITY`). Print do desktop só da janela do app.
- Google exige `client_secret` no cliente Desktop mesmo com PKCE (S25).
- `.gitignore` tem `*temp*`: arquivo com "temp" no nome (ex.: templates) some do Git.
- Build usa as versões do `uv.lock` (subir o Flet: conferir o patch do
  `flet-cli`); `.ps1` com BOM, senão o PowerShell 5.1 lê como ANSI.

## Como rodar

`uv run xl-utils` (`--web`) · `uv run ruff check src tests` · `uv run ruff format --check src tests` · `uv run pytest` · `uv run python scripts/check_docs.py` · `uv run xl-utils-plugin --help` · `powershell -ExecutionPolicy Bypass -File scripts/build_windows.ps1` · `bash scripts/build_linux.sh`

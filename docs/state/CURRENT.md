# Estado atual

> Handoff entre sessões. Atualizar no fim de toda sessão. Manter ≤60 linhas.

## Sessão

- **Última concluída:** S27 — Ajuda no site, aberta pelo Sobre (fecha o ciclo 0010)
- **Próxima:** S28 — Verificação de plugins com o Vínculo (`docs/sessions/S28-verificar-plugins-com-vinculos.md`)
- **Ciclo:** 0011 — Plugins no Início e correções (0010 em `docs/roadmap/0010-drive-e-ajuda-no-app.md`)
- **Retorno:** `01d286f` — docs: backlog (último commit antes da S27)
- **Decisões:** ADRs 0015–0034 (adendos: 0018 S25, 0019 S22b, 0021 S23b, 0026 S24).

## Pronto

- S27: ajuda de uso em `docs/ajuda.html` (fonte única das regras; `architecture.md` cita), aberta por Ajuda no Sobre (ADR 0034).
- S26: GPL-3.0-or-later + `LICENSE-EXCEPTION` (plugins, ADR 0033); Sobre pela versão no rodapé (`shared/about.py`).

## Próximo passo

Executar a S28 (ciclo 0011: S28 → S29 → S30 → S31); `uv lock --upgrade` abre o ciclo.
Dono, após o push: `ajuda.html`, home e privacidade no Pages e o link do Sobre;
Environment `release` + `release.yml` e login no artefato limpo.

## Arquivos-chave

- Versão: `pyproject.toml`, `__init__.py` (o Sobre lê), `installer/xl_utils.iss`; licença: `LICENSE` (FSF, não editar), `LICENSE-EXCEPTION`
- Release: `.github/workflows/release.yml`, `scripts/build_{windows.ps1,linux.sh}`, `packaging/linux/`, `docs/guide/release-{windows,linux}.md`
- Contas: `shared/{accounts,profiles}.py`, `ui/components/{top_menu,account_settings}.py`

## Armadilhas

- `PopupMenuItem` sem submenu; `SubmenuButton` sem `close()`: diálogo via `MenuItemButton` (`--web`: ~1 s).
- Cabeçalhos reservam `theme.TOP_MENU_RESERVE`; nome/apelido no topo ≤16;
  `account_for` sem a conta de origem dá `None`; fakes de sessão têm `profile_for`.
- `drive.file` só vê o que o app criou ou o Picker concedeu (até em pasta
  concedida); `drive_picker.json` vazio = Picker de desktop; testes isolam
  `LOCALAPPDATA` no `conftest`. Picker JS com token ruim: 403 sem callback.
- No Linux tudo fica em `~/.xl_utils/`; o token vai para o chaveiro e os
  testes nunca o tocam (`conftest` troca `KeyringVault` por um em memória).
- `check_docs.py` exige todo `src/xl_utils/**/*.py` citado pelo caminho em
  `architecture.md` → **Mapa dos módulos** ou no code tour.
- Spikes em `artifacts/` (S27: `spike_s27/`), fora do Git e já limpos por fora: não conte com spike antigo.
- `docs/assets/` e `docs/*.html` (site): mudar republica o Pages (ADR 0019).
- Regra de uso mudou: atualizar `docs/ajuda.html`, não a prosa do `architecture.md` (ADR 0034).
- `assets/` na raiz, fora do wheel; `ft.Image` recebe bytes. Diálogo: largura por `page.width`.
- Plugins: `check` recebe o `.tar.xz`; só o primeiro Executar importa `lib/`;
  sem sandbox; sidecar SHA-256; nada de `extractall`.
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

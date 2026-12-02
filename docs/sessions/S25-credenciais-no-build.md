# S25 — Credenciais do Google no build

> **Ciclo 0010:** segunda sessão, depois do Picker JS (S24). Item 1 do backlog
> do ciclo.

## Objetivo

O instalador e o AppImage já saem com o cliente OAuth, a API key e o número do
projeto embutidos: quem recebe o app entra com Google sem importar JSON nem
criar `drive_picker.json`, e nada disso vai para o Git.

## Fora de escopo

- Trocar escopo, pedir verificação do Google ou mudar o Picker (S24).
- Assinatura de código, auto-update ou publicar release (`release.yml` só roda
  com `confirmar=build`, pelo dono).
- Tela para digitar a API key no app.

## Tarefas

1. Decidir a fonte no build: segredos do GitHub Actions no `release.yml` e, no
   build local, os arquivos de `%LOCALAPPDATA%`/`~/.xl_utils/` (questionário
   se houver dúvida).
2. `scripts/build_windows.ps1` e `scripts/build_linux.sh`: preencher
   `configs/drive_client.json` e `configs/drive_picker.json` **na cópia do
   build** (`site-packages/xl_utils/configs`), nunca no repositório; falhar
   claro se faltar algo e o modo exigir credenciais.
3. Conferir a ordem de leitura: override local continua vencendo o embutido
   (`drive_auth.load_client`, `drive_web_pick.load_picker_config`).
4. Proteção: check (teste ou `check_docs`) de que os dois JSON de `configs/`
   no Git seguem vazios.
5. Smoke test do artefato: o app empacotado lê as credenciais embutidas.
6. Atualizar `docs/guide/setup.md`, `release-windows.md`, `release-linux.md`,
   ADR (adendo do 0018 ou 0026) e CHANGELOG.

## Aceite

- [ ] Instalador e AppImage abrem o login do Google sem pedir o JSON.
- [ ] O Picker JS funciona no artefato sem `drive_picker.json` local.
- [ ] `git grep` não acha client_id, segredo nem API key reais no repositório.
- [ ] Build sem credenciais falha com mensagem clara (ou gera build sem Drive,
  conforme a decisão).
- [ ] `ruff`, `pytest` e `uv run python scripts/check_docs.py` verdes.

## Orçamento de contexto (~90 linhas, ponto de partida)

Ler `.github/workflows/release.yml`, as linhas de `configs` em
`scripts/build_windows.ps1` e `scripts/build_linux.sh`, `drive_auth.load_client`
e `drive_web_pick.load_picker_config`, e o ADR 0021 (adendo S23b). Se a
qualidade exigir mais, leia o necessário e diga o que leu além.

## Arquivos prováveis

- `scripts/build_windows.ps1`, `scripts/build_linux.sh`,
  `.github/workflows/release.yml`
- `src/xl_utils/configs/`, `tests/` (check dos modelos vazios)
- `docs/guide/setup.md`, `docs/guide/release-windows.md`,
  `docs/guide/release-linux.md`, `CHANGELOG.md`

## Riscos

- Segredo vazar em log do CI: nunca `echo`; mascarar e gravar por arquivo.
- `flet pack` apaga `build/`: gravar as credenciais depois de instalar o wheel
  e antes do `--add-data`.
- O `client_secret` de app desktop não é confidencial, mas no Windows o import
  local grava cifrado por DPAPI; o embutido fica em texto no pacote (aceito no
  ADR 0018, conferir).

## Próximo depois desta

Sobre o app (item 2 do backlog do ciclo; conferir `docs/roadmap/main.md`).

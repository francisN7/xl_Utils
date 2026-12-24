# Estado atual

> Handoff entre sessões. Atualizar no fim de toda sessão. Manter ≤60 linhas.

## Sessão

- **Última concluída:** S50 — ícone de status e tema por aba no `--web`
- **Próxima:** S51 — repositório no padrão das skills (`docs/sessions/S51-padrao-das-skills.md`)
- **Ciclo:** 0014 — erros de tela e acabamento (0013 em `docs/roadmap/0013-api-e-contrato-de-plugins.md`)
- **Retorno:** `7f49524` — docs: backlog do ciclo 0014 em duas partes (último antes da S50)
- **Decisões:** ADRs 0015–0044 (adendos: 0004 S41b, 0007 S41c, 0018 S25/S41c, 0019 S22b, 0021 S23b, 0026 S24, 0030 S41b, 0036 S45b, 0038 S41a, 0043 S45b; 0035 S47). **Em aberto:** nenhuma.

## Pronto

- App 0.6.1 sem release (a publicada é a 0.6.0): plugins nas APIs 2 e 3, área livre e página própria do plugin (ADR 0044).
- Entregas por sessão: `docs/roadmap/` (`main.md` e ciclos fechados).

## Próximo passo

- Executar a S51. A publicação da 0.7.0 é o item 21 do ciclo, o último.
- Dono: olhar a troca de tema numa janela visível (os títulos demoraram a mudar de cor na conferência).
- Dono: push dos commits desde a S49b (a tag `v0.6.0` já está no GitHub).
- Dono: alerta do Pillow no GitHub (dispensar ou deixar aberto).
- Dono: commitar no `xl_U-Plugins` o que a S47 editou lá (guia e `vinculos.md`).
- Dono: regras de design 1.4 sem commit em `~/Apps/Rules` e sem levar aos outros projetos.
- Dono: reenviar `session-start` e `project-context-init` (`agent-skills/dist/`) em claude.ai → Skills.
- Dono: no desktop, conferir Copiar log/diagnóstico (no `--web` avisou “Não foi possível copiar.”).
- Dono: testar o CNJ com o PDF real de 1852 páginas (tempo e aba REVISAR).
- Dono, no `xl_U-Plugins`: nota do Vínculo × “só CLIENTES”.
- Dono: conferir no Pages `ajuda.html`, home, privacidade e o link do Sobre; login no artefato limpo.

## Arquivos-chave

- Versão: `pyproject.toml`, `__init__.py` (o Sobre lê), `installer/xl_utils.iss`; licença: `LICENSE` (FSF, não editar), `LICENSE-EXCEPTION`
- Release: `.github/workflows/release.yml`, `scripts/build_{windows.ps1,linux.sh}`, `packaging/linux/`, `docs/guide/release-{windows,linux}.md`
- Contas: `shared/{accounts,profiles}.py`, `ui/components/{top_menu,account_settings}.py`

## Armadilhas

- As demais, por área: `docs/guide/armadilhas.md` (procure com `grep` antes de mexer).
- Tema: cores só por `theme.palette.TOKEN`, nunca `from theme import palette`; o `conftest` fixa a paleta escura, e teste que chama `apply("light")` não a restaura.
- O Flet ignora trocar um controle por outro “igual” (duas `Column` vazias): teste de troca de página precisa de conteúdo diferente; `scroll` em coluna de diálogo estica a caixa (use `AlertDialog.scrollable`). `PopupMenuItem` sem submenu; `SubmenuButton` sem `close()`: diálogo via `MenuItemButton` (`--web`: ~1 s).
- Mudou `disabled`/`visible` e vai esperar trabalho assíncrono? Chame `_refresh()` antes: sem `update()` o cliente segue com o estado velho (bug da S37). Spike S28 aceita atraso de leitura: `--atraso SEGUNDOS` (`s37-slow`, 8562).
- `.gitignore` barra planilha, PDF e pacote em qualquer pasta: fixture nova desses tipos precisa de exceção `!caminho`, senão some do Git.

## Como rodar
`uv run xl-utils` (`--web`) · `uv run ruff check src tests` · `uv run ruff format --check src tests` · `uv run pyright` · `uv run pytest` · `uv run python scripts/check_docs.py` · `uv run xl-utils-plugin --help` · `powershell -ExecutionPolicy Bypass -File scripts/build_windows.ps1` · `bash scripts/build_linux.sh`

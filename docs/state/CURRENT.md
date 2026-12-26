# Estado atual

> Handoff entre sessões. Atualizar no fim de toda sessão. Manter ≤60 linhas.
> `Retorno:` é o hash do commit em que a sessão começou (ponto de retorno).

## Sessão

- **Última concluída:** S64 — etiqueta do topo acompanha execução, falha e cancelamento
- **Próxima:** S65 — nome do plugin no diálogo de voltar versão (`docs/sessions/S65-nome-no-dialogo.md`)
- **Ciclo:** 0014 — erros de tela e acabamento (0013 em `docs/roadmap/0013-api-e-contrato-de-plugins.md`)
- **Retorno:** `d9833a9` — S63 (último antes da S64)
- **Decisões:** ADRs 0015–0044 (adendos: 0004 S41b, 0007 S41c, 0018 S25/S41c, 0019 S22b, 0021 S23b, 0026 S24, 0030 S41b, 0036 S45b, 0038 S41a, 0043 S45b; 0035 S47).

## Pronto

- Plugins nas APIs 2 e 3, área livre e página própria do plugin (ADR 0044). Entregas: `docs/roadmap/`.

## Próximo passo

- Abrir a S65 (porte P, precisa de galeria). A publicação da 0.7.0 é o item 21 do ciclo, o último.

## Pendências do dono

- Alerta do Pillow no GitHub.
- Sem execução real: opções de lint de outras stacks e o fluxo sem Git.

## Release e decisões

- App 0.6.1 sem release; a publicada é a 0.6.0. Nenhuma decisão aberta.

## Arquivos-chave

- Versão: `pyproject.toml`, `__init__.py` (o Sobre lê), `installer/xl_utils.iss`; licença: `LICENSE` (FSF, não editar), `LICENSE-EXCEPTION`
- Release: `.github/workflows/release.yml`, `scripts/build_{windows.ps1,linux.sh}`, `packaging/linux/`, `docs/guide/release-{windows,linux}.md`
- Contas: `shared/{accounts,profiles}.py`, `ui/components/{top_menu,account_settings}.py`

## Armadilhas

- As demais, por área: `docs/guide/armadilhas.md` (procure com `grep` antes de mexer).
- Janela estreita: só `ui/responsive.py`, mudando propriedades; `expand=None` em `Row(wrap=True)` (ADR 0037, adendo).
- Tema: cores só por `theme.palette.TOKEN`, nunca `from theme import palette`; o `conftest` fixa a paleta escura, e teste que chama `apply("light")` não a restaura.
- O Flet ignora trocar um controle por outro “igual” (duas `Column` vazias): teste de troca de página precisa de conteúdo diferente; `scroll` em coluna de diálogo estica a caixa (use `AlertDialog.scrollable`). `PopupMenuItem` sem submenu; `SubmenuButton` sem `close()`: diálogo via `MenuItemButton` (`--web`: ~1 s).
- Mudou `disabled`/`visible` e vai esperar trabalho assíncrono? Chame `_refresh()` antes: sem `update()` o cliente segue com o estado velho (bug da S37). Spike S28 aceita atraso de leitura: `--atraso SEGUNDOS` (`s37-slow`, 8562).
- `.gitignore` barra planilha, PDF e pacote em qualquer pasta: fixture nova desses tipos precisa de exceção `!caminho`, senão some do Git.

## Como rodar

```bash
uv run xl-utils   # --web: no navegador · plugins: uv run xl-utils-plugin --help
uv run ruff check src tests && uv run ruff format --check src tests && uv run pyright && uv run pytest
bash scripts/build_linux.sh   # Windows: scripts/build_windows.ps1 · docs: comando no AGENTS.md
```

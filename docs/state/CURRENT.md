# Estado atual

> Handoff entre sessões. Atualizar no fim de toda sessão. Manter ≤60 linhas.
> `Retorno:` é o hash do commit em que a sessão começou (ponto de retorno).

## Sessão

- **Última concluída:** S51c — agentes e skills em qualquer stack e sem Git
- **Próxima:** S52 — botão do Google no Início rolado (`docs/sessions/S52-inicio-rolado-botao-google.md`)
- **Ciclo:** 0014 — erros de tela e acabamento (0013 em `docs/roadmap/0013-api-e-contrato-de-plugins.md`)
- **Retorno:** `99cb8f8` — S51b: hook, roadmap e spec (último antes da S51c)
- **Decisões:** ADRs 0015–0044 (adendos: 0004 S41b, 0007 S41c, 0018 S25/S41c, 0019 S22b, 0021 S23b, 0026 S24, 0030 S41b, 0036 S45b, 0038 S41a, 0043 S45b; 0035 S47).

## Pronto

- Plugins nas APIs 2 e 3, área livre e página própria do plugin (ADR 0044). Entregas: `docs/roadmap/`.

## Próximo passo

- Executar a S52. A publicação da 0.7.0 é o item 21 do ciclo, o último.

## Pendências do dono

- Olhar a troca de tema numa janela visível (os títulos demoraram a mudar de cor na conferência).
- Push dos commits desde a S49b, do `agent-skills` e de `~/Apps/Rules` (a tag `v0.6.0` já está no GitHub); alerta do Pillow.
- No `xl_U-Plugins`: commitar o que a S47 editou (guia e `vinculos.md`); nota do Vínculo × “só CLIENTES”.
- Hook novo (Guia 1.7) e regras de design 1.4 sem levar a `painel`, `lebot`, `compasys`, `livros-voluntarios`, `sFast` e `xl_U-Plugins`: o hook antigo libera commit com relatório vermelho.
- Reenviar `session-start`, `project-context-init`, `docs-review` e `sincronizar-regras` (`agent-skills/dist/`) em claude.ai → Skills; no `lebot`, organizar o backlog antes de levar o check novo.
- Opcional: teste versionado dos dois checks de docs no `agent-skills`. Sem execução real: opções de lint de outras stacks e o fluxo sem Git.
- No desktop: Copiar log/diagnóstico (no `--web` avisou “Não foi possível copiar.”); CNJ com o PDF de 1852 páginas.
- Conferir no Pages `ajuda.html`, home, privacidade e o link do Sobre; login no artefato limpo.

## Release e decisões

- App 0.6.1 sem release; a publicada é a 0.6.0. Nenhuma decisão aberta.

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

```bash
uv run xl-utils   # --web: no navegador · plugins: uv run xl-utils-plugin --help
uv run ruff check src tests && uv run ruff format --check src tests && uv run pyright && uv run pytest
bash scripts/build_linux.sh   # Windows: scripts/build_windows.ps1 · docs: comando no AGENTS.md
```

# S26 — Sobre o app

> **Ciclo 0010:** terceira sessão, depois das credenciais no build (S25). Item 2
> do backlog do ciclo.

## Objetivo

O app mostra, num lugar fixo, a versão, os créditos, a licença e o link para o
repositório no GitHub, nos temas escuro e claro.

## Fora de escopo

- Ajuda ( i ) por ferramenta (item 3 do backlog).
- Checar atualização, auto-update ou baixar release.
- Mudar o menu de perfis além do ponto de entrada do Sobre.

## Tarefas

1. Decidir o lugar (painel de perfil ou rodapé da sidebar) com galeria de
   opções, como pedem as regras de design (questionário).
2. Versão de uma fonte só: `xl_utils.__version__` (`src/xl_utils/__init__.py`),
   sem duplicar texto.
3. Diálogo ou página Sobre: versão, créditos, licença (do `LICENSE`) e link do
   repositório aberto no navegador padrão; largura calculada por `page.width`.
4. Testes headless da UI (abre, mostra a versão, link certo, tema).
5. Atualizar `docs/reference/ui.md`, code tour/arquitetura se surgir módulo
   novo, e o CHANGELOG.

## Aceite

- [ ] Sobre abre no desktop e no `--web`, nos dois temas, com a versão atual.
- [ ] O link abre o repositório no navegador padrão.
- [ ] `ruff`, `pytest` e `uv run python scripts/check_docs.py` verdes.

## Orçamento de contexto (~90 linhas, ponto de partida)

`docs/reference/ui.md` → **Layout**, `ui/components/top_menu.py` (painel) e a
sidebar em `app.py`; `docs/rules/regras-de-design.md`. Se a qualidade exigir
mais, leia o necessário e diga o que leu além.

## Arquivos prováveis

- `src/xl_utils/app.py`, `src/xl_utils/ui/components/top_menu.py`
- `src/xl_utils/ui/components/` (novo componente do Sobre)
- `tests/test_top_menu.py` ou `tests/test_sidebar_navigation.py`

## Riscos

- `PopupMenuItem` não tem submenu e `SubmenuButton` não tem `close()` (ver
  Armadilhas do CURRENT): entrada que abre diálogo é `MenuItemButton`.
- No `--web` o diálogo chega cerca de 1 s depois.
- Diálogo de largura fixa corta em 125%.

## Próximo depois desta

S27 — Ajuda ( i ) em cada ferramenta (conferir `docs/roadmap/main.md`).

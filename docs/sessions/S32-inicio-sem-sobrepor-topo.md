# S32 — “Entrar com Google” sem cobrir o título do Início

> **Ciclo 0012:** item 1 de **Do ciclo, em ordem** (`docs/roadmap/main.md`).

## Objetivo

No Início, o título “O que você precisa fazer hoje?” e o subtítulo nunca ficam
sob o menu do topo (“Entrar com Google” ou o nome da conta), em nenhuma largura.

## Contexto

- Visto na S31 (`--web`, ~800 px, dois temas): o botão do topo cobre o “?”.
- As páginas de ferramenta e a área Plugins reservam a faixa do topo com
  `padding=ft.Padding.only(bottom=16, right=theme.TOP_MENU_RESERVE)`
  (`ui/components/tool_layout.py` l. 220, `ui/pages/plugins.py` l. 200);
  `theme.TOP_MENU_RESERVE = 220`.
- O cabeçalho do Início (`ui/pages/home.py:HomePage._build`, a `ft.Column` com
  o título `FONT_HERO` e o subtítulo) não reserva nada.
- `set_plugins` refaz o `HomePage.control` inteiro: a mudança fica no
  `_build`, sem mexer na grade fora da tela (armadilha no CURRENT).

## Fora de escopo

- Sidebar que não recolhe em janela estreita (S38).
- Mudar o menu do topo, o `TOP_MENU_RESERVE` ou o tamanho do título.

## Tarefas

1. Envolver o cabeçalho do Início num `ft.Container` com
   `padding=ft.Padding.only(right=theme.TOP_MENU_RESERVE)`, como as demais
   páginas; a grade de cartões continua com a largura toda.
2. Conferir se o Sobre, o Drive ou outra página sem `ToolLayout` tem o mesmo
   problema (`grep -rn "FONT_HERO\|FONT_TITLE" src/xl_utils/ui`); corrigir só
   o que estiver na mesma situação.
3. Teste em `tests/test_home.py`: o cabeçalho reserva `TOP_MENU_RESERVE` à
   direita.
4. `verificador-visual` em `--web`: ~800, ~1100 e ~1440 px, temas escuro e
   claro, deslogado (“Entrar com Google”) e, se der, logado com nome longo
   (até 16 caracteres); título inteiro e sem sobreposição; console limpo.
5. `docs/reference/ui.md` (seção **Início**) e `CHANGELOG.md` (Fixed).

## Aceite

- [ ] Título e subtítulo do Início nunca sob o menu do topo, nas três larguras e nos dois temas.
- [ ] Cartões com a mesma largura de antes.
- [ ] `ruff`/`pytest`/`check_docs` verdes.

## Orçamento de contexto (~250 linhas, ponto de partida)

`ui/pages/home.py` (`_build`, ~60 linhas), `tool_layout.py` l. 180–225,
`tests/test_home.py`, seção **Início** de `docs/reference/ui.md`.

## Arquivos prováveis

`src/xl_utils/ui/pages/home.py`, `tests/test_home.py`, `docs/reference/ui.md`, `CHANGELOG.md`.

## Riscos

- Em janela estreita, 220 px a menos podem quebrar o título em mais linhas:
  conferir em ~800 px; a 375 px o problema é da sidebar (S38).
- O spike da S31 (`artifacts/spike_s31/web.py`, porta 8561) serve para o
  `--web` com perfil isolado.

## Próximo depois desta

S33 — Rótulos longos das opções de plugin sem corte (conferir `docs/roadmap/main.md`).

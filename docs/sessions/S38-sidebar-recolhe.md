# S38 — Sidebar que recolhe em janela estreita

> **Ciclo 0012:** item 7 de **Do ciclo, em ordem** (`docs/roadmap/main.md`).

## Objetivo

Em janela estreita, a sidebar deixa de ocupar ~260 px e o conteúdo (título do
Início, cartões, ferramentas) fica legível, em todas as telas.

## Contexto

- Visto na S31 (`--web`, 375 px): sobram ~65 px para o conteúdo; o título do
  Início quebra quase letra a letra e os cartões mostram só o ícone.
- `ui/components/sidebar.py`: `Sidebar.control` com `width=260` (l. ~87),
  itens em `_item` (l. ~110), rodapé com Plugins, tema e versão (`_footer`).
- `app.py`: `shell = ft.Row([sidebar.control, body])` (l. ~142); desktop tem
  `page.window.min_width = 980` (l. 40), então o caso estreito é sobretudo o
  `--web` (e janela de desktop no limite).
- Menu do topo (`TopMenu`) fica sobre o conteúdo à direita
  (`theme.TOP_MENU_RESERVE`): o modo recolhido não pode cair embaixo dele.

## Decisão a tomar no início (questionário ao dono)

- Abaixo de que largura recolher (ex.: < 900 px de página).
- Forma: (a) trilho só de ícones (~72 px, rótulo no tooltip) ou (b) sidebar
  escondida com botão ☰ que a abre por cima do conteúdo.
- Se o dono pode recolher à mão em janela larga (e se isso fica nas preferências).

## Fora de escopo

- Redesenhar a sidebar larga; mudar `min_width` do desktop; layout mobile das
  páginas além do que a largura liberada resolve.

## Tarefas

1. Ouvir a largura da página (`page.on_resize`/`on_resized` no Flet 1.x) em
   `app.py` e passar à `Sidebar` um modo `compact` (sem refazer páginas).
2. Implementar o modo decidido em `sidebar.py` (seleção, tema, Sobre e
   Plugins seguem funcionando; tooltips com o nome).
3. Testes headless em `tests/test_sidebar_navigation.py`: alternar o modo por
   largura, item selecionado preservado, clique navega nos dois modos.
4. `verificador-visual` no `--web` (`xl-utils-web`, porta 8550) a 375, 800 e
   1440 px, dois temas: título do Início legível, cartões com texto, nada sob o
   menu do topo, console limpo.
5. `docs/reference/ui.md` (sidebar) e `CHANGELOG.md` (Changed).

## Aceite

- [ ] A 375 px o conteúdo ocupa a maior parte da largura e o título do Início lê bem.
- [ ] Navegação, tema e Sobre funcionam no modo recolhido.
- [ ] Testes novos; `ruff`/`pytest`/`check_docs` verdes.

## Orçamento de contexto (~300 linhas, ponto de partida)

`sidebar.py` inteiro (~240); `app.py` l. 30–173; `tests/test_sidebar_navigation.py`
(padrão); seção sidebar de `docs/reference/ui.md` e `docs/rules/` de design.

## Arquivos prováveis

`src/xl_utils/app.py`, `src/xl_utils/ui/components/sidebar.py`,
`tests/test_sidebar_navigation.py`, `docs/reference/ui.md`, `CHANGELOG.md`.

## Riscos

- Evento de resize dispara muito: só refazer quando o modo muda.
- Início: `set_plugins` refaz o `HomePage.control`; mexer na grade fora da tela
  dessincroniza o Flet (armadilha do `CURRENT.md`).
- Flet não é thread-safe: o resize chega no loop; nada de thread.

## Próximo depois desta

S39 — Reordenar antes de recortar (conferir `docs/roadmap/main.md`).

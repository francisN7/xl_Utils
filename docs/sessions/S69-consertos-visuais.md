# S69 — Consertos visuais

**Porte:** M

**Design:** precisa de galeria (respondida; falta a aprovação final)

## Objetivo

Os cinco defeitos visuais dos itens 1–5 do ciclo 0016 corrigidos, com galeria
aprovada pelo dono antes do código.

## Fora de escopo

Início (itens 6 e 7), andamento real (8), páginas de retorno (9). Simbologia de
cores (10): vira a S70; avisos em vermelho e o × do Drive não mudam aqui. Trocar o
`MUTED` no app inteiro: recusado na S61 (ADR 0013, adendo).

## Escolhas do dono (galeria e cards, 2026-12-28)

- **1: A** — descrição do cabeçalho em `SECONDARY_TEXT`.
- **2a: A** — vermelho ajustado: `#FF7B7B` (escuro), `#A8281B` (claro). **2b: A** — em todo texto de erro sobre cartão; ícone e borda seguem `RED`.
- **3: nenhuma** — o botão da conta rola com o conteúdo, sai da tela e volta no topo; nunca cobre cartão; em toda tela que rola inteira.
- **4: A** — caixa do log na largura do cartão.
- **5a: B** — nome em até 2 linhas, reticências e dica. **5b: B** — “Abas / contagem / Todas / Limpar” numa linha. **5c: A** — até 980 px os botões de Plugins descem, lado a lado, abaixo do texto.

## Tarefas

**Lote 0 — ver e aprovar (sem commit; tudo em `artifacts/`)**

1. [x] Spike `artifacts/spike_s69/`
2. [x] Itens 3, 4 e 5 reproduzidos (`artifacts/galeria_s69/capturas/`)
3. [x] Galeria `artifacts/galeria_s69/index.html` respondida (escolhas acima)
4. [x] ⚠ dono: aprovação final do conjunto, num card, com as duas exceções do item 3 (tarefa 8). Nada abaixo começa antes.

**Lote 1 — contraste (5 e 6 independentes)**

5. [x] `SECONDARY_TEXT` na descrição — `ui/components/tool_layout.py:151` · verificar: `uv run pytest tests/test_theme.py tests/test_layout.py` · direto
6. [x] Token `ERROR_TEXT` em `Palette`, `DARK` e `LIGHT` (`ui/theme.py:27`, `:52`, `:80`) e nos textos de erro sobre cartão, painel ou diálogo:
   - **Trocar:** `plugin_cards.py:110` e `:256`, `sheet_selector.py:185`, `file_input.py:238` e `:339`, `result_log.py:191`, `plugin_page.py:341`, `top_menu.py:159`, `account_settings.py:198` (em `ui/components/`) e `ui/pages/merge.py:66`.
   - **Ficam em `RED`:** ícones, bordas, etiqueta (`tool_badge.py`), `plugin_cards.py:447` (S70) e texto sobre o fundo da página, que já passa (4,53:1): `merge.py:88`, `plugin_tool.py:345`, `plugins.py:668`.
   verificar: par `ERROR_TEXT` × `SURFACE` e × `BACKGROUND_DEEP` nos dois temas em `tests/test_theme.py` (`:78`, `:115`); ajustar `tests/test_top_menu.py:286` e `:481` · direto

**Lote 2 — botão da conta e log (7 → 8 → 9; 10 independente)**

7. [x] Uma rolagem só em Plugins: tirar `scroll` e `expand` de `self._list` (`ui/pages/plugins.py:105`); rola a coluna de fora (`:288`) · verificar: `uv run pytest tests/test_plugins_ui.py tests/test_plugins_busy.py` · direto
8. [x] Botão acompanha a rolagem — `app.py`. O overlay não muda de pai nem é duplicado; só muda o `top`:
   - `HomePage` (`ui/pages/home.py:183`, repassar em cada `_build`) e `PluginsPage` recebem `on_scroll` e o põem na coluna que rola. São as duas únicas telas que rolam inteiras; nas ferramentas e na pergunta de plugin o cabeçalho é parado.
   - No app: `top = base - min(max(event.pixels, 0), 96)`, `base` = 18. `place_menu` (`:252`) usa a mesma função. Ignorar evento de tela que não é a `current` (inércia após a troca).
   - O handler chama `ft.context.disable_auto_update()` e, só se o `top` mudou, `menu_overlay.update()`; sem isso o Flet compara a página inteira a cada evento.
   - `show` e `open_plugin`: zerar o deslocamento e atualizar o overlay só quando `content.content` troca de controle; clicar em “Início” já no Início não remonta a tela.
   - **Exceções:** abaixo de 600 px o menu fica parado na faixa própria (não cobre nada); na página desenhada pelo plugin a rolagem é dele, o app não a recebe.
   verificar: `tests/test_theme.py` (molde em `:352`): rola, some, volta, troca de tela, evento atrasado, abaixo de 600 · direto
9. [x] Antes do commit, ver no `--web` a 1280×640, Início e Plugins: rolar devagar, rápido e voltar ao topo; ir a outra tela e voltar; abrir o menu, rolar; trocar o tema rolado. Rolado até o fim, aumentar a janela, cruzar 981 e 801 e remover plugins: o Flutter pode corrigir a posição sem evento e o botão ficaria sumido no topo. Se ficar, zerar a rolagem (`await coluna.scroll_to(offset=0)`) e o `top` quando a janela ou a lista mudar com o botão deslocado. Tremor ou atraso visível: ⚠ conselheiro, sem trocar o comportamento aprovado · verificador-visual
10. [x] `horizontal_alignment=STRETCH` na `ft.Column` de `self.control` — `ui/components/result_log.py:77` (causa provável, não testada) · verificar: propriedade em `tests/test_result_panel_s41c.py` e captura a 1280×800 · direto

**Lote 3 — janela estreita (independentes)**

11. [x] Nome com `max_lines=2`, `ELLIPSIS` e `tooltip=path.name`, em toda largura — `ui/components/file_input.py:326` · verificar: teste em `tests/test_layout_inputs.py` · direto
12. [x] Linha “Abas” abaixo de 700 px (`SPLIT_BREAKPOINT`), via `responsive.register` — `ui/components/sheet_selector.py:81`: `spacing` 4; botões com fonte `FONT_XS`, `padding` 4 e `width` explícita (o mínimo do Material é 64 px e estoura os ~212 px úteis). Manter `wrap=True`: contagem longa quebra em vez de cortar. Largo não muda · verificar: teste dos dois lados em `tests/test_responsive.py`; captura a 375 em modo toque com “1 de 1” e “12 de 12” · direto
13. [x] Topo de Plugins — `ui/pages/plugins.py:55` e `:275`: separar `_stack_header` em dois registros na mesma `Row`. Abaixo de 981: `wrap` e texto na largura toda (`expand=None`). Abaixo de 801: botões em `FULL_WIDTH`, um por linha, como hoje (S62). Cartões seguem em 801 · verificar: 800, 801, 980 e 981 em `tests/test_responsive.py` · direto

**Fecho**

14. [x] Conferir no `--web` (`uv run python scripts/web_isolado.py artifacts/spike_s69 --porta 8569`), dois temas: cartão de erro e troca de tema; Plugins a 600, 800, 801, 900, 980, 981 e 1200; nome longo e “Abas” a 375 · verificador-visual
15. [ ] Docs: `docs/reference/ui.md` (Layout e tabela de tokens), adendos nos ADRs 0013 (`ERROR_TEXT`) e 0037 (botão que rola; o “Aceito” de 900 a 1000 muda), `CHANGELOG.md`; protocolo do `AGENTS.md` com a spec da S70 · direto

Validação (`verificador`) uma vez por lote, antes do commit `S69: …`.

## Aceite

- [ ] Conjunto aprovado antes do código
- [ ] Textos dos itens 1 e 2 com ao menos 4,5:1, nos dois temas
- [ ] Botão da conta não cobre cartão no Início nem em Plugins, e volta no topo
- [ ] Itens 4 e 5 conferidos no `--web`; lint, tipos, testes e docs verdes

## Arquivos prováveis

`src/xl_utils/app.py`, `ui/theme.py`, `ui/pages/{home,plugins,merge}.py`, os
componentes citados e os testes. Ler antes: `docs/guide/armadilhas.md` (`grep`).

## Riscos

- Filho direto de `Row(wrap=True)`: `expand=None`, nunca `False` (janela cinza).
- Só mudar propriedades; nunca trocar o pai (ADR 0037).
- Cor por `theme.palette.TOKEN`; hex único na paleta (a troca mapeia por valor).

## Próximo depois desta

S70: simbologia de cores do app (item 10 em `docs/roadmap/main.md`).

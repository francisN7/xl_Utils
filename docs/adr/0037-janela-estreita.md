# ADR 0037 — Janela estreita: trilho de ícones e faixa do menu do topo

- **Status:** aceita
- **Data:** 2026-12-07
- **Sessão:** S38

## Contexto

A sidebar tinha 260 px fixos (ADR 0003) e os cabeçalhos das páginas reservam
`TOP_MENU_RESERVE` (220 px) à direita para o menu do topo, que flutua sobre o
conteúdo. A 375 px de página (visto no `--web` na S31) sobravam ~65 px para o
conteúdo; só recolher a sidebar não bastou, porque a reserva do menu comia quase
tudo o que sobrava (~30 px para o título). O desktop tem `min_width` de 980 px,
então o caso estreito é sobretudo o navegador.

## Decisão

1. **Trilho abaixo de 900 px** (`sidebar.COMPACT_BREAKPOINT`): a sidebar vira
   trilho só de ícones de 72 px, com o nome no tooltip; tema vira ícone e a
   versão fica só com a bolinha que abre o Sobre. Automático, sem botão nem
   preferência (escolha do dono). Trilho em vez de ☰: a navegação fica sempre
   à vista, sem clique a mais.
2. **Faixa do menu abaixo de 600 px** (`theme.TOP_BAR_BREAKPOINT`): o conteúdo
   desce `TOP_BAR_HEIGHT` (56 px) e o menu do topo fica nessa faixa, no mesmo
   `Stack` de sempre; os cabeçalhos deixam de reservar os 220 px. O menu nunca
   muda de pai: a primeira versão o movia para uma linha acima do conteúdo e o
   cliente Flet perdia a sincronia (“dropped a patch for unknown control”).
   Entre 600 e 900 px o menu continua flutuando, porque ali a reserva cabe e a
   faixa custaria altura à toa.
3. **Reserva por registro.** Cabeçalho que reserva a faixa é criado com
   `theme.menu_band(container)`; `theme.set_menu_band_reserved` troca o padding
   de todos os vivos (referência fraca), inclusive os fora da tela (tela cheia
   da prévia, página ainda não aberta), e o que for montado depois já nasce no
   modo certo. Só o que está à vista vai ao cliente (`update` do corpo); o
   resto leva o padding novo ao ser montado. As páginas nunca são refeitas no
   resize.
4. **Só no modo que muda.** `page.on_resize` chega muitas vezes; sidebar e
   faixa só redesenham quando o modo troca.

## Consequências

- Cabeçalho novo que fique sob o menu do topo deve usar `theme.menu_band`, não
  o padding direto com `TOP_MENU_RESERVE`.
- O estado da reserva é do módulo `theme`: no `--web` com duas abas de larguras
  diferentes, a última a mudar de modo vale para as duas. Aceito porque o
  `--web` é só para conferência visual; os testes zeram o estado no `conftest`.
- Layout mobile das páginas fica como está: a 375 px o Início lê bem, mas as
  duas colunas das ferramentas não empilham e o cabeçalho de Plugins aperta o
  título contra os botões (item de backlog).

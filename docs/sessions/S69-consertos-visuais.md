# S69 — Consertos visuais

**Porte:** M

**Design:** precisa de galeria

## Objetivo

Os cinco defeitos visuais dos itens 1–5 do ciclo 0016 corrigidos, com galeria
aprovada pelo dono antes do código.

## Fora de escopo

Início (itens 6 e 7), andamento real (8), páginas de retorno (9); outros itens do
backlog.

## Tarefas

A detalhar pelo `planejador` na abertura.

1. Descrição do cabeçalho das ferramentas no Dracula: contraste 3,03:1.
2. Cartão de plugin com erro no Dracula: motivo em vermelho a 3,75:1.
3. Menu do topo sobre os cartões ao rolar Plugins a 1280×640 (a S52 deu fundo ao
   botão; conferir se ainda acontece).
4. Caixa do log não ocupa a largura do cartão de resultado a 1280×800.
5. Janela estreita no `--web`: nome de arquivo e “Limpar” quebram a 375 px em modo
   toque; topo de Plugins apertado entre 900 e 1000 px.

## Aceite

- [ ] Galeria aprovada antes do código
- [ ] Textos dos itens 1 e 2 com contraste de ao menos 4,5:1, nos dois temas
- [ ] Itens 3–5 conferidos no `--web`, nas larguras citadas
- [ ] lint, tipos, testes e docs verdes

## Orçamento de contexto (~300 linhas, ponto de partida)

`docs/rules/` de design, `docs/guide/armadilhas.md` (por área, com `grep`),
`ui/theme`, `ui/responsive.py` e a tela de cada item.

## Arquivos prováveis

`src/xl_utils/ui/{theme,responsive}*`, `ui/components/{top_menu,result,layout}*`,
`ui/pages/plugins.py`.

## Riscos

Os itens 3 e 4 foram vistos há várias sessões: reproduzir antes de desenhar. Se
os cinco não couberem, o `planejador` propõe dividir (S69a, S69b).

## Próximo depois desta

Itens 6 e 7: Início (conferir `docs/roadmap/main.md`).

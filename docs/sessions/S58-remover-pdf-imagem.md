# S58 — Remover arquivo em ferramenta de PDF/imagem

**Porte:** P

**Design:** aplica o aprovado

## Objetivo

Depois de remover o arquivo, a ferramenta que lê PDF/imagem volta ao estado
vazio: a área de escolha não fala em “planilhas” e o seletor “Abas” não sobra
com a pseudo-aba (item 9 do ciclo 0014).

## Fora de escopo

Os outros itens do ciclo e redesenho da entrada ou do seletor.

## Tarefas

1. Reproduzir: anexar um PDF ou imagem, remover e olhar a entrada e o seletor.
2. Corrigir o texto e o estado do seletor, com teste.

## Aceite

- [ ] Sem arquivo, o texto da entrada vale para PDF/imagem
- [ ] Sem arquivo, o seletor “Abas” fica como na abertura da página
- [ ] lint, tipos, testes e docs verdes

## Orçamento de contexto (~200 linhas, ponto de partida)

`ui/components/file_input.py`, `ui/components/sheet_selector.py`,
`ui/components/tool_inputs.py` (`_inputs_changed`, `_start_sheet_load`).

## Arquivos prováveis

`src/xl_utils/ui/components/`, `tests/`.

## Riscos

Se o certo for esconder o seletor ou mudar o que a tela mostra além do estado
inicial, é mudança visual: galeria antes do código.

## Próximo depois desta

S59 — item 10 do ciclo (conferir `docs/roadmap/main.md`).

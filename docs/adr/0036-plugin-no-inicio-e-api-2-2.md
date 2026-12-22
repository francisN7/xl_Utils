# ADR 0036 — Plugin como cartão no Início, página própria e API 2.2 (`icon`)

- **Status:** aceita
- **Data:** 2026-12-07
- **Sessão:** S29

## Contexto

Até a S28a o plugin instalado só aparecia dentro da área Plugins, que também
hospedava a ferramenta aberta (lista ↔ ferramenta na mesma página). O Início
montava os cartões uma vez, a partir do `TOOLS` fixo. O dono quis cada plugin
válido como cartão no Início, igual aos das nativas, com ícone escolhido pelo
plugin. A S28 também mostrou que, com um plugin aberto, clicar em **Plugins**
na sidebar não voltava para a lista (item do backlog).

## Decisão

1. **Cartão no Início.** Cada plugin **válido** vira um cartão depois das
   nativas, em ordem de nome, com nome e descrição do manifesto. Plugin
   inválido não ganha cartão: o aviso continua só na área Plugins. Instalar,
   reinstalar e remover refazem os cartões na hora. O cartão não importa
   código (ADR 0024).
2. **Página própria.** A página de cada plugin vive no app (`plugin:<id>` no
   cache de páginas), uma só, aberta tanto pelo cartão quanto pelo **Abrir** da
   área Plugins; o estado é o mesmo pelos dois caminhos. A sidebar não marca
   item nessa página. O botão do topo é **← Voltar** e volta para a origem
   (Início ou Plugins). A área Plugins vira só a lista, então clicar em
   **Plugins** na sidebar sempre mostra a lista (fecha o item do backlog).
   Remover ou reinstalar descarta a página em cache; se ela estava à vista, o
   app vai para a lista.
3. **API 2.2: `[ui] icon`.** Texto opcional com o nome de um ícone Material em
   minúsculas (`table_chart`). O core valida só a forma (`^[a-z][a-z0-9_]*$`,
   até 40 caracteres) porque não importa Flet; a UI resolve o nome em
   `ui/icons.py` e cai em `extension` se faltar ou não existir. O `check` da
   CLI avisa nome desconhecido sem recusar. Seguindo a ADR 0035, o campo sobe a
   minor (`API_MINOR = 2`) e num manifesto 2.0 ou 2.1 é `manifest_invalid` com
   a dica `"2.2"`.

## Consequências

- Manifestos `2` e `"2.1"` seguem válidos e ganham cartão com `extension`.
- `PluginsPage` deixa de ter a vista da ferramenta (`back`, `opened_id`); avisa
  o app por callbacks ao abrir e quando a lista muda.
- O `xl_U-Plugins` adota `"2.2"` e `icon` quando quiser.
- Complementa a [0024](0024-carregamento-sob-demanda.md) e a
  [0035](0035-api-2-1-e-primeira-aba.md).

## Adendo (S45b)

A sidebar passou a listar os plugins e a destacar o que está aberto
([0043](0043-telas-hibridas-de-plugin.md), adendo).

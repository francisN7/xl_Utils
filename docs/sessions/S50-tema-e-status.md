# S50 — Tema claro e ícone de status

**Porte:** M (a confirmar na abertura)

**Design:** aplica o aprovado

## Objetivo

O app abre e troca de tema sem cores misturadas, e o ícone do status do painel
de resultado muda junto com o estado.

## Fora de escopo

Os outros itens de tela e acabamento do backlog; mudança de paleta ou de layout;
release.

## Tarefas

1. Reproduzir o app aberto com o tema claro salvo (`--web`, spike S28) e achar a
   causa: `theme.apply` na abertura × `restyle` só na troca (`app.py`).
2. Corrigir a abertura e conferir se a página Plugins mantém cores antigas após
   a troca (título, nomes e botões), com teste.
3. Ícone do status: `StatusHeader.show` grava em `Icon.name`, mas o campo é
   `icon` (`ui/components/result_status.py`); teste que veja o ícone trocar.
4. `CHANGELOG.md`, em “Não lançado”.

## Aceite

- [ ] tema claro salvo abre legível em Início, ferramentas e Plugins
- [ ] troca de tema repinta a página Plugins
- [ ] ícone do status muda entre os estados, com teste
- [ ] lint, tipos, testes e docs verdes

## Orçamento de contexto (~500 linhas, ponto de partida)

`app.py`, o módulo de tema em `ui/`, `ui/pages/plugins.py` e
`ui/components/result_status.py`; armadilha do tema nos testes no `CURRENT.md`.

## Arquivos prováveis

`src/xl_utils/app.py`, `src/xl_utils/ui/pages/plugins.py`,
`src/xl_utils/ui/components/result_status.py`, `tests/`.

## Riscos

O Flet ignora trocar um controle por outro “igual”; o teste de tema precisa ver
a cor mudar, não só a chamada.

## Próximo depois desta

A escolher no backlog do ciclo 0014 (`docs/roadmap/main.md`).

# S48 — Página Plugins

**Porte:** M (a confirmar na abertura)

**Design:** precisa de galeria (versão da API e link são mudança visual)

## Objetivo

A página Plugins mostra a versão atual da API de plugins e um link para a
orientação de criar plugins, e instalar plugin repetido não mostra código cru.

## Fora de escopo

Release (S49); mudança no contrato de plugins; os erros de tela do ciclo 0014.

## Tarefas

Detalhadas pelo `planejador` na abertura.

1. Galeria: onde ficam a versão da API e o link; aprovação do dono.
2. Página Plugins com os dois, pela versão que o código já declara.
3. Plugin repetido com o instalado ilegível: mensagem em português, sem
   `plugin_duplicate` cru (`_install_async`/`_fail`).

## Aceite

- [ ] a versão exibida vem de `API_VERSION`/`API_MINOR`, com teste
- [ ] teste da mensagem do plugin repetido
- [ ] tela aprovada na galeria e conferida no `--web`

## Orçamento de contexto (~800 linhas, ponto de partida)

`ui/pages/plugins.py`, `ui/components/plugin_cards.py`, regras de design em
`docs/rules/`, `docs/plugins/README.md`.

## Arquivos prováveis

`ui/pages/plugins.py`, `core/plugins/api_version.py`, `tests/test_plugins_ui.py`.

## Riscos

A página já quebra a 600×700 (backlog 0014): a galeria não deve piorar isso.

## Próximo depois desta

S49 — lançamento de nova versão.

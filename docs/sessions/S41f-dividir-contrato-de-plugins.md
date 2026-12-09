# S41f — Dividir `manifest.py`, `package.py` e `pages/plugins.py`

> **Ciclo 0012:** item 10 de **Do ciclo, em ordem** (`docs/roadmap/main.md`),
> sétima das sessões de correção da S41 (custo M: um commit por lote).

## Objetivo

Os itens **B25**, **B26** e **E1-div** de `docs/reference/code-review-s41.md`
(tabela de divisões): os três maiores arquivos do contrato de plugins viram
módulos menores, sem mudar o contrato (`api_version`, manifesto, pacote
`.tar.xz`, sidecar) nem o comportamento visível.

## Fora de escopo

- Mudança no contrato de plugins ou na `api_version` (ADR 0035).
- E2-8 e B22 (S41g); o ícone do status do painel (backlog, visto na S41h).
- Baixos, exceto um no mesmo trecho que saia de graça (ex.: E1-6 abrir pasta
  duplicando `shared/system.open_folder`, se a divisão da página o tocar).

## Tarefas

1. **B25 `core/plugins/manifest.py` (825):** modelo e limites; versão da API
   (`API_*`, `parse_semver`); helpers de campo; validação, com `_options`
   partido por tipo. `manifest.py` mantém os nomes que os outros importam.
2. **B26 `core/plugins/package.py` (724):** `sidecar.py`, regras de entrada,
   `build.py` e leitura/extração; `core/plugins/__init__.py` mantém a
   superfície (CLI `xl-utils-plugin`, `shared/plugins/install.py`, testes).
3. **E1-div `ui/pages/plugins.py` (590):** cartões e diálogos para
   `ui/components/plugin_cards.py`; a página só monta e chama o controller.
4. Marcar “S41f feito” nas linhas B25, B26 e E1-div do relatório.

## Aceite

- [ ] Testes existentes verdes sem mudar asserções (imports e privados podem
      mudar de lugar); `xl-utils-plugin check` no exemplo `_molde` igual.
- [ ] Nenhum módulo novo com mais de ~400 linhas; `architecture.md` e o code
      tour citam cada um (o `check_docs` exige).
- [ ] `verificador-visual` no `--web` (spike S28, `s28-plugins`): página
      Plugins com cartões, instalar `vinculos.tar.xz` pela fila, abrir e
      remover, dois temas.
- [ ] `ruff`/`pytest`/`check_docs` verdes.

## Orçamento de contexto (~350 linhas, ponto de partida)

- Linhas B25, B26 e E1-div do relatório e as Armadilhas de plugins no
  `CURRENT.md` (`check` com `.tar.xz`, sidecar SHA-256, sem `extractall`).
- Cada arquivo por blocos (`grep -n "^def \|^class "` e `offset`/`limit`); um
  `Explore` para mapear quem importa o quê de `manifest`/`package`
  (`grep -rn "from xl_utils.core.plugins"`), inclusive testes e
  `scripts/`. Na S41h a leitura inteira do arquivo dividido foi necessária:
  leia inteiro só o bloco que muda em cada lote.
- Testes: `test_plugin_manifest.py`, `test_plugin_package.py`,
  `test_plugin_cli.py`, `test_plugin_install.py`, `test_plugins_ui.py`,
  `test_plugins_busy.py`.

## Arquivos prováveis

`core/plugins/{__init__,manifest,package}.py`, novos em `core/plugins/`,
`ui/pages/plugins.py`, `ui/components/plugin_cards.py`, `plugin_cli.py`,
`shared/plugins/install.py`, `docs/reference/{architecture,ui}.md`,
`docs/guide/code-tour.md`, guia de autoria de plugins se citar módulos.

## Riscos

- Import circular entre as partes do manifesto: a versão da API e os limites
  não importam a validação.
- `pages/plugins.py`: `set_plugins` refaz a página e mexer na grade fora da
  tela dessincroniza o Flet (Armadilhas do `CURRENT.md`); os cartões novos não
  podem chamar `update()` por conta própria.
- `test_plugins_ui.py`/`test_plugins_busy.py` usam privados da página:
  ajustar só o acesso.
- Três divisões em uma sessão: se o contexto apertar, feche após o lote do
  `package` e deixe a página para um fragmento com letra.

## Próximo depois desta

S41g — Tipos e camadas no CI (custo G: dividir em fragmentos antes de
começar; conferir `docs/roadmap/main.md`).

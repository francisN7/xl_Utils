# S28a — Chips de abas nos plugins e flag de primeira aba (API 2.x)

> **Ciclo 0011:** sessão extra entre a S28 e a S29, decidida pelo dono em
> 2026-12-04 a partir do que a S28 achou (item 1a do backlog do ciclo).

## Objetivo

A página de plugin mostra os chips de abas como as ferramentas nativas, também
com entradas nomeadas. Um plugin que lê sempre só a primeira aba declara isso
numa flag do `[ui]`: o host entrega só essa aba e esconde os chips.

## Contexto (o que a S28 viu)

- Com `[[ui.inputs]]`, o `ToolLayout` não põe o `sheet_selector` na entrada
  (`ui/components/tool_layout.py`, ramo `if self._input_labels`), mas
  `_start_sheet_load` roda e `default_selection` (`core/tools/sheets.py`) marca
  um arquivo → todas as abas e dois ou mais → a primeira de cada, sem o usuário
  ver nem mudar.
- Esse "todas com um arquivo" nasceu para o Mesclar sem chips (dono) e não
  deveria valer para plugin.
- O doc `docs/plugins/ui-e-opcoes.md` fala em "abas escolhidas para cada slot",
  sem tela para escolher.

## Decisões do dono

- Chips em todo plugin, iguais aos das nativas.
- Flag no `[ui]`, valendo para o plugin inteiro, explícita para quem lê o código.
  Com ela: só a primeira aba de cada arquivo, sem chips.
- Versão da API **2.x** (não 3): mudança pequena.

## A decidir na sessão (questionário, não texto solto)

- Nome da flag e a relação com `default_all_sheets` (sugestão: o `check` recusa
  as duas ligadas).
- Formato da 2.x: hoje `api_version` é inteiro (`manifest.py`: `API_VERSION`,
  `SUPPORTED_API_VERSIONS`) e `versionamento.md` exige versão nova para campo
  opcional novo. Ex.: `api_version = "2.1"` ou um campo de minor; um manifesto
  `2` continua valendo. Registrar em ADR novo.
- Seleção inicial dos chips no plugin: a mesma das nativas ou todas marcadas.
- Com a flag, `reader.read(path, all_sheets=True)` devolve só a primeira ou o
  livro inteiro.

## Fora de escopo

- Editar o `xl_U-Plugins` (o Vínculo adota a flag depois, pelo dono).
- Mudar o Alinhamento de colunas do Mesclar (só conferir que segue igual).
- Itens de navegação e textos do painel (backlog **Sem ordem definida**).

## Tarefas

1. Questionário com os pontos acima; ADR.
2. `core/plugins/manifest.py`: chave nova em `_UI_KEYS`, validação e versão 2.x.
3. `ui/components/tool_layout.py` + `ui/pages/plugin_tool.py`: `SheetSelector`
   com entradas nomeadas; flag → seleção só da primeira aba e chips ocultos.
4. Testes em `tests/test_plugin_manifest.py`, `test_plugin_page.py`,
   `test_plugins_ui.py`; `check` mostra a flag se fizer sentido.
5. Docs: `docs/plugins/{manifesto,ui-e-opcoes,api,versionamento}.md`,
   `reference/ui.md` → **Plugins**, `docs/ajuda.html#plugins` se o usuário vir
   diferença; `CHANGELOG.md` (chips visíveis).
6. Conferir no `--web` com `artifacts/spike_s28/web.py` (perfil isolado,
   seletores por `picks.txt`): plugin com e sem a flag (montar um teste a partir
   do `_molde`) e o Mesclar com Alinhamento de colunas.

## Aceite

- [ ] Plugin com entradas nomeadas mostra chips; a seleção chega em `request.sheets`.
- [ ] Plugin com a flag recebe só a primeira aba e não mostra chips.
- [ ] Manifesto `api_version = 2` antigo continua instalando.
- [ ] Mesclar e Alinhamento de colunas sem mudança.
- [ ] ADR, docs e `ruff`/`pytest`/`check_docs` verdes.

## Orçamento de contexto (~150 linhas, ponto de partida)

`docs/plugins/versionamento.md` (24–58), `ui-e-opcoes.md` (20–62),
`manifest.py` por `grep` (`_UI_KEYS`, `api_version`, `default_all_sheets`),
`tool_layout.py` (100–135, 215–250, 330–455) e `sheet_selector.py` (100–160).

## Riscos

- Mexer no `ToolLayout` afeta as quatro nativas: rodar a suíte inteira e olhar
  o Mesclar no `--web`.
- A 2.x pode quebrar o `xl_U-Plugins` se o tipo do campo mudar: o manifesto
  inteiro `2` tem de seguir válido.

## Próximo depois desta

S29 — plugin instalado como cartão no Início (`docs/roadmap/main.md`).

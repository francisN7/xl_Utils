# S47 — Contrato de plugins alinhado com o xl_U-Plugins

**Porte:** M

**Design:** sem interface (dono, S47: os chips ficam como estão; só documentar)

## Objetivo

Cada afirmação do contrato em `docs/plugins/` bate com o código, já com a API
2.3, e o xl_U-Plugins não contradiz essa fonte.

## Fora de escopo

Página Plugins (S48); release (S49); tela ou recurso novo de plugin; mudar a
regra de marcação das abas ou qualquer outro código em `src/`.

## Tarefas

**Lote 1: tarefas 1–5** (este repo; 1, 2 e 3 são independentes)

1. [ ] Testar a marcação nas duas ordens de anexar, sem marcar à mão — `tests/test_layout_inputs.py:115` (junto de `test_choosing_b_...`, com `_book`) · parametrizar AGENDA→PROCESSOS e o inverso: o 1º fica com todas, o 2º só com a 1ª; e remover um de dois: o que fica mantém só a marcada · verificar: teste · direto
2. [ ] Documentar a regra real — `docs/plugins/ui-e-opcoes.md:66-67` · lidos juntos: um arquivo marca todas, 2+ a 1ª de cada; arquivo que continua na lista mantém as marcas; logo, depende da ordem de anexar (`ToolState.select_files`/`set_sheet_names`). Dizer que `default_all_sheets` evita isso. Vale também no seletor genérico (`:31-35`) · direto
3. [ ] Corrigir o que já diverge · direto
   - `manifesto.md:165`: “minor acima de 1” → acima de 3.
   - `api.md:77`: `save_items` é `tuple[SaveItem, ...]`; `api.md:9`: Flet só na área livre.
   - `api.md:129-131`: tirar o `min_app_version` das telas prontas; `"2.3"` já barra o app 0.5.0 (minor 2) com `unsupported_api`, e o app de hoje ainda se diz 0.5.0. Em `:145` (área livre) fica, com o número da versão que sair na S49.
   - `pacote.md:141`: quem não compara versões é o `install_package`; a tela compara (`:130`).
   - `empacotar-testar.md:80`: `plugin_duplicate` vale no CLI (`plugin_cli.py:144`, sem `replace`); no app, abre a atualização.
4. [ ] Explicar chips × `all_sheets` numa subseção nova de `ui-e-opcoes.md`, após “Só a primeira aba” (`:83`), com link em `api.md:52-57` · direto
   - Comportamento: os chips aparecem sempre, menos com `first_sheet_only`; definem `request.sheets` e `read(path)`; `all_sheets=True` os ignora.
   - Uso: buscar com `read(path)` e gravar com `all_sheets=True`, avisando no `note` (caso do Vínculo). “Tudo marcado, mas o usuário pode tirar” é `default_all_sheets` + `read(path)`. `first_sheet_only` tira as outras abas também da saída.
   - Quando mudar no futuro (opção que esconde os chips; API nova e galeria): vale se surgir plugin que só lê com `all_sheets=True` e nunca usa a seleção, pois o chip não faz nada e engana. Não vale se a seleção muda algo (Vínculo) ou se um campo atual já resolve.
5. [ ] Adendo S47 no fim do ADR 0035, sem tocar no Contexto nem na Decisão: o Vínculo sempre leu todas as abas e achava a alvo pelo cabeçalho (`4be82ef`); a flag segue válida para outros plugins; a marcação guarda as abas (S41c); chips: o dono decidiu só documentar, com o gatilho da tarefa 4 para rever · direto

**Lote 2: tarefas 6–8** (este repo, depois do lote 1)

6. [ ] Auditar o resto de `api.md`, `manifesto.md`, `ui-e-opcoes.md` e `versionamento.md` contra `core/plugins/`, `shared/plugins/` e `controllers/plugins.py`: limites, padrões, códigos de erro, telas · pedir tabela afirmação → teste ou `arquivo:linha`, e as divergências · Explore
7. [ ] Corrigir na doc o que a 6 achar (se o errado for o código: backlog, não mexer) e pôr em `docs/plugins/README.md`, após “Mapa do contrato”, “Onde o código garante”: uma linha por tema (`api_version`, `min_app_version`, `reader`, `sheets`, marcação, `first_sheet_only`, `ui`) com símbolo e teste, sem número de linha · direto
8. [ ] Teste que falha se a doc ficar para trás — `tests/test_plugin_docs.py` (novo) · `api_label(API_VERSION, API_MINOR)` aparece em `api.md`, `manifesto.md` e `versionamento.md`, e “minor acima de N” usa `API_MINOR` · direto

**Lote 3: tarefas 9–12** (`../xl_U-Plugins`, liberado pelo dono) · **editar e não commitar nada lá**: entra no commit do dono quando ele voltar

9. [ ] `docs/guide/criar-plugin.md` · direto
   - `:38-39`: Flet só na área livre de `request.ui` (2.3).
   - `:100-103`: `api_version` é a menor que o plugin usa, até a do app; incluir `"2.3"`, que não é campo de `[ui]`; app 0.5.0 vai até `"2.2"`.
   - `:106-108` e `:122`: depois da 0.5.0, instalar pelo app atualiza e mantém `data/`; no CLI e no 0.5.0 ainda dá `plugin_duplicate`.
10. [ ] `docs/plugins/vinculos.md:161-174` · trocar as linhas de código citadas por link para `ui-e-opcoes.md`; citar as duas ordens; o ADR 0035 agora tem adendo; a flag que esconde os chips continua recusada, com link para o gatilho. Manter a decisão da S06 · direto
11. [ ] Registrar lá, só acrescentando (os dois arquivos têm mudanças do dono; não reescrever nem apagar linha) · direto
   - `docs/state/CURRENT.md`, fim de “Próximo passo” (`:25`): no máximo 2 linhas (tem 58 de 60). A S47 do xl_Utils editou o guia e `vinculos.md`, sem commit; detalhe no roadmap.
   - `docs/roadmap/main.md`, parágrafo após a tabela “Do ciclo, em ordem”: item 1 feito na S47 do xl_Utils; os dois arquivos e o que mudou; falta commitar; a armadilha do `CURRENT.md:45-46` (ordem inversa sem teste, doc divergente) está resolvida e pode sair.
12. [ ] Conferir lá · antes da 9, guardar `git diff` no scratchpad; no fim, as linhas do dono seguem iguais, `git status` mostra 5 arquivos modificados e nada no stage · verificar: `uv run python scripts/check_docs.py` (lá) · direto

**Encerramento:** protocolo do `AGENTS.md`. No `CURRENT.md`, tirar o pedido velho “Vínculo e `_molde` com `"2.2"` + `first_sheet_only`” (o Vínculo já é 2.2 e recusou a flag). Backlog: trocar arquivo antes de acabar a leitura das abas perde as marcas (visto só lendo `select_files`; reproduzir antes).

## Aceite

- [ ] cada afirmação do contrato com um teste ou uma linha de código citada
      (tabela da tarefa 6; resumo por tema no README)
- [ ] marcação testada nas duas ordens de anexar
- [ ] `xl_U-Plugins` (guia e `vinculos.md`) sem contradição com `docs/plugins/`,
      sem commit lá e com o registro no `CURRENT.md` e no roadmap de lá

## Orçamento de contexto (~1000 linhas, ponto de partida)

`docs/plugins/{api,manifesto,ui-e-opcoes,versionamento}.md`, ADR 0035.

## Arquivos prováveis

`docs/plugins/*.md`, ADR 0035, `tests/test_{layout_inputs,plugin_docs}.py`; lá, os quatro do lote 3. Só leitura: `ui/state.py`, `core/tools/sheets.py`, `shared/plugins/{api,reader}.py`.

## Riscos

- O lote 3 fica sem commit em `../xl_U-Plugins`: dizer isso na entrega e no `CURRENT.md` daqui.
- As docs daqui valem para o app em desenvolvimento; o publicado (0.5.0) vai até a 2.2.

## Próximo depois desta

S48 — página Plugins.

# S49a — API 3: spike, galeria e saída das telas prontas

**Design:** precisa de galeria (a página desenhada pelo plugin; o código dela é a S49b)

## Objetivo

O app aceita manifestos API 2 e 3, não tem mais as três telas prontas e diz com clareza quando um plugin depende delas. A página do plugin sai daqui testada em spike e aprovada em galeria.

## Fora de escopo

`[ui] page` no código, exemplo novo e versão 0.6.1 (S49b); repo `../xl_U-Plugins`; tag e release. S50 não muda.

## Decidido pelo dono (não reabrir)

- `FormScreen`, `ReviewScreen` e `GroupsScreen` saem já na 0.6.1. O Deduplicar 1.1.0 instalado para até ser refeito: exceção à transição de `versionamento.md`, no ADR.
- Do app: título, Voltar, Executar/Cancelar, resultado, salvar/Drive, log, anexos/abas. O plugin desenha o corpo e posiciona anexos e resultado; o modelo dividido é opcional.

## Tarefas

**Lote 1: tarefas 1–3** (commit: roadmap e ADR; spike e galeria ficam em `artifacts/`)

1. [ ] Incluir S49a e S49b antes da S50 — `docs/roadmap/main.md:15`; `CURRENT.md` (Próxima) · verificar: check de docs · direto
2. [ ] Spike sem tocar em `src/`: `artifacts/spike_s49a/`, script próprio que troca `build_plugin_page` (`ui/pages/plugins.py:199`) por um corpo com os controles do `ToolLayout` (`file_input`, `sheet_selector`, `result.control`) dentro de um layout alheio · direto. Anotar:
   - anexar, marcar aba, executar, ver progresso, prévia em tela cheia e salvar;
   - navegar por `visible` e por troca de `content`, tirando e devolvendo anexos e resultado (mudar controle de pai já dessincronizou o Flet: `app.py`, `place_menu`);
   - corpo montado **depois** de a página estar à vista; controle inválido no `update()` trocado por aviso, com o app de pé;
   - trocar o tema com o corpo montado;
   - tempo de importar `lib/` do Vínculo e do Deduplicar na 1ª abertura.
   Falhou posicionar os controles, ou importar passou de 300 ms: ⚠ conselheiro antes da galeria.
3. [ ] ⚠ dono Galeria `artifacts/galeria_s49a/` (molde: `artifacts/galeria_s45/gerar.py`), dados fictícios, tema escuro e claro, área larga (1280), normal e estreita (980, o mínimo da janela) · verificador-visual antes de mostrar. Perguntas:
   - página com o modelo dividido (Vínculo em abas com contador e opção apagada, textos de `../xl_U-Plugins/docs/plugins/vinculos.md`, “Tela”);
   - página sem o modelo, com navegação: o corpo leva alguma marca “Tela do plugin X”, como a área livre, ou nenhuma?
   - página com erro: posição e texto do aviso;
   - texto para plugin que usa tela removida. Proposta: “Este plugin precisa ser atualizado” / “Ele usa telas que saíram do xl_Utils 0.6.1. Instale uma versão nova do plugin.”;
   - nome, ícone e textos do plugin de exemplo da S49b.
   Aprovada: `docs/adr/0044-pagina-desenhada-pelo-plugin.md` com o contrato da S49b, a exceção à transição, medidas do spike, design e recusadas; revê 0024, 0042 e 0043 (uma linha de aviso em cada) e entra em `docs/adr/README.md`.

**Lote 2: tarefas 4–5** (independe da galeria)

4. [ ] API 2 e 3 lado a lado — `core/plugins/api_version.py:13-16`: `API_VERSION = 3`, `API_MINOR = 0`, `SUPPORTED_API_VERSIONS = {2, 3}` e a minor máxima por major (2→3, 3→0). Comparar `(major, minor)` em `manifest.py:212` (minor acima do teto), `:315` (`first_sheet_only` ≥ 2.1), `:375` (`icon` ≥ 2.2; `_ui`/`_icon` recebem também a major) e `controllers/plugins.py:134` (`request.ui` ≥ 2.3). Ajustar as mensagens de `read_api_version` · verificar: API 3 com `first_sheet_only`, `icon` e `ask`; `"2.4"`, `"3.1"` e 4 recusados; manifesto igual ao do Vínculo 1.2.0 (`"2.2"`, 4 entradas, 4 `[[options]]`) lê e executa · direto
5. [ ] Docs da versão — `versionamento.md`, `manifesto.md`, `api.md`; `tests/test_plugin_docs.py` cobra a API 3 (`api_label(3, 0)` é `3`, sem aspas) e a minor máxima de cada major; `tests/test_plugins_ui.py:849` · direto

**Lote 3: tarefas 6–9** (em ordem)

6. [ ] Apagar `core/plugins/{review,groups,screens}.py`, `ui/components/plugin_{form,review,groups,cells}.py`, `docs/plugins/exemplos/tres-telas/` e `tests/test_plugin_{review,review_page,groups,groups_page,screens}.py`. `check_answer` passa para `custom_screen.py`; `Screen`/`Answer` viram `CustomScreen`/`CustomAnswer` em `ui_bridge.py`. `api.py` perde os nomes e exporta `SaveItem` e `RunLog` · direto
7. [ ] Enxugar o que ficou sem uso — `plugin_questions.py` (`form`, `review`, `groups`, `resize`, `_scroll_top`, `_step_options`, `_confirm_pending`), a chamada `questions.resize` em `app.py:235`, e em `plugin_step.py` `band`, `pager`, `context_control`, `wrap_footer`, `set_missing`, `set_continue_label`. Cancelar a área livre continua confirmando sempre · direto
8. [ ] `CustomScreen(..., wide=False)` — `custom_screen.py:47`; `True` = passo de 1200 px e miolo sem a rolagem de `PluginStep.scroller` (caixa da `FreeArea` com `expand`); `ScreenContext.width` segue o limite usado · verificar: teste das duas larguras · direto
9. [ ] Erro claro para tela removida — `loader.py:153`: `ImportError` com `name == "xl_utils.shared.plugins.api"` e `name_from` numa lista fechada dos nomes removidos vira `PluginLoadError("api_removed", …)`; `plugin_tool._run` o converte em `RunFailure` com o texto aprovado. Sem `__getattr__` em `api.py` · verificar: plugin de teste que importa `ReviewScreen` · direto

**Lote 4: tarefa 10**

10. [ ] Testes e docs restantes: `plugin_helpers.py` (`ASKING_MAIN` com `CustomScreen`), `test_plugin_{questions,ui_bridge,controller,examples}.py`; `docs/plugins/{README,api,primeiro-plugin,ui-e-opcoes}.md`, `architecture.md` (linhas 89–91 e 161–165), `ui.md:123`, `CHANGELOG.md` em “Não lançado” (remoção e plugins afetados) · verificar: `git grep -nE "FormScreen|ReviewScreen|GroupsScreen|tres-telas"` só em ADR, roadmap, CHANGELOG, na lista do loader e no teste dela · direto; validação do `verificador` no commit de cada lote

## Aceite

- [ ] spike respondeu aos cinco pontos e o resultado está no ADR 0044
- [ ] galeria aprovada pelo dono, com o conjunto registrado no ADR
- [ ] Vínculo 1.2.0 instalado executa; Deduplicar 1.1.0 mostra o texto aprovado, sem traceback na tela
- [ ] `CustomScreen` funciona em API 2.3 e 3, estreita e larga
- [ ] lint, tipos, testes e docs verdes

## Orçamento de contexto (~900 linhas, ponto de partida)

`plugin_questions.py`, `plugin_step.py`, `api_version.py`, `manifest.py:180-390`, `loader.py:110-165`, ADR 0043 (Decisão e Design), regras de design (Galeria).

## Arquivos prováveis

`src/xl_utils/{core,shared}/plugins/`, `src/xl_utils/ui/components/plugin_*.py`, `controllers/plugins.py`, `docs/plugins/`, `tests/test_plugin*.py`.

## Riscos

- Comparar só a minor recusa plugin API 3 válido: os testes da tarefa 4 vêm antes da troca.
- Os testes do Deduplicar em `../xl_U-Plugins` quebram com este host até a S13 de lá: avisar o dono, não corrigir aqui.
- Conferir os plugins reais por cópia em perfil isolado (`scripts/web_isolado.py`), nunca em `~/.xl_utils`.

## Próximo depois desta

S49b — o plugin desenha a página (`docs/sessions/S49b-pagina-do-plugin.md`); depois a S50.

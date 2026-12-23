# S49b — O plugin desenha a própria página

**Design:** aplica o aprovado (galeria da S49a, no ADR 0044; sem essa aprovação, os lotes 2 e 3 não começam)

## Objetivo

Um plugin API 3 com `[ui] page = "main:page"` desenha o corpo da sua página, com o modelo dividido opcional das ferramentas nativas, e o app segue dono da moldura. Versão 0.6.1.

## Fora de escopo

Mudar Vínculo ou Deduplicar (repo de plugins); telas prontas novas; aviso de redimensionamento ao plugin; tag e release.

## Contrato (fechado; o spike da S49a pode ajustar só a regra de navegação)

- `page(ctx) -> PageView(control, read, changed=None)`, em `core/plugins/custom_page.py`, com `control: object`; `PageView` e `PageContext` saem por `shared/plugins/api.py`.
- `ctx`: `palette`, `width`, `inputs` (chave → `Path` atual), `files`, `attachments`, `result`, `card(titulo, controle)`, `split(esquerda, direita)`; cada lado aceita um controle ou uma lista. Valores lidos na hora.
- `attachments` = anexos, abas e `note`, sem cartão; `result` = painel de resultado, sem cartão. Os dois precisam ser **lidos durante `page()`**, senão é erro de página; podem ficar numa tela interna ainda oculta. O título e o número de cada cartão são do plugin.
- Navegar é trocar os próprios controles; anexos e resultado não mudam de pai (usar `visible`), salvo se o spike provou que podem.
- `page` exige API 3 e exclui `[[options]]`; `[[ui.inputs]]`, `multiple_files`, `first_sheet_only`, `note` e `icon` continuam.
- `read()` devolve `Mapping` com chaves de texto → `request.options`. `ValueError` → “Confira a seleção” com a mensagem; outra exceção ou tipo errado → só o tipo do erro.
- `changed()` roda no loop quando anexo ou aba muda. `page`, `read` e `changed`: nada pesado.
- Erro ao importar, montar ou em `changed`: aviso no lugar do corpo, Executar desativado, app de pé, Voltar funciona. Mensagem de exceção do plugin nunca aparece (pode ter célula), só o tipo.

## Tarefas

**Lote 1: tarefas 1–3** (sem tela; 1 e 3 são independentes)

1. [ ] Manifesto lê `page` — `_UI_KEYS` e `_ui` em `core/plugins/manifest.py`, `UiSpec.page` em `manifest_model.py`, formato de `_ENTRYPOINT_RE`; arquivo ausente em `lib/` recusado como o entrypoint (`package_rules.py:163`); `check` do CLI imprime “Página: …” (`plugin_cli.py:120`) · verificar: API 2 com `page`, `page` com `[[options]]` e formato ruim dão `manifest_invalid` · direto
2. [ ] `PluginLoader.page(plugin)` — `shared/plugins/loader.py`: reusa `load`, importa o módulo de `page` dentro do pacote sintético, confere chamável e um parâmetro posicional; códigos `page_missing` e `page_signature`; falha limpa os módulos parciais; `forget` segue valendo · direto
3. [ ] Extrair `card` e `split` para `ui/components/tool_cards.py` — de `tool_layout.py:203-232` e `:290`; o `ToolLayout` passa a usá-los, sem mudar nada na tela · verificar: `tests/test_layout.py` · direto

**Lote 2: tarefas 4–6** (em ordem)

4. [ ] `ToolLayout` aceita corpo de fora — parâmetros `body: ft.Control | None` e `on_inputs: Callable[[], None] | None`: com `body`, não monta as colunas, expõe `attachments` (a coluna `entrada`) e liga `on_inputs` a `_options_refresh` (já chamado por anexo e aba em `tool_inputs.py`). `layout.blocked = True` faz `InputController.ready()` dar `False` e `RunController._run` sair cedo: “Executar de novo” não passa por `ready()` · direto
5. [ ] Opções lidas no loop — `tool_run.py:71`, em `_start_run`, antes de `_begin`: gancho opcional `prepare()`. `InputError` mostra “Confira a seleção” e registra no log, como `_block_formats`; `RunFailure` usa título e texto próprios. `plugin_tool` usa o gancho nos dois casos (`_collect` e `read`) e guarda o valor em variável da página, **nunca em `state.options`**, que vai para o diagnóstico · verificar: `read` chamado na thread do loop; plugin com `[[options]]` igual a antes · direto
6. [ ] `ui/components/plugin_page.py`: `PluginPage` (contexto, montagem, `changed`, aviso de erro) — o corpo nasce vazio; `app.set_visible` (`app.py:59`) chama `show()` quando a página fica à vista, porque o Flet só valida o controle no `update()`. `show()` importa, monta uma vez e atualiza o próprio corpo dentro de `try`; `changed()` também. `build_plugin_page` escolhe entre `[[options]]` e `page` e guarda a instância em `page.data`. Largura útil: extrair a conta de `PluginQuestions._column_width`, sem o teto do passo · direto

**Lote 3: tarefas 7–8**

7. [ ] Testes `tests/test_plugin_page_host.py`: montar com e sem `split`; `inputs` e `changed` ao anexar e trocar aba; os erros do contrato (import, `page`, tipo de retorno, controle inválido, `attachments`/`result` não lidos, `changed`, `read`), sem a mensagem do plugin na tela, no log e no diagnóstico; Executar desativado; atualizar o plugin remonta; `request.ui.ask` funciona a partir da página · direto
8. [ ] Exemplo `docs/plugins/exemplos/com-pagina/` (nome, ícone e textos aprovados na S49a), API 3, com o modelo dividido, uma navegação interna e uma opção que depende do anexo; entra em `tests/test_plugin_examples.py` · verificar no app: `scripts/web_isolado.py artifacts/spike_s49b`, com o exemplo e uma página com erro, dois temas, 980 e 1280 px · verificador-visual

**Lote 4: tarefas 9–10**

9. [ ] Docs — `docs/plugins/`: `ui-e-opcoes.md` (seção da página e o fim de “O que não existe”), `api.md`, `manifesto.md`, `versionamento.md`, `README.md:9` e `permissoes-e-seguranca.md` (quem declara `page` tem `lib/` importado ao abrir a página, não no Executar); `architecture.md` (módulos novos), `code-tour.md`, `ui.md`; `docs/ajuda.html:360` só se a frase deixar de valer; nota no ADR 0044 do que mudou na prática · direto
10. [ ] Versão 0.6.1 — `pyproject.toml`, `src/xl_utils/__init__.py`, `installer/xl_utils.iss` (2 lugares, manter o BOM), `uv.lock` por `uv lock`; `CHANGELOG.md` com a seção v0.6.1 marcada “sem release” · direto; `verificador` no commit de cada lote

## Aceite

- [ ] exemplo com `page` anexa, executa, cancela, mostra prévia e salva; a navegação interna não perde anexo nem resultado
- [ ] página com erro não derruba o app nem mostra mensagem do plugin; Voltar funciona
- [ ] plugin sem `page` não tem `lib/` importado ao abrir (teste existente segue verde)
- [ ] Vínculo 1.2.0 igual a antes; ferramentas nativas sem mudança visual
- [ ] lint, tipos, testes e docs verdes; Sobre mostra 0.6.1

## Orçamento de contexto (~900 linhas, ponto de partida)

ADR 0044, `plugin_tool.py`, `tool_layout.py:78-290`, `tool_run.py:46-110`, `tool_inputs.py:95-150`, `loader.py`, `plugin_free_area.py`, `app.py:55-75` e `:130-150`.

## Riscos

- `tests/test_layers.py`: `core` e `shared` não importam Flet; `tool_cards.py` não importa `tool_layout.py`.
- `page.update()` da troca de tema também envia o corpo do plugin: conferir com a página montada.
- Página fica em cache: erro de import só some ao reinstalar o plugin ou reabrir o app. Aceito; dizer isso em `api.md`.

## Próximo depois desta

S50 — tema claro e ícone de status. No repo de plugins: S12 Vínculo (API 3, `min_app_version` 0.6.1) e S13 Deduplicar (galeria e tabelas próprias).

# S45b — Formulário e área livre no app

**Porte:** M
**Design:** precisa de galeria (só a lista de plugins na barra lateral); formulário e área livre aplicam o aprovado (ADR 0043)

## Objetivo

No app, o plugin abre o formulário e a área livre e recebe a resposta; a barra lateral lista os plugins instalados.

## Fora de escopo

- Revisão (S45c), atualizar plugin (S45d) e grupos (S46): `present` responde com `pending.fail(PluginError("ui_unavailable", …))`.
- Divisão ou título separando plugins das nativas na barra: roadmap futuro (`docs/roadmap/main.md:65`), por decisão do dono.

## Respostas do dono

- **P1:** a barra lista os plugins instalados; a marca fica ao lado do nome. **P2:** escolha única com rádio até 4 opções, lista suspensa acima. **P3:** `screen.message` abaixo do contexto, em texto suave; o rodapé diz o que falta.
- **P4:** rodapé com uma resposta faltando: “Falta responder: {rótulo}.”; com mais: “Faltam {n} respostas.”

## Decisões

- Item de plugin na barra: chave `plugin:<id>` (o formato de `current`), ícone por `plugin_icon`, só plugins válidos, como no Início.
- A tela cobre a página da ferramenta num `OverlayHost` novo do `ToolLayout`. Ao fechar, montar um `ft.Container()` vazio: solta o controle do plugin e as células.
- A tela só é montada com a página à vista; o app avisa por `set_visible`. Não usar `control.page` para isso. “Esperando” = há pergunta e a página não está à vista.
- Fechar o app cancela o `CancelToken` da execução: acorda a pergunta aberta e barra as próximas. Vale para `on_close` e `on_disconnect`.
- Texto vazio é resposta válida. Falta resposta: `int` vazio e `choice` sem marca. `bool` sem `default` começa desmarcado.
- Falha da tela: o ícone de erro do painel faz o papel do “⚠”; “Copiar diagnóstico” é o botão que já existe.

## Tarefas

**Lote 0 — galeria (em paralelo com os lotes 1–3; só o lote 4 espera)**

0. [ ] Galeria da lista na barra em `artifacts/galeria_s45b/` (fora do Git), 3 direções ou mais, sem divisão nem título, claro e escuro, larga (260 px) e trilho (72 px), com 0, 2 e 15 plugins. Decide: ordem (depois das nativas ou tudo em ordem alfabética); rolagem (a barra toda, só os plugins, ou os primeiros e um atalho para Plugins), com o rodapé sempre à vista a 640 px de altura; nome longo (até 80 caracteres; cabem uns 25); no trilho, como distinguir plugins com o mesmo ícone padrão e onde fica o ponto; destaque com o plugin aberto; para onde vai “← Voltar” ao abrir pela barra · verificar: `verificador-visual` antes de mostrar · direto · ⚠ dono

**Lote 1 — base (1–3, independentes)**

1. [ ] Extrair `_labeled_field` e `_checkbox_row` para `ui/components/option_fields.py`, recebendo rótulo e valor em vez de `OptionSpec` — `ui/pages/plugin_tool.py:143,152` · verificar: `tests/test_plugins_ui.py` · direto
2. [ ] Contar as linhas lidas: `WorkbookReader(on_rows=…)`, total das abas devolvidas de arquivos da tela, sem somar releitura; repassar em `execute_plugin` — `shared/plugins/reader.py:38`, `controllers/plugins.py:69` · verificar: `tests/test_plugin_reader.py` · direto
3. [ ] `ToolLayout`: overlay da pergunta no `Stack` (`tool_layout.py:255`). `RunController`: `abort()` só cancela o token, sem tocar na UI; `RunFailure(title, detail)` tratado em `_execute` antes do `except Exception` (`tool_run.py:183`). `ResultPanel`: “Executar de novo” em `links_row` (`result_actions.py:93`), só nessa falha, escondido em `clear()` · verificar: teste novo de `RunFailure` e do botão · direto

**Lote 2 — telas (4 → 5 e 6 → 7)**

4. [ ] Moldura `ui/components/plugin_step.py`: trilha (passo 2 em destaque), título, contexto, `message`, miolo com rolagem, aviso de erro e rodapé com o que falta; máx. 720 px; cabeçalho com `theme.menu_band` (o menu do topo flutua por cima). Vários arquivos: “N arquivos · X linhas”; nada lido: só o arquivo · direto
5. [ ] Formulário `ui/components/plugin_form.py`: campos → `FormAnswer`; escolha única em rádio até 4 opções (contadas sem repetição), lista acima; `multiple` em botões com ✓, “Marcar todas” e “Desmarcar”; expõe `edited` e `missing` (rótulos que faltam). `int` aceita negativo (o `NumbersOnlyInputFilter` da página não aceita); `choices` pode repetir nome: `dict.fromkeys` · verificar: teste por tipo, com e sem `default`, 4 e 5 opções · direto
6. [ ] Área livre `ui/components/plugin_free_area.py`: caixa do ADR; contexto com `palette` (`dataclasses.asdict(theme.palette)`) e `width` como propriedades lidas na hora, `width` já sem barra lateral, margens e borda. `control` `None` → estado vazio; valor que não é `CustomView` ou `ft.Control` → falha da tela · direto
7. [ ] Host `ui/components/plugin_questions.py`:
   - `present` roda na thread do `run`: `page.run_task(…)`; se o agendamento falhar, `pending.close()`. No loop, conferir `pending.done` antes de montar.
   - `ValueError` de `read` → aviso na tela, nunca no log. Outra exceção de `build`/`read` → `pending.fail(ScreenFailed(tipo))`, subclasse de `PluginError` com código `screen_failed`, criada sem `from` e sem a mensagem original. Cancelar: formulário sem edição fecha direto; editado ou área livre confirma. Clique duplo em “Continuar” não responde duas vezes.
   - verificar: `tests/test_plugin_questions.py` com loop real em outra thread e `join(timeout)`: responder, cancelar, falhar, abortar antes e depois de abrir; `caplog`, `RunLog` e diagnóstico sem o valor sentinela · direto

**Lote 3 — app (8 → 9)**

8. [ ] Ligar em `plugin_tool._run` (`:185`): `present` e `on_rows`; sem página (headless) `present=None`, senão `ask` trava o próprio loop. `ScreenFailed` → `RunFailure` com os textos do ADR. Guardar o host em `page.data` (`:91`) · verificar: plugin de teste pergunta e recebe em `test_plugins_ui.py` · direto
9. [ ] `app.py`: uma função `leave(depois)`, com a mesma confirmação, para `handle_select`, `open_tool` e `plugin_back` (“Voltar”); “Continuar aqui” devolve o destaque (`sidebar.select(current)`; sem item com esse id, nada fica marcado), porque `Sidebar._click` já o trocou (`sidebar.py:191`). `set_visible` em `show`/`open_plugin`; `page.on_close` e `page.on_disconnect` abortam todas as páginas de plugin. `PluginsPage._after_change` (`plugins.py:132`) aborta a execução antes de descartar a página · verificar: testes com `app.main` e `_FakePage` (`tests/test_theme.py`) · direto

**Lote 4 — barra lateral (10 → 11; só com a galeria aprovada)**

10. [ ] `Sidebar.set_plugins(plugins)`: refaz só os itens de plugin, tira de `_items` os removidos e reaplica trilho, seleção e marcas — `sidebar.py:73,130,164`. `app.py`: chamar na abertura (`:135`) e em `plugins_changed` (`:85`); `handle_select` manda `plugin:<id>` para `open_plugin`, e clicar no plugin já aberto não confirma nem recarrega; destaque e “Voltar” conforme a galeria (`:78,82`) · verificar: `test_sidebar_navigation.py` (instalar, remover, trilho, muitos) e troca de tema · direto · ⚠ dono (galeria)
11. [ ] Marca “Pergunta esperando”: ponto de 10 px `YELLOW` no item do plugin, dica e rótulo de leitor de tela, visível no trilho; some ao abrir, cancelar ou terminar · verificar: `test_sidebar_navigation.py`, larga e trilho · direto · ⚠ dono (galeria)

**Lote 5 — conferência e fecho**

12. [ ] Plugin de teste em `artifacts/spike_s45b/` (fora do Git, `LOCALAPPDATA` isolado como em `spike_s28/web.py`): formulário, área livre, `read` recusado, `build` com erro, espera antes de perguntar. Conferir temas claro e escuro, 1200, 800 e 500 px, título longo, 60 colunas, 15 plugins na barra e troca de tema com a tela aberta · verificador-visual
13. [ ] Fechar a janela e a aba com a pergunta aberta: o processo termina e a thread some · direto
14. [ ] `bash scripts/build_linux.sh --skip-appimage` e abrir no executável a área livre com `ft.Slider` (o app não usa) · direto, em segundo plano
15. [ ] Docs: `plugins/api.md:126` (telas prontas, `min_app_version`, texto vazio), `plugins/README.md:25`, mensagem de `controllers/plugins.py:_ui_for`, `architecture.md` (módulos novos), `reference/ui.md:21,97,113` (barra), adendos no ADR 0043 (P1–P4 e galeria) e no 0036 (a barra lista e marca o plugin), `CHANGELOG.md`; depois o protocolo de fim de sessão · direto

Validação (ruff, format, pyright, pytest, docs) pelo `verificador`, uma vez por lote, antes do commit.

## Aceite

- [ ] um plugin de teste pergunta e recebe no app
- [ ] cancelar, fechar a tela e fechar o app não deixam thread presa
- [ ] nenhum valor de célula vai para o log nem para o diagnóstico
- [ ] sair e voltar com a pergunta esperando funciona, com a marca na barra, que lista os plugins e atualiza ao instalar e remover

## Orçamento de contexto (~1200 linhas, ponto de partida)

ADR 0043, `core/plugins/{custom_screen,screens}.py`, `shared/plugins/ui_bridge.py`, `ui/pages/plugin_tool.py`, `ui/components/{tool_run,overlay_host,sidebar}.py`, `app.py`; na galeria, `docs/rules/regras-de-design.md`.

## Riscos

- Galeria sem aprovação a tempo: fechar os lotes 1–3 e perguntar ao dono se o lote 4 vira sessão própria (sem ele não há marca).
- Queda de rede no `--web` dispara `on_disconnect` e cancela a execução: aceito.
- `tests/test_layers.py` recusa ciclo novo: os componentes `plugin_*` não importam `ToolLayout` nem páginas.

## Próximo depois desta

S45c — revisão em tabela.

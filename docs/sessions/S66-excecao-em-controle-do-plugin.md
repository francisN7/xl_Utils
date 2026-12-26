# S66 — Exceção em controle do plugin

**Porte:** M

**Design:** precisa de galeria (só a página do plugin; a área livre aplica o
estado “Tela falhou” do ADR 0043)

## Objetivo

Exceção em `on_click`/`on_change` de controle do plugin não mostra a mensagem
(pode ter conteúdo de célula) nem encerra a sessão (item 20 do ciclo 0014).

## Fora de escopo
Sandbox; publicar a 0.7.0 (item 21); erro em tarefa que o plugin dispara
(`run_task`, `create_task`): não derruba a tela, só sai no stderr; documentar.

## Spike (Flet 1.1.4, `Session` real com conexão falsa, e `--web`)

- Hoje: `Session.dispatch_event` pega a exceção, grava o traceback no logger
  `flet` (stderr) e manda `SESSION_CRASHED`. O cliente troca o app inteiro por
  “Error running app … {mensagem}” e não volta; o Python segue vivo.
- Ponto único: `BaseControl._trigger_event` (`flet/controls/base_control.py:468`),
  embrulhado na classe. Pegou síncrono, `async`, gerador, `on_change`, item de
  menu, controle criado depois e valor inválido recusado no auto-update, sem
  mensagem na tela nem no log; o app seguiu atendendo cliques.
- O dono do controle sai subindo por `.parent` até uma raiz marcada. Diálogo
  aberto pelo plugin não fica sob a raiz: precisa da tarefa 2.

## Tarefas

**Lote 1 — guarda e área livre (1–4, em ordem; não espera o dono)**

1. [x] Criar a guarda — `ui/plugin_events.py` (novo): `install()` idempotente
   embrulha `BaseControl._trigger_event`; `mark(control, callback)`; vale a marca
   mais próxima, e `callback=None` quer dizer “controle do app”. Só `Exception`;
   sem dono, `raise` (falha do app segue como hoje). Chamar `install()` no início
   de `main` (`app.py:34`) · verificar: tarefa 4 · direto
2. [x] Cobrir diálogo do plugin — mesma guarda: sem marca, olhar o `__module__` do
   manipulador (abrir `partial` e método) contra `MODULE_PREFIX`
   (`shared/plugins/loader.py:27`). O callback fica guardado **por página**
   (sessão) e pacote, nunca global: no `--web` há várias abas. Tornar pública
   `_package_name` (`loader.py:216`). Fechar o diálogo antes de avisar; sem
   callback, engolir e logar só o tipo · verificar: tarefa 4 · direto
3. [x] Ligar a área livre — `plugin_questions.py:194`: marcar `area.control` com
   callback que chama `_fail(tipo)` (`:225`) e registrar o pacote. Depois da
   resposta, `_fail` só tira a tela; a execução segue · verificar: tarefa 4 · direto
4. [x] Testar — `tests/test_plugin_events.py` (novo) com `Session` real: casos do
   spike, diálogo, falha do app que ainda sobe e duas sessões; `caplog` sem
   `SECRET`. A conexão falsa precisa serializar cada mensagem e o
   `get_page_patch()` com `msgpack` + `configure_encode_object_for_msgpack`,
   senão nada é montado. Área livre em `test_plugin_questions.py`
   · verificar: `uv run pytest`; `verificador` no commit · direto

**Lote 2 — página do plugin (5–7; a 6 depende da 5)**

5. [ ] ⚠ dono: galeria — `artifacts/galeria_s66/`: o que a página mostra quando um
   controle falha (a) antes de executar, (b) executando e (c) com resultado não
   salvo; dois temas, 375 e 1200 px. Opções: corpo vira o aviso do ADR 0044 ou
   corpo fica e o aviso aparece à parte. “Nada foi lido nem gravado” é falso em
   (b) e (c): propor texto. A 0044 recusou faixa no alto para página com erro:
   dizer isso na galeria · verificar: `verificador-visual` · direto
6. [ ] Ligar a página conforme o aprovado — `plugin_page.py:108` (`show`): marcar
   `body`, registrar o pacote e reusar `_fail` (`:184`) no que couber. Marcar
   `layout.attachments` e `layout.result.control` com `None`: são do app, mas
   ficam dentro do corpo · verificar: `test_plugin_page_host.py`, com clique que
   levanta nos casos (a), (b) e (c), e botão do app dentro do corpo · direto
7. [ ] Conferir no `--web` com plugin fictício (página, área livre e diálogo) —
   montar como `artifacts/spike_s49b/setup.py` · dois temas · verificador-visual

**Lote 3 — fechamento**
8. [ ] Docs — `docs/plugins/ui-e-opcoes.md:217`, adendos nos ADRs 0043 e 0044
   (`:43` diz o contrário), `docs/guide/armadilhas.md`, `CHANGELOG.md`; protocolo
   de fim do `AGENTS.md` · verificar: `uv run python scripts/check_docs.py` · direto

Revisão do lote 1: corpo que fica com valor inválido pode derrubar a sessão no
próximo clique (o auto-update valida a `Page`); `will_unmount` que levanta escapa.

## Aceite

- [ ] Plugin fictício com manipulador que levanta: a mensagem não aparece na tela nem no log
- [ ] Vale para a página do plugin, a área livre e diálogo aberto pelo plugin
- [ ] Depois da falha, o resto do app responde; lint, tipos, testes e docs verdes

## Riscos

- `_trigger_event` é interno do Flet e o `pyproject.toml` aceita `>=1.0.5`: o teste
  com `Session` real é o alarme numa atualização.
- Trocar o corpo perde o resultado não salvo: decidir na tarefa 5.

Próximo: S67 (item 21, publicar a `v0.7.0`).

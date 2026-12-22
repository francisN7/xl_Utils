# S44 — Telas de plugin: galeria, canal e atualização

**Porte:** M (três lotes independentes, contrato público novo)

**Design:** precisa de galeria (três telas e o diálogo de atualizar; o código de tela espera a aprovação do dono)

## Objetivo

O plugin pergunta no meio do `run` e recebe a resposta (testável sem tela), e
instalar de novo o mesmo `id` atualiza sem apagar `data/`.

## Fora de escopo

Desenhar as telas no app (S45: formulário e revisão; S46: grupos), plugin de
exemplo completo, docs do xl_U-Plugins (S47), release (S48).

## Tarefas

Lotes independentes, um commit cada. Ordem: tarefa 1 em segundo
plano, lotes 2 e 3, resto do lote 1. `verificador` só no fim de cada lote. ADR 0042 nasce no lote 2.

**Lote 1 — `S44: galeria`** (HTML em `artifacts/galeria_s44/`, fora do Git)

1. [x] Referências de formulário, revisão em massa, duplicatas e atualização, com links e datas · verificar: dossiê conferido · `pesquisador-de-referencias`
2. [ ] ⚠ dono — Galeria das 4 telas (3 a 5 direções cada), Dracula/Alucard, 1200/800/375 px; regras em `docs/rules/regras-de-design.md:14-50`. Revisão com 5 mil linhas (busca, filtro, lote, edição que persiste ao paginar); grupos com tirar linha; atualizar com versão mais nova, igual e mais antiga (igual ou mais antiga: permite com aviso, dono, 22/12/2026); formulário com coluna única e múltipla. Nomes, textos e botões são opções do dono · verificar: checklist `:197-209` · `direto` + `verificador-visual`
3. [ ] Registrar em `CURRENT.md` o caminho, o que não foi testado e a aprovação pendente (entra na S45) · `direto`

**Lote 2 — `S44: canal`** (4 → 5 → 6 → 7)

4. [x] Criar `core/plugins/screens.py`: `FormScreen`, `ReviewScreen`, `GroupsScreen` e `FormAnswer`, `ReviewAnswer`, `GroupsAnswer`, congeladas; `check_answer(tela, resposta)`. Campo de coluna do formulário é de escolha única ou múltipla, conforme o plugin declara (dono, 22/12/2026). Linha = mapping por chave de coluna, copiado; resposta da revisão traz todas as linhas na ordem original e recusa mudança em coluna de leitura; mesclar exige ≥ 2 linhas restantes. Erros `screen_invalid`/`answer_invalid` (`PluginError`) citam chave e nº da linha, nunca o valor; campos com células usam `repr=False` · verificar: `tests/test_plugin_screens.py` · `direto`
5. [x] `CancelToken.on_cancel(callback)` devolve quem desregistra — `shared/progress.py:47`. Com lock; já cancelado chama na hora; `cancel()` repetido não rechama; callback fora do lock · verificar: `tests/test_progress.py` · `direto`
6. [x] Criar `shared/plugins/ui_bridge.py`: `UiBridge(present, token).ask(tela)`, `PendingAsk.answer()/close()`, `AskCancelled`, `ScriptedUI(respostas)`. `present(tela, pending)` roda na thread do `run`. `answer` valida antes de soltar (inválida: espera continua); só a 1ª conclusão vale; `close()` também cancela o token. `ScriptedUI` valida igual, `AskCancelled()` na lista é levantada, falta de resposta dá `answers_missing`. Não importa `api.py` (ciclo) · verificar: `tests/test_plugin_ui_bridge.py`, com `join(timeout)` em toda thread · `direto`
7. [x] Ligar: `PluginRequest.ui` como último campo, com padrão que falha em `ui_unavailable` (`shared/plugins/api.py:35`; exportar telas, respostas, `AskCancelled`, `ScriptedUI`); `API_MINOR = 3` (`core/plugins/api_version.py:15`); `execute_plugin(..., present=None)` (`controllers/plugins.py:60-94`). Manifesto < 2.3 que chama `ask`: `ui_unavailable` pedindo `"2.3"`. `AskCancelled` que sai do `run` vira `PluginOutcome` vazio (`_show` já mostra “cancelada”). `plugin_tool.py` não muda · verificar: `tests/test_plugin_controller.py`; trocar `"2.3"` por `"2.4"` em `tests/test_plugin_manifest.py:280` · `direto`
8. [x] Docs do canal: ADR 0042 + índice `docs/adr/README.md` e `docs/README.md`; `api.md` (request, cancelamento, teste sem tela, “aceita só `2`” em Compatibilidade), `versionamento.md:34,42,57`, `ui-e-opcoes.md:173`; 2 módulos em `architecture.md:89,125`. Dizer que no app as telas chegam na S45/S46 · verificar: `verificador`, commit · `direto`

**Lote 3 — `S44: atualizar`** (9 → 10 → 11)

9. [ ] Criar `shared/plugins/swap.py`: copiar `data/` para o staging, mover a versão antiga para `.staging/previous-<id>`, promover, apagar a antiga; falha ao promover devolve a antiga. `recover(base)`: `previous-*` sem destino volta; com destino é apagada. Lock único em troca e `recover` · `direto`
10. [ ] `install_package(..., replace=False)` — `shared/plugins/install.py:95-167`. `recover` antes de `_cleanup_staging` (`:113`), senão a limpeza de 24 h apaga a única cópia, e no início de `scan_installed` (`:207`). Somar `data/` em `_ensure_space`; destino link/junction com `replace` dá `entry_unsafe`; manter `_promote` como ponto de falha dos testes; falha ao apagar a antiga não derruba a atualização. Não compara versões · verificar: `tests/test_plugin_install.py` (mantém `data/`, falha em `_promote`, queda entre as duas trocas, sem `replace` segue `plugin_duplicate`) · `direto`
11. [ ] Docs: ADR 0042 (atualização), `pacote.md:22,116-124`, `swap.py` em `architecture.md:126` · verificar: `verificador`, commit · `direto`
12. [ ] Protocolo de fim (`AGENTS.md`, item 3), spec da S45 com a ponte ligada à tela · `direto`

## Aceite

- [ ] galeria publicada, sem nada marcado, com o que não foi testado dito
- [ ] teste: três perguntas em sequência em outra thread recebem as respostas
- [ ] teste: cancelar e fechar soltam a espera; nenhuma thread fica presa
- [ ] teste: atualizar mantém `data/`; falha simulada mantém a versão antiga
- [ ] nenhum valor de célula vai para o log
- [ ] plugins 2, 2.1 e 2.2 seguem carregando

## Orçamento de contexto (~900 linhas, ponto de partida)

`docs/roadmap/main.md` (“Telas extras para plugins”), ADRs 0023, 0028 e 0035,
`shared/plugins/api.py`, `controllers/plugins.py`,
`ui/components/tool_run.py`, `shared/plugins/install.py` (instalar),
`core/plugins/api_version.py`, `ui/components/preview_table.py` (para a galeria).

## Arquivos prováveis

Os das tarefas; módulo novo entra em `architecture.md` no mesmo commit.

## Riscos

- Fechar o app com pergunta aberta prende a thread do `to_thread` e o processo:
  a S45 precisa chamar `close()` ao fechar a janela ou a sessão.
- Contrato antes da tela: se a galeria mudar a resposta, ajustar as dataclasses
  antes da S45 (não há release até a S48).
- Windows: `data/` aberta impede a troca (a antiga fica). Nada confere isso: o
  `ci.yml` só roda em Ubuntu e o `release.yml` só faz o build.

## Próximo depois desta

S45 — formulário e tabela de revisão no app.

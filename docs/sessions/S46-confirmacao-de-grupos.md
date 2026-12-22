# S46 — Confirmação de grupos e plugin de exemplo

**Porte:** M

**Design:** precisa de galeria (pequena, só as lacunas; a base da ADR 0043, linha Grupos, está aprovada e não volta à discussão)

## Objetivo

O plugin pede ao usuário a confirmação de grupos, e um plugin de exemplo mostra
as três telas (formulário, revisão e grupos).

## Fora de escopo

Contrato alinhado com o xl_U-Plugins (S47); página Plugins (S48); mudar
`GroupsScreen`/`GroupDecision` (`core/plugins/screens.py`).

## Base aprovada (galeria S45, opção B; `telaGrp`, `mesc` e `acaoLinha` em `artifacts/galeria_s45/index.html`)

- Bloco: seta abre/fecha, 1º valor da 1ª linha · “{n} linhas” (só as que ficam),
  caixa “Mesclar”. Linha tirada: riscada e suave, botão vira “É o mesmo”.
- Menos de 2 linhas no grupo: “Mesclar” desmarca e trava, com “⚠ Sobrou 1 linha:
  nada a mesclar”; devolver a linha destrava, sem remarcar.
- Resumo: “{n} grupos · {n} para mesclar · quem não for marcado continua separado”.
- Rodapé: “Cancelar execução” e “Continuar (N mesclagem(ns))”.

## Tarefas

**Lote 1 (tarefas 1–2, independentes da galeria e entre si)**

1. [x] Mover `_read_only`, `_row_box`, `_row_color`, `_minimum`, `_number` e suas constantes para `ui/components/plugin_cells.py`, sem `_` e sem mudar a revisão — `ui/components/plugin_review.py:22-30,487-522` · verificar: `uv run pytest tests/test_plugin_review_page.py` · direto
2. [x] Criar `GroupsState` em `core/plugins/groups.py`, sem Flet, no molde de `core/plugins/review.py`: `merge` inicial = `Group.merge`; tirar/devolver linha; `merge_count`; `has_edits` compara com o inicial (abrir/fechar não conta; desfazer volta a falso); `answer()` com um `GroupDecision` por grupo e posições em ordem crescente, também sem mesclar — verificar: `tests/test_plugin_groups.py` novo, passando cada resposta por `check_answer` · direto

**Lote 2 (tarefa 3; pode correr junto do lote 1, sem commit: `artifacts/` está fora do Git)**

3. [ ] ⚠ dono · Galeria em `artifacts/galeria_s46/` só com as lacunas abaixo, base aprovada como contexto, claro/escuro, largura cheia e <600 px — `docs/rules/regras-de-design.md` (“Galeria de escolhas” e “Antes de mostrar”) · verificar: `verificador-visual`, depois aprovação do conjunto; registrar em “Adendo (S46)” na ADR 0043 · direto
   - Muitos grupos: páginas de 50 linhas como na revisão, ou outra forma? Busca, filtros e “Mesclar todos”/“Nenhum”: entram?
   - Blocos começam abertos ou fechados? Passo de 720 ou 1200 px?
   - Número da linha: posição no grupo ou nada (o contrato não traz a linha da planilha)?
   - Texto sem nenhum grupo; <600 px: linha vira bloco, como na revisão?
   - Plugin de exemplo: nome, ícone, títulos e textos das três telas.

**Lote 3 (tarefas 4–6, em ordem; depende da 3)**

4. [ ] Pôr em `GroupsState` o que a galeria aprovar (páginas, busca, filtros). Se forem páginas: até 50 linhas, grupos inteiros; grupo maior que 50 continua na página seguinte com o cabeçalho repetido — verificar: teste com 1 grupo de 120 linhas e 2.500 grupos de 2 · direto
5. [ ] Criar `PluginGroups` em `ui/components/plugin_groups.py`, com a interface de `PluginReview` (`body`, `band`, `pager`, `edited`, `answer`, `resize`): só a página vira controle; uma ação refaz só o corpo do bloco e atualiza caixa e seta no lugar (recriá-las tira o foco); falha chama `on_error` só com o tipo; seta e botões com nome para leitor de tela que cite grupo e linha — verificar: `tests/test_plugin_groups_page.py` no molde de `tests/test_plugin_review_page.py` · direto
6. [ ] Ligar em `PluginQuestions`: aceitar `GroupsScreen` (`plugin_questions.py:111`), montar (`:213`), `resize` (`:147`), `_step_options` (`:244`), `_unmount` (`:280`), `_continue_clicked` (`:309`), `_cancel_clicked` (`:357`); `PluginStep` ganha troca do texto de “Continuar” (`plugin_step.py:57`). Manter o ramo `ui_unavailable` para tipo desconhecido; `test_groups_screen_is_unavailable` (`tests/test_plugin_questions.py:195`) vira teste de abrir e responder — verificar: pytest dos dois arquivos de tela · direto

**Lote 4 (tarefas 7–9; a 7 depende só do nome e textos da 3)**

7. [ ] Criar `docs/plugins/exemplos/tres-telas/` (`plugin.toml`, `lib/main.py`; id `exemplo.tres-telas`, `api_version = "2.3"`): formulário escolhe a coluna do nome → revisão dos nomes limpos com `pending` → grupos de nome igual sem acento/maiúscula → tabela final sem as linhas mescladas. Deixar `AskCancelled` subir; nada de célula no log. Sem `min_app_version`: o app ainda é 0.5.0 e recusaria (entra na S49) · direto
8. [ ] Testar o exemplo em `tests/test_plugin_examples.py`: `execute` ganha `present`, que responde às três telas; cancelar em cada uma devolve saída vazia; incluir nos testes de id e de pacote — verificar: `uv run pytest tests/test_plugin_examples.py` · direto
9. [ ] Conferir no `--web`: copiar `artifacts/spike_s45c/{montar,web}.py` para `artifacts/spike_s46/` (porta 8569), instalar o exemplo, 5 mil linhas fictícias; medir abrir, página, tirar linha e “Mesclar”; claro/escuro, ~1000 e 500 px, cancelar em cada tela · verificador-visual

**Lote 5 (tarefa 10, fechamento)**

10. [ ] Docs: `docs/plugins/api.md:129-132` (grupos já funcionam), `docs/plugins/README.md:49`, `primeiro-plugin.md:137`, `CHANGELOG.md` (Não lançado); protocolo de fim de sessão do `AGENTS.md` · `verificador` antes de cada commit · direto

## Aceite

- [ ] um plugin abre a tela de grupos e recebe a resposta
- [ ] o plugin de exemplo passa pelas três telas e cancela em cada uma
- [ ] 5 mil linhas em grupos no `--web` com tempos próximos aos da revisão (ADR 0043)
- [ ] lacunas aprovadas pelo dono e registradas na ADR 0043

## Arquivos prováveis (~1000 linhas, ponto de partida)

ADR 0043, `core/plugins/{review,screens}.py`, `ui/components/plugin_{review,questions,step}.py`, `tests/test_plugin_{review_page,questions,examples}.py`.

## Riscos

- Muitos grupos ou um grupo enorme na mesma tela: a página limita linhas, não grupos.
- Módulos novos sem citação em `architecture.md` derrubam o `check_docs.py`: citar cada um
  (perto de `:90` e `:161`) no mesmo lote em que nasce (tarefas 1, 2 e 5).

## Próximo depois desta

S47 — contrato e docs alinhados com o xl_U-Plugins.

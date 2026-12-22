# S45c — Revisão em tabela

**Porte:** M (3 lotes)

**Design:** precisa de galeria (pequena: a estrutura da revisão está aprovada no ADR 0043; a galeria cobre só o que ele não define)

## Objetivo

No app, o plugin abre a revisão com 5 mil linhas, com busca, filtro e ação em lote, e recebe a resposta.

## Fora de escopo

Grupos (S46) e atualizar plugin (S45d). Lote em coluna de texto ou `bool`.

## Tarefas

Lote 1 (1–2) não espera o dono. A 3 é independente do Lote 1. Lote 2 (4–6) só depois da aprovação da 3.

**Lote 1 — contrato e regra pura**

1. [x] `ReviewScreen.pending: tuple[str, str] | None = None`, último campo e fora do `repr` — `core/plugins/screens.py:91`; validar em `__post_init__`: coluna existe, é `choice` e `editable`, valor está nas `choices`; senão `screen_invalid` sem citar o valor · verificar: casos novos em `tests/test_plugin_screens.py` (`uv run pytest tests/test_plugin_screens.py`) · direto
2. [x] Criar `core/plugins/review.py` com `ReviewState` (sem Flet): edições, filtro, busca, seleção, página de 50, contagens, lote e `answer()` — novo; mover `_cell` de `ui/components/preview_table.py:254` para `core/text.py` como `cell_text` (usos: `preview_table.py:204`, `tests/test_preview_table.py:13,73-76`) · verificar: `tests/test_plugin_review.py` novo + `tests/test_preview_table.py` · direto
   - Coluna de ação = a de `pending`; sem ela, a primeira `choice` editável; sem nenhuma, não há seleção nem lote.
   - Abre no filtro de pendência se houver alguma; senão, em “Todas”. A ordem das linhas nunca muda.
   - Editada = valor diferente do original (desfazer à mão tira a marca). Linha sem edição devolve o objeto original (NaN e `pd.NA`).
   - Busca em todas as colunas com `text_key` (`core/tools/sort.py:79`), texto por linha em cache, refeito só na linha editada.
   - Trocar busca ou filtro volta à página 1 e mantém a seleção; o lote age em todas as selecionadas, inclusive fora da página, e limpa a seleção.

**Galeria**

3. [ ] ⚠ dono — Galeria em `artifacts/galeria_s45c/index.html` (fora do Git), partindo de `telaRev` variante C em `artifacts/galeria_s45/index.html:189-219`; regras em `docs/rules/regras-de-design.md:14-50` e `:197` · verificar: `verificador-visual` antes de mostrar; aprovação final do conjunto · direto
   - Mostrar com 3 e com 8 `choices`, 2 e 7 colunas, sem `pending`, sem `choice`, 0 linhas, busca sem resultado, texto longo, 1200/800/500 px, claro e escuro.
   - Dono decide ali: (a) filtros: um por `choice` ou só pendência, vazios, editadas e todas, e o que fazer com muitas; (b) textos do lote, da busca e do filtro de vazios com rótulos do plugin; (c) “Continuar” com pendência: livre (como na galeria S45), com aviso ou travado; (d) coluna “Linha” com a posição na tela ou sem ela; (e) largura máxima, trilha e largura em que a linha vira bloco; (f) estados vazios.
   - Registrar valores exatos em “Adendo (S45c)” no ADR 0043.

**Lote 2 — tela** (textos, larguras e estados: os aprovados na 3)

4. [ ] `PluginStep` aceita largura máxima, texto do cancelar, faixa fixa acima da rolagem e faixa de paginação — `ui/components/plugin_step.py:41-107`; os padrões mantêm formulário e área livre idênticos · verificar: `tests/test_plugin_questions.py` · direto
5. [ ] Criar `ui/components/plugin_review.py` (`PluginReview`: busca, filtros, lote, linhas em tabela ou bloco, paginação) sobre o `ReviewState` · verificar: teste da tela em `tests/test_plugin_review_page.py` · direto
   - Só as 50 linhas da página viram controles; refazê-las a cada troca. Linha em `ft.Row`/`Column` como `artifacts/spike_s45/measure.py:63`, não `DataTable`.
   - Digitar numa célula grava no `ReviewState` a cada tecla, sem redesenhar; contagens atualizam no `on_blur`.
   - Busca: handler `async` com espera de 300 ms; ao acordar, sair se chegou outra tecla ou se a tela já fechou.
   - Tooltip no `ft.Text`, não na célula; rótulo acessível em campo, seleção e botão de página.
6. [ ] Ligar no host — `ui/components/plugin_questions.py`: aceitar `ReviewScreen` (`:105`), montar (`:171`), responder (`:233`), confirmar cancelar só se editou (`:267`), soltar em `_unmount` (`:214`); `GroupsScreen` segue recusada · verificar: `tests/test_plugin_questions.py` · direto
   - Redesenhar sempre por `_render`; exceção ao montar linhas (valor com `str()` ruim) vai para `_fail`, só com o tipo.
   - Janela: `handle_resize` (`app.py:219`) avisa a pergunta à vista, que troca tabela/bloco só ao cruzar o limite.
   - `test_review_screen_is_unavailable` (`tests/test_plugin_questions.py:190`) passa a usar `GroupsScreen`; novos: resposta com lote, cancelar com e sem edição, sentinela fora do `caplog`, 5 mil linhas com 50 linhas montadas.

**Lote 3 — conferência e fechamento**

7. [ ] Conferir no app — copiar `artifacts/spike_s45b/{montar,web}.py` para `spike_s45c/` com cenário de revisão de 5 mil linhas fictícias; medir abrir, filtrar, página e lote; olhar 1200/800/500 px nos dois temas · verificar: tempos perto da tabela do ADR 0043 e nada de célula no log · verificador-visual
8. [ ] Docs — `docs/plugins/api.md:128-167` (`pending`, revisão disponível), `docs/reference/architecture.md` (`review.py`, `plugin_review.py`), `CHANGELOG.md` “Não lançado” e protocolo do `AGENTS.md` · verificar: `verificador` antes de cada commit de lote · direto

## Aceite

- [ ] 5 mil linhas sem travar, com os tempos anotados no ADR 0043
- [ ] nenhum valor de célula vai para o log
- [ ] o plugin recebe todas as linhas, na ordem, só com as edições
- [ ] galeria aprovada pelo dono antes do código da tela

## Orçamento de contexto (~1000 linhas, ponto de partida)

ADRs 0042 e 0043, `core/plugins/screens.py`, `ui/components/plugin_{questions,step,form}.py`, `tests/loop_page.py`.

## Riscos

- Tabela editável lenta no web (filtrar mediu 0,58 s): sem redesenho por tecla; se passar de 1 s, ⚠ conselheiro.
- Tecla e redesenho simultâneos perdem foco ou texto: conferir digitando rápido na 7.

## Próximo depois desta

S45d — atualizar plugin no app.

# S34 — Textos do painel de resultado fiéis ao estado

> **Ciclo 0012:** item 3 de **Do ciclo, em ordem** (`docs/roadmap/main.md`).

## Objetivo

O painel de resultado só diz o que de fato aconteceu: com arquivo anexado, não
pede “Selecione um arquivo”; salvo em `output/`, não fala em “destino escolhido”.

## Contexto

- Visto na S28, vale para todas as ferramentas (`ui/components/tool_layout.py`).
- `_files_changed` (l. ~325) e `_labeled_changed` (l. ~342) chamam
  `self.result.set_idle()` sem mensagem, mesmo quando há arquivo: o padrão de
  `ResultPanel.set_idle` (`ui/components/result_panel.py` l. ~270) é
  “Selecione um arquivo para começar.”.
- `_saved` (l. ~950) sempre diz “Arquivo gravado no destino escolhido.” (ou
  “N arquivo(s) … no destino escolhido.”), também no “Salvar em output/”, onde
  ninguém escolheu destino.

## Fora de escopo

- Os textos de vazio das páginas (`ui/pages/*.py`, “Selecione um arquivo”) e do
  `sheet_selector` — só se o mesmo erro aparecer ali (aí anotar no backlog).
- Mudar o fluxo de salvar (S30 fechou isso; não voltar ao `unique_path`).

## Tarefas

1. Idle com arquivo: mensagem que diz o próximo passo (ex.: “Pronto para
   executar.”); sem arquivo (lista vazia, entrada rotulada obrigatória
   faltando), o texto atual. Em entradas rotuladas, refletir o `_ready()`.
2. `_saved`: receber de onde veio o destino (diálogo × `output/`) e montar o
   detalhe conforme o caso (ex.: “Arquivo gravado em output/.”). Achar quem
   chama `_saved` e passar a origem; sem flag global.
3. Testes de UI headless (procure os testes do `ToolLayout`/`ResultPanel` com
   `grep -rn "set_idle\|Salvo com sucesso" tests`): idle com/sem arquivo;
   salvar pelo diálogo × em `output/`.
4. `verificador-visual` no `--web` (uma ferramenta nativa e um plugin): anexar,
   ver o texto; salvar nos dois modos, ver o detalhe.
5. `docs/reference/ui.md` (estados do painel, tabela perto da l. ~345) e
   `CHANGELOG.md` (Fixed).

## Aceite

- [ ] Com arquivo anexado, o painel não pede para selecionar arquivo.
- [ ] “Salvar em output/” não menciona destino escolhido; o diálogo continua dizendo.
- [ ] Testes novos cobrem os dois casos; `ruff`/`pytest`/`check_docs` verdes.

## Orçamento de contexto (~250 linhas, ponto de partida)

`tool_layout.py` l. 320–360 e 900–970 (e quem chama `_saved`), `result_panel.py`
l. 250–300, tabela de estados em `docs/reference/ui.md`.

## Arquivos prováveis

`src/xl_utils/ui/components/tool_layout.py`, `src/xl_utils/ui/components/result_panel.py`,
testes do layout em `tests/`, `docs/reference/ui.md`, `CHANGELOG.md`.

## Riscos

- Testes existentes podem procurar o texto antigo; ajustar, não apagar.
- Salvar roda em `asyncio.to_thread`: a mensagem é montada de volta na UI thread.

## Próximo depois desta

S35 — Prévia com largura de coluna limitada (conferir `docs/roadmap/main.md`).

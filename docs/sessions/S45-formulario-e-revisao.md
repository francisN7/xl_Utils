# S45 — Formulário, revisão em tabela e atualizar plugin no app

**Porte:** G (classificar de novo na abertura; o `planejador` pode dividir)

**Design:** precisa de galeria (a galeria da S44 está em `artifacts/galeria_s44/index.html`, sem escolhas do dono: código de tela só depois da aprovação)

## Objetivo

No app, o plugin abre o formulário e a tabela de revisão e recebe a resposta, e
o usuário atualiza um plugin instalado.

## Fora de escopo

Confirmação de grupos e plugin de exemplo (S46), docs do xl_U-Plugins (S47),
release (S48).

## Tarefas

Detalhadas pelo `planejador` na abertura. Começa pelas escolhas da galeria.

1. Ler as escolhas do dono, fechar a galeria e registrar o design (ADR).
2. Ligar `present` da thread do `run` à tela (`controllers/plugins.py`,
   `ui/pages/plugin_tool.py`, `ui/components/tool_run.py`).
3. Formulário e revisão com 5 mil linhas (medir no Flet antes).
4. Botão e diálogo de atualizar (`install_package(..., replace=True)`), com
   aviso para versão igual ou mais antiga.

## Aceite

- [ ] design aprovado pelo dono antes do código de tela
- [ ] um plugin de teste pergunta e recebe no app, com 5 mil linhas sem travar
- [ ] cancelar, fechar a tela e fechar o app não deixam thread presa
- [ ] atualizar mantém `data/`
- [ ] nenhum valor de célula vai para o log

## Pontos que a S44 deixou para cá (ADR 0042)

- Chamar `PendingAsk.close()` ao fechar a janela ou a sessão; não abrir tela se
  `pending.done`; `present` roda na thread do `run`, não na UI.
- Não atualizar plugin em execução; depois de atualizar, `PluginLoader.forget`
  (o cache não nota reinstalação da mesma versão).
- Campo de coluna: único ou múltiplo, conforme o plugin.

## Orçamento de contexto (~1000 linhas, ponto de partida)

ADR 0042, `core/plugins/screens.py`, `shared/plugins/{ui_bridge,install}.py`,
`ui/pages/{plugin_tool,plugins}.py`, `ui/components/{tool_run,overlay_host,preview_table}.py`.

## Arquivos prováveis

Os acima, `controllers/plugins.py`, testes de UI de plugin.

## Riscos

- Desempenho da tabela editável no Flet: spike antes de fechar o design.
- Se a tela escolhida pedir outro formato de resposta, ajustar `screens.py`
  antes da S48 (não há release até lá).

## Próximo depois desta

S46 — confirmação de grupos e plugin de exemplo com as três telas.

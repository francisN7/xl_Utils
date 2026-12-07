# S30 — Salvar com nome trocado sem arquivo vazio nem `_001`

> **Ciclo 0011:** item 3 de **Do ciclo, em ordem** (`docs/roadmap/main.md`).

## Objetivo

Ao trocar o nome no diálogo “Salvar” de uma saída única, o app grava um só
arquivo, com o nome escolhido, sem deixar um `.xlsx` vazio nem desviar para
`_001`.

## Contexto

- Visto no Mesclar: `115009 - Agenda concluídos.xlsx` vazio e
  `…_001.xlsx` com o conteúdo.
- Hipótese a confirmar: o seletor nativo do Linux cria o arquivo vazio ao
  confirmar; `save_chosen` (`core/save.py:38`) → `save_item` →
  `save_workbook` (`core/io.py:160`) não sobrescreve e desvia para `_001`
  (`core/paths.unique_path`).
- O fluxo é de toda saída única: `ToolLayout._pick_and_save`
  (`ui/components/tool_layout.py:692`) → `save_chosen`. O diálogo do sistema
  já pergunta antes de substituir, então o caminho escolhido nele deve ser
  gravado como está.
- O “nunca sobrescrever” continua para **Salvar em output** e para várias
  saídas numa pasta.

## Fora de escopo

- Salvar no Drive (`ui/drive.py`, nomes livres já tratados lá).
- Divisão em partes acima de `ROW_LIMIT` (só conferir que segue igual).
- Corte de texto nos cartões (S31).

## Tarefas

1. Reproduzir: confirmar se o arquivo vazio vem do seletor (Linux; `--web`
   com o spike não serve, porque troca o seletor) e qual o tamanho dele.
2. `core/save.py`: saída única pelo diálogo grava no caminho escolhido,
   substituindo (o diálogo já confirmou); partes acima do limite e várias
   saídas mantêm o nome livre. Decidir se só substitui arquivo vazio ou
   qualquer um (questionário se ficar em aberto).
3. Testes do core: destino existente vazio e com conteúdo, partes, vários
   itens, `save_to_output` intacto.
4. Docs: `docs/ajuda.html` (regra de salvar), `reference/ui.md` se citar o
   sufixo, `CHANGELOG.md` (Fixed).
5. Conferir no desktop (Linux) com arquivo real; Windows fica com o dono.

## Aceite

- [ ] Nome trocado no diálogo gera um só arquivo, com esse nome e o conteúdo.
- [ ] Salvar em output e várias saídas continuam sem sobrescrever.
- [ ] `ruff`/`pytest`/`check_docs` verdes.

## Orçamento de contexto (~250 linhas, ponto de partida)

`core/save.py` (136), `core/paths.py` (1–50), `tool_layout.py` 680–760 e os
testes de salvar por `grep -n "save_chosen\|unique_path" tests/`.

## Riscos

- `save_workbook` pode ser usado por outros caminhos que contam com o
  “nunca sobrescrever”: conferir quem chama antes de mudar.
- O seletor do Windows pode não criar o arquivo: a regra não deve depender
  disso.

## Próximo depois desta

S31 — cartões do Início sem corte de texto.

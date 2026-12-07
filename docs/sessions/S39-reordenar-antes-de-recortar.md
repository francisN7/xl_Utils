# S39 — Reordenar antes de recortar

> **Ciclo 0012:** item 8 de **Do ciclo, em ordem** (`docs/roadmap/main.md`).

## Objetivo

No Recortar, uma opção ordena a planilha por uma ou mais colunas (com tipo de
comparação e sentido por coluna) antes de dividi-la; a saída mantém os valores
e tipos originais das células.

## Contexto

- `core/tools/cut.py` (69 l.): `split_frame`, `split_frame_by_parts`,
  `split_workbook`, `split_workbook_by_parts`; a ordenação entra antes delas,
  como função pura (módulo vizinho, ex.: `core/tools/sort.py`).
- `controllers/cut.py` (112 l.) e `ui/pages/cut.py` (189 l.); testes em
  `tests/test_cut.py`.
- O tipo escolhido vale só para comparar: chave derivada (ex.: “31/12/2024” como
  data só na chave), nunca grava convertido. Tudo passa pelo pipeline do
  `all_str` antes, como as demais ferramentas.

## Decisão a tomar no início (questionário ao dono)

- Tipos e formatos aceitos: texto, número (vírgula decimal, milhar com ponto),
  data (BR `dd/mm/aaaa`, ISO; com hora?).
- Valores que não convertem: no fim, com aviso da contagem (sugestão).
- A ordem vale por aba ou a mesma para todas (colunas por nome).
- Texto: diferencia maiúscula/acento ou não.
- Quantas colunas de prioridade (sugestão: até 3) e como a UI as monta.

## Fora de escopo

- Ordenar em outras ferramentas; filtros; mudar o recorte em si.

## Tarefas

1. Função pura de ordenação estável (`sort_frame(frame, keys)`) com chaves
   derivadas por tipo e não convertidos no fim; testes unitários por tipo.
2. Ligar no controller antes do recorte (linhas e partes, uma ou várias abas).
3. UI: liga/desliga “Ordenar antes de recortar”; para cada prioridade, coluna,
   tipo e sentido; colunas vêm das abas lidas. Aviso de não convertidos no
   painel de resultado.
4. Testes em `tests/test_cut.py` (controller/UI headless) e novos do core.
5. `verificador-visual` no `--web` (8550) a 800/1440 px, dois temas, com
   planilha fictícia de datas/números em texto.
6. `docs/reference/` da ferramenta, `docs/ajuda.html` se a regra de uso mudar
   (ADR 0034), `CHANGELOG.md` (Added).

## Aceite

- [ ] Ordenação por 2+ colunas com tipos diferentes, crescente/decrescente, estável.
- [ ] Arquivo gravado com valores e tipos originais; não convertidos no fim com aviso.
- [ ] Testes novos; `ruff`/`pytest`/`check_docs` verdes.

## Orçamento de contexto (~400 linhas, ponto de partida)

`core/tools/cut.py`, `controllers/cut.py`, `ui/pages/cut.py` inteiros;
`tests/test_cut.py` (padrão); seção do Recortar em `docs/reference/`.

## Arquivos prováveis

`src/xl_utils/core/tools/{cut,sort}.py`, `src/xl_utils/controllers/cut.py`,
`src/xl_utils/ui/pages/cut.py`, `tests/test_cut.py`, `tests/test_sort.py`,
`docs/guide/code-tour.md` ou `architecture.md` (módulo novo: `check_docs`).

## Riscos

- Módulo novo em `src/` sem menção no mapa reprova o `check_docs`.
- Ordenar por chave derivada sem estabilidade troca linhas empatadas.
- Opções demais na coluna de entrada: conferir rolagem no `--web` estreito.

## Próximo depois desta

S40 — Extrator de CNJ aceita PDF (conferir `docs/roadmap/main.md`).

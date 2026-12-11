# Spike S42b — reconstrução de tabela a partir de PDF e imagem

> Referência para a S42c (núcleo em `core/`). Medição feita na S42b com fixtures fictícias e a
> captura real do dono; o código do spike ficou em `artifacts/spike_s42b/` (fora do Git:
> `words.py`, `table.py`, `medir.py`, `fixtures.py`, `relatorio.md`). Rodar a matriz: dentro da pasta, `PYTHONPATH=. uv run --project ../.. python medir.py [filtro]`.

## Resultado

**Modo escolhido: grade com recuo para posição.** Detectar as linhas desenhadas (projeção com
numpy, limiar 240, linha = ≥ 70% da largura; faixa cinza grossa do Excel conta pela borda interna;
linhas a menos de 8 px se fundem), **apagar as linhas**, rodar o OCR da página inteira (PSM 6) e
atribuir cada palavra à célula pelo centro. Sem grade (menos de 2 linhas em cada eixo): modo posição
(calhas de x vazias em ≥ 60% das linhas; só serve com colunas densas). PDF com camada de texto:
`get_charbox` agrupado em palavras e a mesma montagem (100%, 0,1 s/página).

| fixture | resultado |
|---|---|
| PDF textual, 2 páginas, com e sem bordas | 100% das células; cabeçalho repetido fora; Q3 100% (título, nota, numeração) |
| PNG com bordas, sem bordas, multilinha, ruído/JPEG | 100% (0,5 s) |
| PNG inclinada 1,5° | 100% **só com deskew** (sem ele o OCR devolve 0x0); deskew por projeção ±3° |
| PDF escaneado (200 dpi) | 99% (0,7 s/página) |
| **print do dono** (14 colunas, multilinha, palavra quebrada, 9 px) | forma 11×14 certa; **98%** das células (97% das não vazias) com ampliação 4× (97% a 3×), 2,2 s |

O que a medição ensinou:
- OCR da página com as linhas desenhadas se perde (16 palavras de ~60): apagar as linhas resolve.
- Junção sem espaço só quando a linha anterior tem **uma** palavra e encosta na borda (senão
  “não”+“possuem” vira “nãopossuem”); a continuação herda a caixa alta (“ADMINISTRATI”+“vo”).
- Traços soltos do OCR (`—`, `|`) saem das palavras; parênteses na continuação (“(o)”) também.
- PSM 11 e OCR célula a célula não ganham do PSM 6 da página (91% e 90% no print): descartados.
- Modo posição falha no print (22×4): colunas vazias (J–M) e texto alinhado embaixo quebram as calhas.

Falhas que sobram no print (4 de 154): “REQUERIMENT(9)” (o “O” sozinho lido como 9), “ARQUIVAMENTfo)” e
duas vezes “CONTRARIO” (acento perdido a 9 px). Limites: as fixtures são sintéticas e fáceis; o print
é o único documento real. **Não cobertos:** PDF misto (página com texto e imagem), tabela sem borda
com célula multilinha ou colunas vazias, tabelas mescladas, rotação de 90°, e `ESCANEADO.pdf` do spike
S28 (é só um quadrado azul, sem tabela).

## Medição S42f (produto)

2026-12-11, `pdf_to_tables` contra o gabarito do spike, já com o limiar de tinta que
acompanha a cor do papel (antes, fundo cinza-claro virava “grade” e a página voltava vazia).

| arquivo | células certas | s/página |
|---|---|---|
| PDF textual, com e sem bordas (2 p.) | 100% | ≤ 0,3 |
| PDF escaneado | 98,7% | 1,0 |
| PNG com bordas, sem bordas, multilinha, inclinada; JPEG com ruído | 100% | 0,5–0,6 |
| print do Excel do dono (11×14) | 98,1% | 3,6 |

PDF de 60 páginas sem tabela: 1,8 s, tudo na aba `TEXTO`.

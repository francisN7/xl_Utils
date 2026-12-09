# S42c — Converter PDF para XLSX: núcleo da tabela em `core/` (rascunho)

> Depende da S42b (modo e números do spike). Plano detalhado na abertura (`planejador`).

## Objetivo

Função pura que lê PDF/imagem por página (D4) e devolve duas tabelas `str`: a reconstruída
(páginas emendadas, cabeçalho repetido fora) e a aba `TEXTO` (`TEXTO`, `PÁGINA`, `TIPO PRESUMIDO`),
com testes nas fixtures fictícias reduzidas do spike.

## Ponto de partida (do spike S42b)

Resultado e heurísticas em [`../reference/spike-s42b-tabela.md`](../reference/spike-s42b-tabela.md); código de
referência em `artifacts/spike_s42b/{words,table,medir}.py` (fora do Git; reescrever em `core/`
sem importar de lá). Modo: grade com recuo para posição, apagar as linhas antes do OCR, junção só de
linha com uma palavra encostada na borda, deskew para imagem inclinada, ampliação 4× para fonte
pequena (a calibrar por altura de palavra). Falta cobrir: PDF misto, borda ausente com multilinha.

## Fora de escopo

UI, controller e registro (S42d); build (S42e).

# S42c — Converter PDF para XLSX: núcleo da tabela em `core/` (rascunho)

> Depende da S42b (modo e números do spike). Plano detalhado na abertura (`planejador`).

## Objetivo

Função pura que lê PDF/imagem por página (D4) e devolve duas tabelas `str`: a reconstruída
(páginas emendadas, cabeçalho repetido fora) e a aba `TEXTO` (`TEXTO`, `PÁGINA`, `TIPO PRESUMIDO`),
com testes nas fixtures fictícias reduzidas do spike.

## Fora de escopo

UI, controller e registro (S42d); build (S42e).

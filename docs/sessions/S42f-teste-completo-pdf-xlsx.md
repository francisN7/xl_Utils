# S42f — Converter PDF para XLSX: teste completo (rascunho)

> Depende da S42e (testar também o executável empacotado). Plano na abertura (`planejador`).

## Objetivo

Garantir o funcionamento correto da ferramenta em todos os casos de teste cobertos na S42b e nas
sessões S42c–S42e, com arquivos reais e fictícios, pela UI e pelo executável.

## Casos a cobrir (mínimo)

- Entrada: PDF com texto, PDF escaneado, PDF misto (página com texto e imagem), PNG, JPEG, TIFF
  multipágina; PDF de 2 ou mais páginas com cabeçalho repetido.
- Tabela: com bordas, sem bordas, célula multilinha, palavra quebrada no meio, colunas vazias,
  imagem inclinada, ruído/JPEG, fonte pequena (a captura do dono: 11×14, ≥ 90%).
- Saída: aba da tabela e aba `TEXTO` (`TEXTO`, `PÁGINA`, `TIPO PRESUMIDO`); só `.xlsx`; datas e
  zeros à esquerda intactos; nome do original nunca alterado.
- Fluxo: progresso por página, cancelar sem salvar, vários arquivos, Drive com imagem e PDF.
- Regressão: CNJ e demais ferramentas iguais; lint, formato, pyright, testes e docs verdes.
- Empacotado: Windows (`flet pack`, instalador) e AppImage rodam o OCR (DLLs do `tesserocr`).

## Fora de escopo

Mudança de comportamento (falha achada vira correção nesta sessão só se pequena; senão, item de
backlog ou sessão nova); manuscrito; células mescladas; rotação de 90°.

## Aceite

- [ ] Cada caso acima tem teste automatizado ou roteiro executado, com resultado registrado.
- [ ] Falhas achadas corrigidas ou registradas com decisão do dono.

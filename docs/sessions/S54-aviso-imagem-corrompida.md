# S54 — Aviso de imagem corrompida em português

**Porte:** P

**Design:** aplica o aprovado

## Objetivo

Converter PDF para XLSX com imagem corrompida mostra um aviso em PT-BR, só com
o nome do arquivo (item 5 do ciclo 0014).

## Fora de escopo

Mudar o painel de resultado; o título do seletor (item 6); os outros itens do
ciclo.

## Tarefas

1. Reproduzir por teste com um arquivo fictício inválido de extensão de imagem.
2. Traduzir o erro em `core/` e tirar o caminho completo do aviso.
3. Conferir com o `verificador-visual`.

## Aceite

- [ ] O aviso não traz texto em inglês nem caminho completo
- [ ] lint, tipos, testes e docs verdes

## Orçamento de contexto (~250 linhas, ponto de partida)

`core/ocr`, `core/pdf` e o controller da ferramenta; procure com `grep`.

## Arquivos prováveis

`src/xl_utils/core/`.

## Riscos

O “Copiar diagnóstico” deve continuar com o erro original e o traceback.

## Próximo depois desta

S55 — item 6 do ciclo (conferir `docs/roadmap/main.md`).

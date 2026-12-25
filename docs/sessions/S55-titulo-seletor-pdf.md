# S55 — Título do seletor no Converter PDF

**Porte:** P

**Design:** aplica o aprovado

## Objetivo

No desktop, o seletor de arquivo do Converter PDF para XLSX pede PDF ou imagem,
não “Selecione a planilha” (item 6 do ciclo 0014).

## Fora de escopo

Texto da área de escolha depois de remover o arquivo (item 9); os outros itens
do ciclo.

## Tarefas

1. Teste do título do seletor por tipo de ferramenta (PDF/imagem e planilha).
2. Escolher o título conforme o que a ferramenta aceita.

## Aceite

- [ ] Converter PDF abre o seletor com título de PDF/imagem; as demais não mudam
- [ ] lint, tipos, testes e docs verdes

## Orçamento de contexto (~120 linhas, ponto de partida)

`ui/components/file_input.py` (`dialog_title`, perto da linha 134).

## Arquivos prováveis

`src/xl_utils/ui/components/file_input.py`, `tests/`.

## Riscos

Outras ferramentas que aceitam PDF além da planilha: conferir o texto delas.

## Próximo depois desta

S56 — item 7 do ciclo (conferir `docs/roadmap/main.md`).

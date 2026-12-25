# S56 — Opção `int` negativa em plugin

**Porte:** P

**Design:** aplica o aprovado

## Objetivo

Opção `int` de plugin com `min` negativo pode ser digitada na página da
ferramenta (item 7 do ciclo 0014).

## Fora de escopo

O formulário de `request.ui`, que já aceita; os outros itens do ciclo.

## Tarefas

1. Teste: campo com `min` negativo aceita `-`; sem `min` negativo, só dígitos.
2. Escolher o filtro do campo conforme o `min` declarado.

## Aceite

- [ ] Valor negativo digitado chega ao plugin; fora do intervalo continua recusado
- [ ] lint, tipos, testes e docs verdes

## Orçamento de contexto (~150 linhas, ponto de partida)

`ui/pages/plugin_tool.py` (`_control` e a leitura das opções);
`core/plugins/manifest_options.py` (`min`/`max`).

## Arquivos prováveis

`src/xl_utils/ui/pages/plugin_tool.py`, `tests/`.

## Riscos

Valor incompleto (`-` sozinho): conferir a mensagem na leitura das opções.

## Próximo depois desta

S57 — item 8 do ciclo (conferir `docs/roadmap/main.md`).

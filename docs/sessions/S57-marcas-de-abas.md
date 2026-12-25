# S57 — Marcas de abas na troca de arquivo

**Porte:** P

**Design:** aplica o aprovado

## Objetivo

Trocar a lista de arquivos antes de acabar a leitura das abas não perde as
marcas do arquivo que continua (item 8 do ciclo 0014).

## Fora de escopo

Os outros itens do ciclo.

## Tarefas

1. Reproduzir em teste: marcar abas, trocar a lista e trocar de novo antes de
   `set_sheet_names`. Visto só lendo o código: se não reproduzir, registrar.
2. Manter em `kept_sheets` o que ainda não voltou de uma leitura.

## Aceite

- [ ] Marcas do arquivo mantido voltam depois de duas trocas seguidas
- [ ] Arquivo retirado da lista não deixa marca guardada
- [ ] lint, tipos, testes e docs verdes

## Orçamento de contexto (~120 linhas, ponto de partida)

`ui/state.py` (`select_files`, `set_sheet_names`);
`ui/components/tool_inputs.py` (leitura das abas).

## Arquivos prováveis

`src/xl_utils/ui/state.py`, `tests/`.

## Riscos

Leitura antiga que chega depois da troca: conferir se é descartada.

## Próximo depois desta

S58 — item 9 do ciclo (conferir `docs/roadmap/main.md`).

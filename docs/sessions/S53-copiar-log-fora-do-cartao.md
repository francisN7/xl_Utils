# S53 — Ícone de copiar log dentro do cartão

**Porte:** P

**Design:** aplica o aprovado

## Objetivo

Depois de “Não foi possível copiar.”, o ícone de copiar log continua dentro do
cartão a 800 px (item 4 do ciclo 0014).

## Fora de escopo

Redesenhar o painel de resultado; por que a cópia falha no `--web`; os outros
itens do ciclo.

## Tarefas

1. Reproduzir no `--web` a 800 px, dois temas.
2. No cabeçalho do log, deixar o aviso encolher ou quebrar sem empurrar o ícone.
3. Conferir com o `verificador-visual`.

## Aceite

- [ ] Com o aviso à vista, o ícone fica dentro do cartão a 800 px, dois temas
- [ ] lint, tipos, testes e docs verdes

## Orçamento de contexto (~200 linhas, ponto de partida)

`ui/components/result_log.py` e os testes que o usam.

## Arquivos prováveis

`src/xl_utils/ui/components/result_log.py`.

## Riscos

O perfil isolado (`scripts/web_isolado.py`) precisa de um arquivo na fila
(`picks.txt`) para haver log. Se a correção exigir visual novo, vira galeria.

## Próximo depois desta

S54 — item 5 do ciclo (conferir `docs/roadmap/main.md`).

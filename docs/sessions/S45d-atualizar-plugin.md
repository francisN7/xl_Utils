# S45d — Atualizar plugin no app

**Porte:** M (a confirmar na abertura)

**Design:** aplica o aprovado (conjunto da S45a; sem aprovação, o código de tela não começa)

## Objetivo

O usuário atualiza um plugin instalado sem perder os dados dele.

## Fora de escopo

Formulário e revisão (S45b, S45c); não depende delas.

## Tarefas

Detalhadas pelo `planejador` na abertura. Pontos de partida:

1. Botão e diálogo de comparação; `install_package(..., replace=True)`; aviso para versão igual ou mais antiga.
2. Bloquear com o plugin em execução (`layout.busy.reason == "run"`); depois, `_after_change` faz o `forget`.

## Aceite

- [ ] atualizar mantém `data/`
- [ ] não atualiza plugin em execução

## Orçamento de contexto (~1000 linhas, ponto de partida)

ADR 0042, `shared/plugins/{install,swap}.py`, `ui/pages/plugins.py`.

## Riscos

Troca com `data/` aberta no Windows segue sem teste.

## Próximo depois desta

S46 — confirmação de grupos e plugin de exemplo.

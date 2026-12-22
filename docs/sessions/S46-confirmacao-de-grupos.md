# S46 — Confirmação de grupos e plugin de exemplo

**Porte:** M (a confirmar na abertura)

**Design:** aplica o aprovado (ADR 0043, “Design aprovado”, linha Grupos)

## Objetivo

O plugin pede ao usuário a confirmação de grupos, e um plugin de exemplo mostra
as três telas (formulário, revisão e grupos).

## Fora de escopo

Contrato alinhado com o xl_U-Plugins (S47); página Plugins (S48).

## Tarefas

Detalhadas pelo `planejador` na abertura. Pontos de partida:

1. Desenhar `GroupsScreen` no app, que hoje responde `ui_unavailable`.
2. Plugin de exemplo com as três telas.

## Aceite

- [ ] um plugin abre a tela de grupos e recebe a resposta
- [ ] o plugin de exemplo passa pelas três telas

## Orçamento de contexto (~1000 linhas, ponto de partida)

ADRs 0042 e 0043, `core/plugins/review.py`, `ui/components/plugin_review.py`.

## Riscos

Muitos grupos na mesma tela: medir como na revisão (5 mil linhas no `--web`).

## Próximo depois desta

S47 — contrato e docs alinhados com o xl_U-Plugins.

# S65 — Nome do plugin no diálogo de voltar versão

**Porte:** P

**Design:** precisa de galeria (texto aprovado no ADR 0043 muda)

## Objetivo

O diálogo “Voltar para uma versão mais antiga?” diz de qual plugin se trata
(item 18 do ciclo 0014).

## Fora de escopo

Outros diálogos, os itens 20 e 21 e o contraste da descrição do cabeçalho.

## Tarefas

1. Galeria pequena com opções de texto (título e corpo), nomes curtos e longos.
2. ⚠ dono Aprovação; adendo ao ADR 0043.
3. Aplicar o texto, com teste.

## Aceite

- [ ] Texto aprovado aparece com o nome do plugin, inclusive nome longo
- [ ] lint, tipos, testes e docs verdes

## Orçamento de contexto (~150 linhas, ponto de partida)

`ui/components/plugin_cards.py` (perto da linha 427), `tests/test_plugins_ui.py`
(perto da linha 754), ADR 0043.

## Arquivos prováveis

`ui/components/plugin_cards.py`, `tests/test_plugins_ui.py`.

## Riscos

Nome longo quebrar o título do diálogo em janela estreita.

## Próximo depois desta

S66 — item 20, exceção em controle do plugin (conferir `docs/roadmap/main.md`).

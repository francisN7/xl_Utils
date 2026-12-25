# S59 — Plugin não pisca ao “Continuar”

**Porte:** M

**Design:** precisa de galeria (o que a tela mostra na espera)

## Objetivo

Num plugin com mais de uma tela, ao clicar em “Continuar” a tela fica, parada,
até a próxima pergunta ou o fim da execução, sem mostrar a página por trás
(item 10 do ciclo 0014; visto no Deduplicar 1.2.0).

## Fora de escopo

Os outros itens do ciclo, a página própria do plugin e mudanças no contrato de
plugins.

## Aceite

- [ ] Entre uma tela e a próxima, a página com os arquivos não aparece
- [ ] Fim, erro e cancelamento da execução fecham a tela
- [ ] lint, tipos, testes e docs verdes

## Orçamento de contexto (~300 linhas, ponto de partida)

`ui/components/plugin_questions.py` (`_send`, `dismiss`,
`dismiss_from_thread`), `ui/pages/plugin_tool.py` (perto de `dismiss()`),
`shared/plugins/ui_bridge.py`, `tests/test_app_plugin_questions.py`.

## Riscos

Tela presa aberta se o plugin não pedir outra e a execução não a fechar.
Envio duplo se o botão continuar clicável durante a espera.

## Próximo depois desta

S60 — item 11 do ciclo (conferir `docs/roadmap/main.md`).

# S63 — Atualizar plugin instalado mas ilegível

**Porte:** M

**Design:** precisa de galeria (caso sem desenho)

## Objetivo

Instalar o pacote novo por cima de um plugin ilegível (ex.: feito para a API 1)
sem apagar a pasta à mão (item 15 do ciclo 0014).

## Fora de escopo

Os outros itens do ciclo, tela de cópias salvas da `data/` e a publicação da 0.7.0.

## Tarefas

1. Reproduzir: pacote novo sobre pasta ilegível é recusado hoje.
2. Galeria do caso (o que a tela pergunta e o que acontece com a `data/`).
3. Aplicar o aprovado, com testes.

## Aceite

- [ ] Plugin ilegível é atualizado pela tela, sem perder a `data/` sem aviso
- [ ] lint, tipos, testes e docs verdes

## Orçamento de contexto (~350 linhas, ponto de partida)

`shared/plugins/install.py` (`install_package`), `ui/pages/plugins.py`
(instalar e atualizar), `ui/components/plugin_cards.py` (diálogos).

## Arquivos prováveis

`shared/plugins/{install,backups}.py`, `tests/test_plugins_ui.py`.

## Riscos

Apagar dados do usuário ao trocar a pasta; nome da pasta diferente do `id`.

## Próximo depois desta

S64 — próximo item aberto do ciclo (conferir `docs/roadmap/main.md`).

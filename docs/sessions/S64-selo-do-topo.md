# S64 — Selo do topo durante a execução e na falha

**Porte:** M

**Design:** precisa de galeria (estados do selo sem decisão registrada)

## Objetivo

O selo do topo das ferramentas e páginas de plugin deixa de dizer “Pronto”
durante a execução e depois de uma falha (itens 17 e 19 do ciclo 0014).

## Fora de escopo

Barra de andamento com contagem, os outros itens do ciclo e a publicação da 0.7.0.

## Tarefas

**Lote 0: galeria (fora do Git; nenhum código de tela antes da aprovação)**

1. [x] Reproduzir e capturar os dois casos — selo fixo em `ui/components/tool_layout.py:150-166` · verificar: `scripts/web_isolado.py artifacts/spike_s59` (execução) e `artifacts/spike_s49b` (plugin `teste.erro`) · verificador-visual
2. [x] ⚠ dono Galeria em `artifacts/galeria_s64/index.html` (base: `galeria_s63`), dois temas, 375 e 1200 px, selo no cabeçalho real. Grupos: (a) quais estados e textos, incluindo os casos do quadro abaixo; (b) aparência: ícone, cores, borda; (c) “Pronto” sem arquivo anexado · verificar: lista “Antes de mostrar a galeria” de `docs/rules/regras-de-design.md` + verificador-visual · direto
3. [x] ⚠ dono Aprovação final do conjunto; registrar em adendo ao ADR 0003 (textos, tokens, ícones, recusados) · verificar: o adendo basta sem a galeria · direto

**Lote 1: código e testes (depende da 3; tarefas em ordem)**

4. [x] Criar `ui/components/tool_badge.py`: `BadgeState`, função pura `badge_state(...)` e `ToolBadge` com `control` e `show(state) -> bool` (`False` se nada mudou; lê `theme.palette` na hora; borda nova inteira) · verificar: teste parametrizado · direto
5. [x] Expor o que falta para distinguir — `ui/components/result_panel.py`: `save_failed` (zera em `_apply_state:152`, liga em `set_save_error:298` antes do `_refresh`) e gancho `on_update`, chamado no início de `_update_now`; `ui/components/tool_run.py`: `cancelling` (token cancelado e `busy.running`) · direto
6. [x] Ligar em `ui/components/tool_layout.py`: criar o selo antes do `ResultPanel`; `_sync_badge()` chamado por `result.on_update` (com `update()` só do selo, se mudou) e no início de `_refresh:294` · verificar: `plugin_page._fail` já chega aqui por `layout.refresh()`, sem mexer nele · direto
7. [x] Tokens novos aprovados em `ui/theme.py:14-88`, se houver · verificar: pares do selo ≥ 4,5:1 nos dois temas em `tests/test_theme.py` · direto
8. [x] Testes em `tests/test_tool_badge.py`: execução → sucesso, falha, cancelamento e aviso; gravação e falha ao gravar; nova entrada; troca de tema. Página quebrada: `assert_broken` em `tests/test_plugin_page_host.py:204` · verificar: `uv run pytest tests/test_tool_badge.py tests/test_plugin_page_host.py tests/test_theme.py` · direto

**Lote 2: conferência e fechamento**

9. [ ] Conferir no `--web` execução, cancelamento, falha e página quebrada, dois temas, 375 e 1200 px, em ferramenta nativa e plugin · verificador-visual
10. [ ] `docs/reference/ui.md` (Layout, tabela de cores, Estados), `CHANGELOG.md` e protocolo do `AGENTS.md` (itens 17 e 19 do roadmap; spec da S65) · verificar: validação completa · direto

### Casos que `badge_state` precisa cobrir (o texto é do dono)

| Origem | Caso |
|---|---|
| `blocked` (vence todos) | página do plugin com erro |
| `kind="running"` + `busy.reason` | `run`, `run` com `cancelling`, `save`, `pick` (espera a pasta do Drive) |
| `kind="ready"` | pronto para salvar; com `save_failed`, falha ao gravar |
| `success` · `cancelled` · `error` · `info` | gravado · cancelado · falha · aviso (ex.: sem aba marcada) |
| `idle` | sem arquivo; pronto para executar; `sheet_loading` |

## Aceite

- [ ] Galeria aprovada e registrada antes do código da tela
- [ ] O selo acompanha execução, sucesso, falha e cancelamento
- [ ] Página de plugin com erro não mostra “Pronto”
- [ ] lint, tipos, testes e docs verdes

## Orçamento de contexto (~350 linhas, ponto de partida)

`tool_layout.py:78-170,275-305`, `tool_run.py:104-150`, `result_panel.py:98-190,295-315`, `tool_busy.py`.

## Arquivos prováveis

`ui/components/{tool_badge,tool_layout,tool_run,result_panel}.py`, `ui/theme.py`, testes acima.

## Riscos

- `set_*` roda na thread: nunca mexer no selo ali; `_update_now` já está no loop.
- `set_running`/`set_saving` vêm antes de `busy.set`: `running` com `reason` vazio mantém o estado anterior, senão pisca.
- `result.kind="ready"` já existe durante `busy.reason="save"` com o diálogo aberto: ainda não está gravando.
- `sheet_loading` vira `False` sem `_refresh` ao limpar os arquivos (`tool_inputs.py:_start_sheet_load`): sincronizar ali se o dono quiser esse estado.
- Troca de tema mapeia por valor: token novo com hex único em cada paleta.
- Contraste sobre fundo já medido (escuro/claro): `RED` em `ERROR_BG` 4,57/5,33; `CYAN` em `INFO_BG` 9,44/5,05; `PURPLE` em `SELECTED_BG` 5,68/4,90. Não há fundo de aviso nem de andamento.
- Texto longo a 375 px espreme o título; a pergunta de plugin cobre o selo.

## Próximo depois desta

S65 — próximo item aberto do ciclo (conferir `docs/roadmap/main.md`).

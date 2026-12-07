# S37 — Aviso de leitura das abas que some e mostra progresso

> **Ciclo 0012:** item 6 de **Do ciclo, em ordem** (`docs/roadmap/main.md`).

## Objetivo

O aviso “Lendo as abas...” do painel de resultado some (ou vira o estado certo)
quando a leitura termina e mostra o andamento enquanto ela dura, em toda
ferramenta e plugin.

## Contexto

- `ui/components/tool_layout.py`: `_run` (l. ~489) chama
  `result.set_info("Lendo as abas...", "Aguarde ...")` se `_sheet_loading`;
  `_apply_sheet_names` (l. ~462) termina a leitura, mas não toca no resultado.
- Leitura: `_start_sheet_load` → `page.run_task(_load_sheet_names)` →
  `asyncio.to_thread(_read_sheet_names)`, um arquivo por vez (`list_sheets`).
- O botão Executar fica desabilitado durante a leitura (`_run_button.disabled`),
  mas o aviso foi visto num plugin: conferir por onde o clique passou (entradas
  rotuladas, `--web` com atraso, `_update_run_state` l. ~656 e ~1034).
- `ui/components/sheet_selector.py`: linha “Lendo as abas...” com spinner
  (`set_loading`); `ui/pages/merge.py:161` tem outro aviso, no cartão de opções.

## Decisão a tomar no início (questionário ao dono)

Quando a leitura termina depois do clique: (a) só limpar o aviso para
“Pronto para executar.” ou (b) executar sozinho o que foi pedido.

## Fora de escopo

- Ler as abas mais rápido ou mudar `core/` (`list_sheets`).
- O aviso do Mesclar no cartão de opções, salvo se a mesma correção o cobrir.

## Tarefas

1. Reproduzir: teste headless que deixa `_sheet_loading` ligado, chama `_run`
   e depois `_apply_sheet_names`; hoje o status fica “Lendo as abas...”.
2. Ao terminar a leitura, se o status for o aviso, aplicar a decisão (a/b);
   com falha de leitura, o erro do seletor continua valendo.
3. Progresso: “Lendo as abas (2 de 4)...” no resultado e no seletor, atualizado
   por arquivo (callback de `_read_sheet_names` via `page.run_task`/dispatcher,
   nunca da thread de trabalho direto).
4. Testes headless: aviso some/executa; progresso por arquivo; leitura
   cancelada por troca de arquivos não deixa aviso órfão.
5. `verificador-visual` no `--web` (`s28-plugins`, porta 8558; Verificar
   Vínculos com 4 arquivos fictícios de `artifacts/spike_s28/ficticias/`):
   aviso some no fim, progresso visível, console limpo.
6. `docs/reference/ui.md` (estados do resultado) e `CHANGELOG.md` (Fixed).

## Aceite

- [ ] Aviso não fica depois da leitura, em ferramenta nativa e em plugin.
- [ ] Andamento da leitura visível com vários arquivos.
- [ ] Testes novos; `ruff`/`pytest`/`check_docs` verdes.

## Orçamento de contexto (~280 linhas, ponto de partida)

`tool_layout.py` l. 320–500 e 640–670, 1025–1040; `sheet_selector.py` l. 1–130;
`tests/test_layout.py` (padrão de `ToolLayout` headless, l. 1–80).

## Arquivos prováveis

`src/xl_utils/ui/components/{tool_layout,sheet_selector}.py`,
`tests/test_layout.py`, `docs/reference/ui.md`, `CHANGELOG.md`.

## Riscos

- Flet não é thread-safe: o progresso tem de voltar ao loop da página.
- Leitura obsoleta (`list(self.state.files) != files`) não pode limpar o aviso
  de uma leitura nova.
- Opção (b) pode executar com seleção que o usuário ainda ia mudar.

## Próximo depois desta

S38 — Sidebar que recolhe em janela estreita (conferir `docs/roadmap/main.md`).

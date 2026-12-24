# S50 — Tema claro e ícone de status

**Porte:** M (confirmado na abertura)

**Design:** aplica o aprovado (paletas e troca ao vivo do ADR 0013; ícones já escolhidos em `result_panel.py`)

## Objetivo

O app abre e troca de tema sem cores misturadas, e o ícone do status do painel
de resultado muda junto com o estado.

## Fora de escopo

Os outros itens de tela e acabamento do backlog; mudança de paleta ou de layout;
release.

## Achados do planejamento (não refazer)

- Simulei `app.main` com uma `Session` do Flet e conexão falsa, uma sessão só, sem
  plugin instalado. Na abertura e na troca, nos dois sentidos, nenhuma cor da
  paleta errada na árvore nem nas mensagens, e o `theme_mode` enviado é o certo
  (Início, Recortar e Plugins; na árvore, todas as páginas).
- Logo `apply` × `restyle` não explica o defeito nesse cenário. Suspeitos:
  1. o cliente não repinta o que **herda** do tema. Em Plugins, título, nomes e
     botões não têm `color` (`pages/plugins.py:230`, `plugin_cards.py:129`); no
     Início, os títulos também não (`pages/home.py:42`). Não explica os cartões escuros,
     que têm cor explícita;
  2. duas abas no `--web`: `theme.palette` é global do processo e `mode` é de cada
     sessão (`app.py:35`); trocar numa muda o que a outra monta depois
     (`refresh_data` refaz os cartões de Plugins).

## Tarefas

**Lote 1: ícone (1–2), independente do lote 2**

1. [x] Gravar em `self._icon.icon` e tirar o `pyright: ignore` — `ui/components/result_status.py:61` · verificar: `uv run pyright` no fim do lote · direto
2. [x] Teste: `ResultPanel()` em espera → `set_running` → `set_success` → `set_error`; conferir `panel.header._icon.icon` e `.color` em cada um — `tests/test_result_panel_s41c.py` (fim) · verificar: falha sem a tarefa 1 · direto

**Lote 2: tema (3–6), nesta ordem**

3. [ ] Reproduzir antes de mexer, com **uma aba só** — servidor `s28-plugins` do `.claude/launch.json` (8558; o perfil já está em `light` e tem plugins) · roteiro: abrir → Início, Recortar, Plugins; trocar o tema com Plugins à vista → voltar ao Início; captura logo após a troca e 2 s depois; repetir abrindo em `dark` · verificador-visual
4. [ ] Se não reproduzir, repetir com **duas abas** em temas diferentes: trocar na A, abrir Plugins na B · anotar na spec qual suspeito se confirmou · verificador-visual
5. [ ] Corrigir conforme a causa — `app.py:35-47` e `change_theme` (`app.py:171`) · ⚠ conselheiro se a causa não for uma destas: direto
   - herança: dar `color=theme.palette.TEXT` aos textos sem cor das telas afetadas; botões: conferir se seguem o `ColorScheme` e só então pôr cor explícita, com os tokens que `build_theme` já usa;
   - duas abas: reaplicar a paleta da sessão (`theme.apply(mode)`) antes de montar ou refazer tela em `show`, `open_plugin` e `plugins_changed`;
   - só atraso da animação (some em 2 s): não mexer no código; registrar em `armadilhas.md`;
   - não reproduziu em nenhum caso: ficar com os testes da tarefa 6, sem correção no escuro, e avisar o dono.
6. [ ] Testes em `tests/test_theme.py`, com `_FakePage`: abrir em `light` e percorrer Início, ferramentas e Plugins; trocar e percorrer de novo · direto
   - andar por todos os campos de cor (`theme._COLOR_FIELDS`), não só `content`/`controls`: `_find` não vê borda nem estilo;
   - nenhuma cor da outra paleta e ao menos uma da atual em cada página;
   - instalar antes um plugin com `plugin_helpers.installed_plugin(plugins_root(), ...)`, senão a lista sai vazia;
   - esses testes já passam hoje: somar um que **falhe** sem a correção da tarefa 5.

**Lote 3: fechamento (7–8)**

7. [ ] `CHANGELOG.md`: criar “Não lançado” acima da v0.6.1, em `Fixed`; tema só entra se foi corrigido · direto
8. [ ] Conferir na tela o roteiro da tarefa 3 e o ícone nos estados executando, pronto e erro (arquivo fictício via `picks.txt` do spike) · verificador-visual; depois `verificador` e o protocolo do `AGENTS.md`

## Aceite

- [ ] tema claro salvo abre legível em Início, ferramentas e Plugins
- [ ] troca de tema repinta a página Plugins
- [ ] ícone do status muda entre os estados, com teste
- [ ] lint, tipos, testes e docs verdes

## Orçamento de contexto (~500 linhas, ponto de partida)

`app.py:33-195`, `ui/theme.py:176-320`, `result_status.py`, `tests/test_theme.py:190-270`.

## Arquivos prováveis

Os das tarefas; `ui/pages/{home,plugins}.py` e `ui/components/plugin_cards.py` só se a causa for herança.

## Riscos

- Defeito intermitente: não declarar corrigido sem tê-lo visto antes da correção.
- A troca grava o tema em `artifacts/spike_s28/profile`: devolver a `light` no fim.

## Próximo depois desta

S51 — estrutura do repositório × padrão das skills (`S51-padrao-das-skills.md`).

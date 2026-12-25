# S63 — Atualizar plugin instalado mas ilegível

**Porte:** M

**Design:** precisa de galeria (a janela “Não dá para atualizar” vira confirmação; o código da tela espera o dono)

## Objetivo

Instalar o pacote novo por cima de um plugin ilegível (ex.: feito para a API 1)
sem apagar a pasta à mão (item 15 do ciclo 0014).

## Fora de escopo

Os outros itens do ciclo, tela de cópias salvas da `data/`, a CLI, `scan_installed`
e a publicação da 0.7.0.

## O que já se sabe

- Só a tela recusa: `_show_blocked` (`ui/pages/plugins.py:419`). `install_package(replace=True)`
  não lê o manifesto antigo e já leva a `data/`; falta teste com pasta ilegível.
- A recusa atual está em `tests/test_plugins_ui.py:1007` e `:1026`.
- Pasta que é link ou junction segue recusada (`entry_unsafe`, `install.py:148`).

## Tarefas

**Lote 1 (independe do dono): 1**

1. [x] Provar a troca no disco — `tests/test_plugin_install.py`, junto de `test_update_keeps_data` (`:322`): API 1, TOML quebrado e sem `plugin.toml`, com `replace=True`, mantêm `data/`; falha em `_promote` devolve a pasta ilegível inteira. Se falhar, corrigir `install.py`/`swap.py` · verificar: `uv run pytest tests/test_plugin_install.py` · direto

**Galeria (fora do Git): 2–3**

2. [x] Montar `artifacts/galeria_s63/index.html`, no molde de `galeria_s62/index.html`; seguir “Galeria de escolhas” e “Antes de mostrar” de `docs/rules/regras-de-design.md`. Dados fictícios, dois temas, 375 e 1200 px, com e sem `data/`. Grupos:
   a) o que a janela mostra (título, texto, botão; com ou sem o motivo do erro e a comparação “Instalada × Do pacote”; a versão antiga pode ser desconhecida);
   b) o que acontece com a `data/`: manter; manter e salvar cópia antes, sozinho; ou a pessoa escolhe na janela;
   c) por onde começa: só “Instalar plugin” ou também um botão no cartão com erro;
   d) mensagens de sucesso (com o lugar da cópia, se houver) e de falha · verificar: `verificador-visual` · direto
3. [x] ⚠ dono: escolher e aprovar o conjunto. Se mudar as tarefas 4–6, chamar o `planejador` (`replanejar`)

**Escolhido na galeria (conjunto aprovado pelo dono):** janela com o motivo do erro (e a versão instalada, quando o `install.json` a tiver); “Substituir o plugin com erro?” / “Substituir”, com aviso se o pacote for mais antigo; `data/` só mantida (sem cópia: a tarefa 6 cai); começa só por “Instalar plugin”; cartão com erro diz “Para trocar, use “Instalar plugin” com o pacote novo.” e mantém “Salve os dados antes de remover.”; sucesso “X 2.0.0 instalado no lugar da versão com erro. Os dados foram mantidos.” (a 2ª frase só com dados); falha como hoje.

**Lote 2 (depois da 3, em ordem): 4–7**

4. [x] Criar o diálogo aprovado — `ui/components/plugin_cards.py`, ao lado de `blocked_dialog` (`:433`), que fica só para link/junction (`_removable(path)` falso) · direto
5. [x] Ligar na página — `ui/pages/plugins.py`: `_confirm` (`:371`) oferece a troca e chama `_install_async` com `replace=True`; reusar a trava `_busy` do clique. `_install_async` (`:467`) recebe `info` (opcional: `tests/test_plugins_ui.py:688` chama sem) no lugar de `plugin_id`, para `_after_duplicate` (`:493`) abrir a mesma confirmação, nunca trocar sozinho · direto
6. [x] Caiu (sem cópia). Era: se a cópia for aprovada: `save_data` (`backups.py:38`) na mesma thread, logo antes de `_install_files`, com `root=self._backups_root` e só se `has_data`; falha na cópia cancela a troca. `_after_change` (`:184`) limpa `_saves`: gravar o aviso depois dela e redesenhar · direto
7. [x] Testes em `tests/test_plugins_ui.py`: trocar as expectativas de `:1007` e `:1026`; cobrir confirmar com e sem dados, cancelar (nada muda), falha da troca, falha da cópia, link recusado, clique duplo · verificar: `uv run pytest tests/test_plugins_ui.py tests/test_plugin_page_host.py` · direto

**Lote 3 (docs e conferência): 8–9**

8. [ ] Docs — adendo S63 no ADR 0042 (valores aprovados, recusados; revê “Instalar sobre um com erro”); `docs/plugins/pacote.md:133`, `docs/plugins/empacotar-testar.md:80`, `docs/ajuda.html:364`; `CHANGELOG.md` · verificar: `uv run python scripts/check_docs.py` · direto
9. [ ] Conferir no `--web` com pacote e pasta API 1 reais em perfil isolado (molde: `artifacts/spike_s48/montar.py`): troca, `data/` intacta, plugin abre; dois temas, 375 e 1200 px · `verificador-visual`

Validação completa pelo `verificador` antes do commit de cada lote.

## Aceite

- [ ] Design aprovado pelo dono e registrado no ADR 0042
- [ ] Plugin ilegível é atualizado pela tela, sem perder a `data/` sem aviso
- [ ] Cancelar ou falhar deixa a pasta antiga como estava
- [ ] lint, tipos, testes e docs verdes

## Orçamento de contexto (~350 linhas, ponto de partida)

`ui/pages/plugins.py:371-500`, `ui/components/plugin_cards.py:336-465`, `shared/plugins/backups.py`.

## Arquivos prováveis

Os citados nas tarefas; `shared/plugins/{install,swap}.py` só se a tarefa 1 falhar.

## Riscos

- Pasta com nome diferente do `id`: vale o nome da pasta, como em `uninstall_plugin`. Pasta de outro nome não é tocada; o pacote instala ao lado.
- `data/` antiga pode não servir ao plugin novo: o app não converte; a galeria mostra isso no texto.

## Próximo depois desta

S64 — próximo item aberto do ciclo (conferir `docs/roadmap/main.md`).

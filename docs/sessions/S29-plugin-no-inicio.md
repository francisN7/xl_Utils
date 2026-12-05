# S29 — Plugin instalado como cartão no Início

> **Ciclo 0011:** item 2 de **Do ciclo, em ordem** (`docs/roadmap/main.md`).

## Objetivo

Cada plugin válido instalado vira um cartão no Início, igual aos das
ferramentas nativas, que abre a ferramenta do plugin direto; instalar e remover
atualizam os cartões sem reiniciar o app.

## Contexto

- `ui/pages/home.py` monta os cartões uma vez, a partir do `TOOLS` fixo de
  `ui/pages/registry.py`; `app.py` cria `home = build_home(open_tool)` uma vez.
- `ui/pages/plugins.py` (`PluginsPage`) lista, instala, remove e abre
  (`_open` → `build_plugin_page`, com `on_back`).
- O cartão sai do manifesto (`InstalledPlugin.manifest`: nome e descrição),
  sem importar o código do plugin na abertura (ADR 0024).
- A área “Plugins” continua só no rodapé da sidebar; o cartão é do plugin.

## Fora de escopo

- Plugin como item próprio na sidebar.
- Corte de texto nos cartões (S31) e nos rótulos das opções (backlog).
- Mudar a API dos plugins (a 2.1 fechou na S28a).

## A decidir na sessão (questionário)

- Ícone do cartão do plugin (fixo `EXTENSION` ou algo do manifesto, que hoje não
  tem campo).
- Ao abrir pelo cartão: a sidebar marca **Plugins** e o “← Plugins” volta para a
  lista, ou o cartão abre uma página própria do plugin.
- Plugin inválido: sem cartão (só na área Plugins) ou cartão com aviso.
- Entra junto o item do backlog “Plugins na sidebar não volta para a lista”
  (mesma navegação)?

## Tarefas

1. Questionário; ADR se a navegação mudar.
2. `home.py`: cartões nativos + cartões de plugin, reconstruíveis.
3. `app.py`/`plugins.py`: avisar o Início ao instalar/remover; abrir o plugin
   pelo cartão.
4. Testes de UI headless (cartão aparece, some e abre sem importar o código).
5. Docs: `reference/ui.md`, `docs/ajuda.html#plugins`, `CHANGELOG.md`.
6. Conferir no `--web` com `artifacts/spike_s28/web.py` (perfil isolado).

## Aceite

- [ ] Plugin instalado aparece como cartão no Início sem reiniciar.
- [ ] Remover tira o cartão.
- [ ] Clicar no cartão abre a ferramenta do plugin; o código só carrega ao executar.
- [ ] Cartões nativos sem mudança.
- [ ] `ruff`/`pytest`/`check_docs` verdes.

## Orçamento de contexto (~250 linhas, ponto de partida)

`home.py` (124), `app.py` (30–110), `plugins.py` por `grep` (`_open`,
`_install_async`, `_remove_async`, `back`) e `registry.py` (1–60).

## Riscos

- O Início é restilizado na troca de tema (`theme.restyle(home, …)`): cartão
  novo também precisa trocar.
- Página de plugin em cache em `app.pages` e em `PluginsPage`: abrir pelos dois
  caminhos não pode criar duas páginas com estado diferente.

## Próximo depois desta

S30 — salvar com nome trocado sem arquivo vazio nem `_001`.

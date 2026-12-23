# S48 — Página Plugins e salvar a `data/`

**Porte:** G (dividida em 2026-12-23: a tela de cópias salvas fica para depois da S49)
**Design:** precisa de galeria (rodada 1 respondida; falta a rodada 2)

## Objetivo

A página Plugins mostra a versão da API e um botão para o guia do autor, salva a
`data/` de qualquer plugin na pasta do app, e instalar por cima de um plugin
estragado explica o erro e oferece salvar a `data/`, sem código cru.

## Fora de escopo

Tela de cópias salvas, o botão que a abre, restaurar e apagar cópia (backlog, depois da S49);
atualizar por cima do estragado; release (S49); contrato de plugins; itens do
ciclo 0014 (o cabeçalho estreito não pode piorar); os demais códigos crus.

## Decidido pelo dono (não reabrir)
Linha **abaixo do texto do cabeçalho**; “API de plugins 2.3”; aviso F1 (diz o que
houve e mostra o endereço sem `https://`); nada clicável com cara de hiperlink
(`AGENTS.md`); salvar `data/` serve a **todo** plugin, vai para a pasta do app,
mostra o caminho e volta à lista sem apagar nada.

## Tarefas
**Lote 1 — galeria (fora do Git, sem commit)**
1. [x] Referências de versão + link; 2. [x] galeria, rodada 1 (`index.html`)
3. [ ] Montar a rodada 2 — `artifacts/galeria_s48/rodada2.html` (copiar
   `index.html`, que fica guardado; porta 8572; Dracula/Alucard; 1280, 800,
   600×700) · verificar: lista “Antes de mostrar a galeria” e
   `verificador-visual` · `direto`. O já escolhido entra fixo. Grupos:
   - guia: forma (botão, chip, cartão), texto e ícone;
   - salvar `data/` no cartão: lugar, texto e ícone; plugin sem dados
     (desativado ou ausente); andamento, sucesso com caminho e falha;
   - instalar sobre estragado: aviso na página ou diálogo; texto “não dá para
     atualizar por causa do erro” + botão; caso sem dados;
   - cartão estragado: com ou sem “Remover” (hoje só tem “Pasta”) e o seu texto.
4. [ ] ⚠ dono: aprovação final do conjunto, na conversa · `direto`

**Lote 2 — salvar no disco (não depende da galeria)**
5. [ ] Criar `shared/plugins/backups.py` (sem Flet) · verificar:
   `tests/test_plugin_backups.py` · `direto`
   - `backups_root()` = `app_dir() / "backups"`; `has_data(plugin_dir)`: `data/`
     real (não link) com algum arquivo; a instalação cria `data/` vazia;
   - `save_data(plugin_dir, *, name="", version="", root=None) -> Path`: grava
     `<pasta do plugin>-<AAAAMMDD-HHMMSS>/` com `data/` e `backup.json` (`id`,
     `name`, `version`, `saved_at`), que a tela de cópias vai ler; nome repetido ganha `-2`;
   - copia para `.tmp-<uuid>` na mesma raiz e só então `os.replace`; falha apaga
     o temporário e levanta `InstallError`; `symlinks=True`, como `swap.py:36`;
   - espaço: `data_size` (`swap.py:86`) e `_ensure_space` (`install.py:368`),
     que passa a `ensure_space`; pasta de plugin que é link é recusada.
   Testar: cópia fiel, falha no meio, sem dados, duas no mesmo segundo,
   `plugin.toml` quebrado, cópia sobrevive ao remover.

**Lote 3 — tela (depois da 4 e da 5; 6→7 e 8→9 em ordem)**
6. [ ] Criar `PLUGIN_GUIDE_URL = f"{REPO_URL}/blob/main/docs/plugins/README.md"` —
   `shared/about.py:16` · verificar: teste de que o arquivo existe
   (modelo: `tests/test_about.py`, `test_help_page_exists_in_the_site`) · `direto`
7. [ ] Mostrar versão e guia — `ui/pages/plugins.py:202`, controle em
   `plugin_cards.py`; `api_label(API_VERSION, API_MINOR)`, sem “2.3” fixo nem no
   teste; `opener=open_url` no `__init__`, como `AboutDialog`; `False` → F1 ·
   verificar: testes do clique e da falha em `tests/test_plugins_ui.py` · `direto`
8. [ ] Pôr salvar nos cartões válido e estragado — `plugin_cards.py`, fluxo
   `_save_data_async` em `plugins.py` com `to_thread` e `backups_root` no
   `__init__` · verificar: testes · `direto`. Em uso → `_refuse_in_use`; durante
   a cópia, `_set_busy` + `_start_swap`/`_end_swap`: sem isso a barra lateral
   abre o plugin e ele grava no meio.
   “Remover” no estragado só se aprovado; `uninstall_plugin` exige id válido.
9. [ ] Avisar no instalar sobre estragado — `_confirm` (`plugins.py:312`): id em
   `scan.invalid` (`path.name`) → aviso aprovado **antes** do diálogo de instalar;
   mesmo aviso no ramo `plugin_duplicate` de `_install_async` (após `read()`) ·
   verificar: teste com `_DialogPage`, sem código cru e pasta intacta · `direto`

**Lote 4 — conferência e docs (depois do 3)**
10. [ ] Conferir tudo no `--web` — copiar `artifacts/spike_s45d/` para `spike_s48/`
    (porta 8573), quebrar o `plugin.toml` de `teste.revisao` e apontar `picks.txt`
    para o `novo.tar.xz` da cópia · verificar: igual ao aprovado · `verificador-visual`
11. [ ] Registrar design e formato da cópia em adendo da ADR 0042; atualizar
    `ui.md` (Plugins), `architecture.md` (módulo novo), `pacote.md`
    (Desinstalação), `ajuda.html`, `CHANGELOG.md` · verificar: check de docs · `direto`

Commits: lotes 2, 3 e 4, cada um após o `verificador`; o 4 leva o fechamento.

## Aceite

- [ ] versão vem do código; guia abre e avisa se falhar, com teste
- [ ] `data/` salva de plugin bom e estragado, original intacto, com teste
- [ ] instalar sobre estragado explica e oferece salvar; tudo igual ao aprovado

Próxima: S49 — lançamento. A tela de cópias salvas (ver, restaurar, apagar) fica no
backlog, para depois dela.

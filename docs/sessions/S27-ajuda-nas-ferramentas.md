# S27 — Ajuda ( i ) em cada ferramenta

> **Ciclo 0010:** quarta sessão, depois do Sobre (S26). Item 3 do backlog do
> ciclo e último do ciclo.

## Objetivo

Cada ferramenta nativa tem um botão ( i ) que abre uma página local explicando
o uso (a tela) e a lógica aplicada, nos temas Dracula e Alucard do app.

## Fora de escopo

- Ajuda para plugins (o manifesto não tem campo de ajuda; vira item de backlog
  se o dono quiser).
- Mudar a lógica das ferramentas ou o Sobre (S26).
- Tutorial interativo dentro do Flet.

## Tarefas

1. Galeria antes de codar (regras de design): lugar do ( i ) no cabeçalho da
   ferramenta, forma da página (uma por ferramenta ou uma com âncoras) e
   **pergunta sobre movimento constante** (o backlog pede "animação de cara
   tecnológica"; oferecer também a opção sem efeito e respeitar
   `prefers-reduced-motion`).
2. Decidir como abrir: HTML empacotado aberto no navegador padrão
   (`shared/system.open_url` com `file://` ou um servidor efêmero em
   `127.0.0.1`, como o `drive_web_pick.py`), funcionando no desktop, no
   `--web` e no executável (`sys._MEIPASS`). Registrar em ADR se for estrutural.
3. Conteúdo das quatro: Tratamento de Texto, Extrair CNJs, Recortar e Mesclar,
   com a lógica tirada das referências em `docs/reference/` (sem duplicar
   texto à mão, se der para gerar).
4. O tema da página acompanha o do app (escuro ou claro na hora de abrir).
5. Testes headless (botão presente nas quatro, URL certa, arquivo empacotado
   existe) e build conferindo que as páginas entram no bundle.
6. Atualizar `docs/reference/ui.md`, a arquitetura ou o code tour e o CHANGELOG.

## Aceite

- [ ] ( i ) nas quatro ferramentas abre a página certa no desktop e no `--web`.
- [ ] Página nos dois temas, legível em 125% e em tela estreita.
- [ ] Movimento conforme o que o dono aprovou, e nenhum com reduced motion.
- [ ] `ruff`, `pytest` e `uv run python scripts/check_docs.py` verdes.

## Orçamento de contexto (~120 linhas, ponto de partida)

`docs/reference/ui.md` → **Layout** e **Componentes**,
`ui/components/tool_layout.py` (cabeçalho; arquivo grande, leia por `grep`),
`shared/drive_web_pick.py` (padrão de página local) e
`docs/rules/regras-de-design.md`. A S26 coube no orçamento mais `sidebar.py`,
`account_settings.py` (padrão de diálogo) e `shared/system.py`.

## Arquivos prováveis

- `src/xl_utils/ui/components/tool_layout.py`, `ui/pages/*.py`
- um módulo novo de ajuda em `shared/` ou `ui/` e as páginas em `assets/` ou no pacote
- `scripts/build_{linux.sh,windows.ps1}` se as páginas forem fora do pacote

## Riscos

- Sessão grande: se a galeria e as quatro páginas não couberem, dividir em
  S27a (galeria + mecanismo + uma ferramenta) e S27b (as outras três), com OK
  do dono.
- `file://` pode abrir diferente entre navegadores; no `--web` o servidor é a
  mesma máquina.
- Cabeçalho reserva `theme.TOP_MENU_RESERVE` à direita: o ( i ) não pode invadir.
- `assets/` fica fora do wheel (CURRENT → Armadilhas).

## Próximo depois desta

Fechar o ciclo 0010 (`main.md` vira `docs/roadmap/0010-*.md`); o dono escolhe
os itens do ciclo 0011.

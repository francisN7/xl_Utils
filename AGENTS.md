# AGENTS.md — xl_Utils

Aplicativo desktop em Flet que reúne cinco utilitários de planilha:
texto (remove emojis), extração de CNJ, recorte, mesclagem e PDF/imagem → XLSX; ferramentas específicas entram como plugins (`xl_U-Plugins`).

**Stack:** Python 3.15 · uv · Flet 1.x · pandas 3.x · pytest · ruff

## Protocolo de contexto

1. Abertura: este arquivo, `docs/state/CURRENT.md` e a spec da sessão em
   `docs/sessions/`. É ponto de partida, não teto: se não bastar, leia o
   necessário e diga o que leu além; nunca troque leitura por suposição.
2. Outro assunto: ache a **seção** em `docs/README.md` e comece por ela, com
   `grep`/`glob` e leituras parciais. Docs 👤 só quando a tarefa pedir.
3. No fim da sessão, obrigatoriamente:
   - rodar `uv run ruff check src tests`, `uv run pyright`, `uv run pytest` e docs;
   - atualizar `CURRENT.md`; no roadmap, preencher entrega e aceite da sessão
     e tirar a spec (`git rm`); `CHANGELOG.md` só mudança visível (`Unreleased`);
   - no fechamento do ciclo, virar `main.md` em `docs/roadmap/NNNN-titulo.md`;
   - criar/atualizar um ADR se a decisão for relevante;
   - escrever a spec da próxima sessão;
   - commitar com `SNN: resumo curto`, sem push.
4. Se o contexto encher no meio, salve o estado em `CURRENT.md` e recomece.
5. Revisão profunda de todos os `.md` é a skill `docs-review`: só sob pedido
   explícito, nunca no fim da sessão.

## Entrega final

Toda resposta que conclui trabalho termina com uma linha de estado:

- **Sessão fechada** — protocolo do item 3 aplicado; não peça encerramento.
- **Sessão aberta** — a entrega não rodou o protocolo; peça “encerrar sessão”.
- **Sem sessão** — trabalho fora de uma sessão do roadmap.

Nunca esconder validação vermelha atrás do selo.

Estado: `docs/state/CURRENT.md` · futuro: `docs/roadmap/main.md` · decisões:
`docs/adr/` · passado: `docs/roadmap/NNNN-*.md` · código:
`docs/guide/code-tour.md`. Skills: `session-start`, `project-context-init`,
`docs-review` (sob pedido).

## Estrutura

```text
src/xl_utils/
  app.py            shell Flet e navegação
  plugin_cli.py     CLI de autoria de plugins (`xl-utils-plugin`)
  core/             regras puras: io, mime, paths, text, save, ocr, pdf, table/, tools/, plugins/
  controllers/      ponte entre UI e core
  ui/pages/         Início, uma página por ferramenta e Plugins
  ui/components/    entrada, resultado, prévia, layout e menu do Drive
  ui/               theme (Dracula/Alucard), state, drive e assets
  configs/ ocr_data/  drive_client.json modelo (padrão, não estado); dados do OCR
  shared/           log, progresso, preferências, contas, Drive e plugins/
tests/              testes do core e da UI (headless); CI e release em .github/
scripts/            check de docs, builds, CLI de plugin, fixture e ícones
assets/ installer/ packaging/   ícone, Inno Setup (Windows) e AppImage (Linux)
docs/               mapa, estado, sessions, roadmap, guide, reference, plugins, rules, adr
```

## Convenções

- Identificadores em inglês; comentários, docstrings, UI e docs em PT-BR.
- `core/` não importa Flet, não abre diálogo nem imprime; a página coleta,
  chama o controller e exibe, e a regra fica em função pura.
- Antes de mudar código ou design, leia `docs/rules/`. O projeto vence;
  cópias só via `sincronizar-regras`.
- Nada clicável com cara de hiperlink puro (teste de HTML): use botão, chip ou cartão.
- Decisão em aberto vira questionário; não espalhar perguntas no texto.
- Toda ferramenta lê pelo pipeline do `all_str` (texto + emojis), antes da
  regra específica; quebras de linha são preservadas.
- Nunca renomear o arquivo original do usuário; detectar o tipo real e ler.
- Arquivos gerados não são editados à mão: `uv.lock`, `output/`, `dist/`.
- Commits pequenos: um por sessão; em sessão grande, um por lote, com `SNN:`.

## Comandos

| Ação | Comando |
|---|---|
| dev | `uv run xl-utils` (`--web`: mesma UI no navegador, porta 8550) |
| lint · tipos | `uv run ruff check src tests` · `uv run pyright` (básico, só `src/`) |
| format | `uv run ruff format src tests` |
| test | `uv run pytest` |
| docs | `uv run python scripts/check_docs.py` |
| sync / dependência | `uv sync` · `uv add <pacote>` |

## Definition of Done

- [ ] lint, tipos, testes e docs verdes
- [ ] ferramenta funciona com arquivo real
- [ ] docs afetados atualizados
- [ ] `CURRENT.md` e roadmap atualizados; `CHANGELOG.md` se houve mudança visível
- [ ] commit local feito (push fica com o dono)

## Segurança (repo público)

- Nunca commitar `.env`, credenciais, chaves, backups ou dados reais.
- Configuração pública em `configs/`; segredos em `%LOCALAPPDATA%/xl_utils/`
  (Linux: `~/.xl_utils/` e o token no chaveiro).
- Planilhas de teste usam dados fictícios; `output/` e artefatos ficam fora do Git.

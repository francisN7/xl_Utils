# S51a — Repositório e skills de sessão no padrão

**Porte:** M (fragmento 1 de 3 da S51, que virou G com a portabilidade)

**Design:** sem interface

## Objetivo

A estrutura do repositório bate com o padrão das skills de sessão, e as skills
seguem os próprios protocolos, com texto e check que servem a qualquer linguagem.

## Divisão da S51 (pedido do dono: fluxo e agentes em qualquer projeto e linguagem)

- **S51a** (esta): documentos do repositório, conflitos K1–K5 das skills, check do backlog.
- **S51b — motor** (`~/Apps/Rules/hooks/`): validação e commit em qualquer linguagem. Achados 1–4 e 6, mais o que libera ou acopla demais.
- **S51c — agentes e skills**: `verificador`, `verificador-visual`, `revisor-de-docs`, projeto sem Git, check de docs em outras stacks. Achados 5 e 7–11.

## Fora de escopo

S51b e S51c; revisão profunda dos `.md` (`docs-review`, só sob pedido); código do app; release.

## Tarefas

`AS` = `~/Apps/Codes/agent-skills`. Lotes 1 e 2 são independentes; nada é editado antes da 3.

**Lote 0 — levantar (sem commit)**

1. [x] Comparar os documentos de estrutura com os modelos (B01–B26)
2. [x] Fechar a lista de conflitos entre as três skills (K1–K5)
3. [x] Decisão do dono: divisão aprovada; K1–K5 aprovados; B01–B26 todas, menos o passado — só presente e futuro

**Lote 1 — repositório (um commit `S51a:`)**

4. [ ] Registrar a divisão — `git mv` desta spec para `S51a-padrao-das-skills.md`; em `docs/roadmap/main.md:18`, a linha S51 vira S51a, S51b e S51c; ajustar o link em `docs/README.md:54` e `docs/state/CURRENT.md:8,20` · verificar: `grep -rn "S51-padrao" docs` vazio · direto
5. [ ] Aplicar B01, B03–B13, B18, B19, B21–B26 (B09: “erros de tela e acabamento”; B18: ordem do backlog). Fora, por serem passado: B02, B14, B15, B16, entregas já escritas (B20) e “Alternativas” em ADRs antigos. B17 não se corrige aqui: item em “Sem ordem definida” para rodar o doctor de docs (`docs-review`) depois · verificar: `git diff --stat` sem ciclo fechado nem ADR (só o índice) · direto
6. [ ] Fazer o check exigir `## Backlog`, `### Do ciclo, em ordem` e `### Sem ordem definida` em `docs/roadmap/main.md` — `scripts/check_docs.py`, função nova chamada em `main()` junto de `check_module_coverage` (linha 178); citar no docstring · verificar: numa cópia em pasta temporária sem um dos títulos falha; no repositório passa · direto
7. [ ] Validar o lote — ruff, pyright, pytest e check de docs · `verificador`

**Lote 2 — skills (um commit em `AS`, só com OK do texto)**

8. [ ] ⚠ dono: mostrar o texto exato de K1–K5 e, com OK, aplicar · verificar: `git -C AS diff` só soma o aprovado às 3 pendências · direto
   - **K1** `session-start/references/encerramento.md`, passo 8: o `main.md` novo sai do modelo, com os dois títulos; parte vazia mantém o título e diz “Nenhum item”.
   - **K2** mesmo arquivo, passo 4: sem sessão pendente e sem item aberto em “Do ciclo”, feche o ciclo (passo 8), o dono escolhe os itens e só então nasce a próxima spec.
   - **K3** `session-start/SKILL.md:45`: “no passo 7” → “no passo 8”.
   - **K4** selo “Sem sessão” em `project-context-init/SKILL.md:122`, `project-context-init/references/AGENTS.template.md:27` e `session-start/SKILL.md:83`: trabalho fora de uma sessão do roadmap, mesmo que crie ou corrija `CURRENT` e roadmap.
   - **K5** `project-context-init/scripts/check_docs.py` **e** `check-docs.mjs`: a regra da tarefa 6 nos dois; sem `docs/roadmap/main.md`, não acusa.
9. [ ] Conferir K5 nos dois scripts, em pasta temporária: completo passa; sem um título falha; sem `main.md` não acusa essa regra · direto
10. [ ] Commitar em `AS` tudo junto (K1–K5 e as 3 pendências já revisadas), sem push · verificar: `git -C AS status` limpo · direto
11. [ ] Rodar `AS/pack.sh` e avisar o dono para reenviar as skills em claude.ai → Skills; no encerramento, ajustar esse pendente no `CURRENT.md` · direto

## Aceite

- [ ] diferenças B e K aprovadas corrigidas; item do doctor de docs no backlog
- [ ] a causa da perda do backlog tratada no texto (K1) e nos três checks
- [ ] nada em `AS` mudou sem OK; `~/Apps/Rules` intocado
- [ ] S51b e S51c na tabela do roadmap; spec da S51b escrita no encerramento
- [ ] validação verde

## Orçamento de contexto (~600 linhas, ponto de partida)

Esta spec, a tabela B/K da conversa e as linhas citadas.

## Arquivos prováveis

`docs/`, `AGENTS.md`, `scripts/check_docs.py`; em `AS`, `session-start/` e `project-context-init/`.

## Riscos

- `AGENTS.md` está em 100 de 100 linhas: linha nova exige tirar outra.
- A tabela B01–B26 só existe na conversa: aplicar antes de o contexto encher.
- Para a S51b: `~/Apps/Rules` tem `guia-de-atualizacao.md` e `regras-de-design.md` do dono sem commit; não misturar no commit nem levar no sync sem OK.

## Próximo depois desta

S51b. Base (`HOOK` = `~/Apps/Rules/hooks/subagentes.py`):

- `classify_validation` (HOOK:322) só conhece Python, JS e `make`: em Rust, Go, Java, C# ou PHP a execução do `verificador` não conta e o commit de código fica negado. Rumo: ler os comandos que o projeto declara, com a lista embutida de reserva; sem nenhum, avisar em vez de travar.
- `is_report` (HOOK:970) aceita qualquer `RESULTADO:`, até `vermelho`: exigir verde, com teste.
- Sem `python3` o hook sai 0 calado (`HOOK_CMD` em `sync_rules.py`); `npm run lint -- --fix` é negado; `xl-utils-plugin` (HOOK:362) e `check_architecture.py` (HOOK:80) são de projeto.
- Conferir na abertura: achado 6 e validações falsas (`pytest --collect-only`, `--version`).

Base da S51c, a conferir na abertura dela:

- `verificador-visual` exige URL: app nativo, mobile ou TUI fica sem caminho. `revisor-de-docs`: a guarda de ler vários `.md` barra também `Explore` e `planejador`.
- `verificador.md:13` e `revisor-de-docs.md:27` só citam manifestos de Python, JS e `Makefile`; `project-context-init` (passo 4) não cobre outras stacks; os checks não pulam `target/`, `vendor/`, `bin/`, `obj/`, `.gradle/`.
- Projeto sem Git: `session-start`, encerramento e `revisor-de-codigo` não fecham o fluxo.

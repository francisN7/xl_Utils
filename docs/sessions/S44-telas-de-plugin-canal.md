# S44 — Telas de plugin: galeria, canal e atualização

**Design:** precisa de galeria (três telas e o diálogo de atualizar; o código de tela espera a aprovação do dono)

## Objetivo

O plugin pergunta no meio do `run` e recebe a resposta (testável sem tela), e
instalar de novo o mesmo `id` atualiza sem apagar `data/`.

## Fora de escopo

Desenhar as telas no app (S45: formulário e revisão; S46: grupos), plugin de
exemplo completo, docs do xl_U-Plugins (S47), release (S48).

## Tarefas

Lote 1 — galeria (`S44: galeria`): formulário, tabela de revisão (5 mil linhas,
busca, filtro, ação em lote, paginação), confirmação de grupos e diálogo de
atualizar plugin. Temas Dracula e Alucard, dados fictícios. Não depende dos
lotes 2 e 3; a aprovação pode ficar para a abertura da S45.

Lote 2 — canal (`S44: canal`):

1. `core/plugins/screens.py`: telas e respostas como dataclasses congeladas
   (formulário, revisão em tabela, grupos), com validação; sem Flet.
2. `shared/plugins/ui_bridge.py`: `ask(tela)` bloqueia a thread do `run` até o
   host responder; `CancelToken` e tela fechada soltam a espera com exceção
   própria; host sem tela falha na hora com mensagem clara.
3. `PluginRequest.ui` e modo de teste com respostas fornecidas, em ordem.
4. API 2.3 (`API_MINOR`), `controllers/plugins.py` ligando a ponte.

Lote 3 — atualizar (`S44: atualizar`): em `shared/plugins/install.py`, substituir
o mesmo `id` preservando `data/`, atômico (falha no meio mantém a versão
antiga). Sem confirmação explícita continua `plugin_duplicate`. O botão e o
diálogo entram depois da galeria aprovada (S45).

Fecho: ADR 0042 (telas declarativas e atualização; complementa a 0023) e
`docs/plugins/` (`api.md`, `ui-e-opcoes.md`, `versionamento.md`, `pacote.md`).

## Aceite

- [ ] galeria publicada, sem nada marcado, com o que não foi testado dito
- [ ] teste: três perguntas em sequência em outra thread recebem as respostas
- [ ] teste: cancelar e fechar soltam a espera; nenhuma thread fica presa
- [ ] teste: atualizar mantém `data/`; falha simulada mantém a versão antiga
- [ ] nenhum valor de célula vai para o log
- [ ] plugins 2, 2.1 e 2.2 seguem carregando

## Orçamento de contexto (~900 linhas, ponto de partida)

`docs/roadmap/main.md` (“Telas extras para plugins”), ADRs 0023, 0028 e 0035,
`shared/plugins/api.py`, `controllers/plugins.py`,
`ui/components/tool_run.py`, `shared/plugins/install.py` (instalar),
`core/plugins/api_version.py`, `ui/components/preview_table.py` (para a galeria).

## Arquivos prováveis

Os acima, `tests/` de plugins e `docs/reference/architecture.md` (o check de
docs exige citar todo módulo novo).

## Riscos

- Thread presa: a espera precisa acordar por cancelamento, não só por resposta;
  testar com tempo limite.
- Contrato desenhado antes da tela: se a galeria mudar o que a tela devolve,
  ajustar as dataclasses antes da S45 (não há release até a S48).
- Windows: `data/` com arquivo aberto ao trocar de versão (só o CI confere).

## Próximo depois desta

S45 — formulário e tabela de revisão no app.

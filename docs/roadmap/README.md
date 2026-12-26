# Roadmap

Estado: `[ ]` pendente · `[~]` em andamento · `[x]` concluída.

## Como funciona

- **Ciclo** agrupa sessões com o mesmo tema e termina numa página numerada.
- **Sessão** é uma entrega vertical + testes + docs + commit. Só nasce quando o
  ciclo é escolhido; a spec é escrita no fim da anterior.
- **Backlog** tem duas partes: **Do ciclo, em ordem** (o que falta para o
  objetivo; cada item vira uma ou mais sessões na sua vez) e **Sem ordem
  definida** (ideias que só viram sessão depois que o dono as levar para o
  ciclo). Parte vazia fica com o título e “Nenhum item”.
- **Fechar o ciclo** exige todas as sessões em `[x]` e todos os itens de **Do
  ciclo, em ordem** concluídos ou retirados pelo dono. O ciclo novo já nasce
  com os itens dele nessa parte, escolhidos pelo dono.
- **Ordem** é definida pelo dono. Sem prioridade declarada, o agente pergunta.
- **Passado** mora aqui mesmo: ciclo fechado vira `NNNN-titulo.md`, ao lado do
  `main.md`.

## Artefatos

| Arquivo | Estado | Ciclo | Fechado em |
|---|---|---|---|
| [`main.md`](main.md) | **ativo** | ciclo atual e backlog | — |
| [`0001-fundacao.md`](0001-fundacao.md) | fechado | Fundação | 2026-11-04 |
| [`0002-migracao.md`](0002-migracao.md) | fechado | Migração e publicação | 2026-11-04 |
| [`0003-qualidade.md`](0003-qualidade.md) | fechado | Qualidade e clareza | 2026-11-04 |
| [`0004-execucao-e-robustez.md`](0004-execucao-e-robustez.md) | fechado | Execução e robustez | 2026-11-04 |
| [`0005-polimento.md`](0005-polimento.md) | fechado | Polimento | 2026-11-06 |
| [`0006-backlog.md`](0006-backlog.md) | fechado | Backlog | 2026-11-08 |
| [`0007-versoes-e-distribuicao.md`](0007-versoes-e-distribuicao.md) | fechado | Versão e distribuição | 2026-11-09 |
| [`0008-plugins.md`](0008-plugins.md) | fechado | Plugins | 2026-11-11 |
| [`0009-investigacoes-de-ui.md`](0009-investigacoes-de-ui.md) | fechado | Investigações de UI | 2026-11-25 |
| [`0010-drive-e-ajuda-no-app.md`](0010-drive-e-ajuda-no-app.md) | fechado | Drive e ajuda no app | 2026-12-04 |
| [`0011-plugins-no-inicio-e-correcoes.md`](0011-plugins-no-inicio-e-correcoes.md) | fechado | Plugins no Início e correções | 2026-12-07 |
| [`0012-backlog-e-release-0-5-0.md`](0012-backlog-e-release-0-5-0.md) | fechado | Backlog inteiro e release 0.5.0 | 2026-12-11 |
| [`0013-api-e-contrato-de-plugins.md`](0013-api-e-contrato-de-plugins.md) | fechado | API e contrato de plugins | 2026-12-23 |
| [`0014-erros-de-tela-e-acabamento.md`](0014-erros-de-tela-e-acabamento.md) | fechado | Erros de tela e acabamento | 2026-12-26 |
| [`0015-avisos-e-prs-do-github.md`](0015-avisos-e-prs-do-github.md) | fechado | Avisos de segurança e PRs automáticos | 2026-12-26 |

## Convenção de nomes

- `main.md` é sempre o roadmap ativo; é o único que muda no dia a dia.
- Quando um ciclo fecha, `main.md` vira `NNNN-titulo.md` (quatro dígitos, ordem
  cronológica) e um novo `main.md` começa.
- Este `README.md` é o índice; não guarda fases.

## Ciclo de vida

1. A spec da próxima sessão nasce no encerramento da anterior
   (`docs/sessions/SNN-titulo.md`). Specs futuras são permitidas se a sessão
   estiver na tabela.
2. No encerramento, a linha da sessão em `main.md` recebe entrega, aceite e
   `[x]`, e a spec sai com `git rm`.
3. Ciclo fechado só com todas as sessões em `[x]` e todos os itens de **Do
   ciclo, em ordem** concluídos ou retirados pelo dono: `git mv main.md
   NNNN-titulo.md` (quatro dígitos, ordem cronológica), cabeçalho de histórico,
   novo `main.md` e uma linha aqui.

## Definition of Ready (de uma spec)

1. Objetivo em uma frase observável.
2. Fora de escopo explícito.
3. Tarefas numeradas.
4. Critérios de aceite verificáveis.
5. Orçamento de contexto (arquivos de partida e estimativa de linhas; não é teto).
6. Riscos e como detectar cedo.

## Definition of Done

- lint, tipos, testes e docs verdes;
- funciona no ambiente alvo;
- docs, `CURRENT.md` e roadmap atualizados; `CHANGELOG.md` se houve mudança visível;
- entrega e aceite na linha da sessão em `main.md` e spec fora do working tree;
- commit local `SNN: resumo curto` (um por lote em sessão grande); o push fica com o dono.

## Numeração

- Sessão é `SNN` sequencial. **Letra** (`S21a`, `S21b`…) só para sessão longa
  dividida em partes ou sessão extra que surge no meio do ciclo; as seguintes
  não são renumeradas.
- Ciclos fechados ganham quatro dígitos no arquivo: `0007-versoes-e-distribuicao.md`.

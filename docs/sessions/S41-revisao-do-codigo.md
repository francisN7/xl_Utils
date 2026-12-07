# S41 — Revisão completa do código

> **Ciclo 0012:** item 10 de **Do ciclo, em ordem** (`docs/roadmap/main.md`).

## Objetivo

Um relatório com evidência (arquivo:linha, regra violada, impacto, correção
proposta) de todo o `src/`, priorizado. Ele vira as sessões de correção
(S41a, S41b…), sem corrigir nada nesta sessão.

## Contexto

- ~15 mil linhas em `src/xl_utils/`. Acima do alerta de 500 linhas:
  - `ui/components/tool_layout.py` (1157);
  - `core/plugins/manifest.py` (855);
  - `core/plugins/package.py` (685);
  - `ui/pages/plugins.py` (564);
  - `ui/components/result_panel.py` (558).
- Revisão de docs de 2026-12-02:
  - sem imports cíclicos e sem violação de camada, mas nada confere isso no CI;
  - não há verificador de tipos.
- O checklist são as regras de `docs/rules/` (`manifesto-de-codigo.md`,
  `clean-code-rules.md`) e as convenções do `AGENTS.md`: `core/` sem Flet,
  pipeline do `all_str` e PT-BR nos textos.

## Decisão a tomar no início (questionário ao dono)

- Formato do relatório: `docs/reference/` (fica) × `artifacts/` (fora do Git).
- Recorte das sessões de correção: por camada, por gravidade ou por módulo.
- Entra um verificador de tipos (pyright/mypy) e uma checagem de camadas no CI,
  ou fica só a recomendação?

## Fora de escopo

- Corrigir os achados (vai para as sessões com letra).
- Docs, que são da skill `docs-review`, só sob pedido.

## Tarefas

1. Varredura por camada (`core/`, `controllers/`, `shared/`, `ui/`), em lotes
   com subagentes de leitura. Procurar:
   - bugs de lógica e execução;
   - decisões contraditórias;
   - código lento;
   - duplicação a extrair;
   - nomes ruins;
   - falta de comentário onde o porquê não é óbvio.
2. Medir com ferramentas:
   - `ruff` com regras extras só para o relatório;
   - imports entre camadas;
   - tamanho das funções;
   - cobertura (`pytest --cov`).
3. Relatório priorizado (alto/médio/baixo), com proposta de sessões S41a…
   e a ordem.
4. Roadmap: as sessões de correção entram em **Do ciclo, em ordem** antes da
   S42, se o dono aprovar.

## Aceite

- [ ] Relatório com evidência para cada achado e sem achado especulativo.
- [ ] Sessões de correção propostas no roadmap, com custo e ordem.
- [ ] `ruff`/`pytest`/`check_docs` verdes.

## Orçamento de contexto (~300 linhas, ponto de partida)

- `docs/rules/clean-code-rules.md` e `docs/rules/manifesto-de-codigo.md`;
- a seção “Mapa dos módulos” de `docs/reference/architecture.md`;
- o código entra pelos subagentes, por lote.

## Arquivos prováveis

`src/xl_utils/**`, `docs/roadmap/main.md` e o relatório novo.

## Riscos

- Relatório raso em módulo grande: dividir `tool_layout.py` em lote próprio.
- Achado sem reprodução: marcar como suspeita, não como bug.
- Visto na S40 (`--web`): com o arquivo recusado por formato, o painel diz “Pronto para executar.” ao lado do erro vermelho (`tool_layout._idle_message` não olha `identified`).
- PDF (S40) recém-entrado: conferir `core/pdf.py` e `_scan` em `core/tools/cnj.py`.

## Próximo depois desta

S41a… (correções) ou S42 — OCR de PDF escaneado ou imagem (conferir
`docs/roadmap/main.md`).

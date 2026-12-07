# S41b — Corrigir os médios de core, controllers, shared e plugins

> **Ciclo 0012:** item 10 de **Do ciclo, em ordem** (`docs/roadmap/main.md`),
> segunda das sessões de correção da S41.

## Objetivo

Os médios da tabela **Core, controllers, shared e plugins** de
`docs/reference/code-review-s41.md` (A5–A9, B1, B2, B4–B6, C1–C4) corrigidos,
com teste para cada bug de comportamento.

## Fora de escopo

- Médios da UI (S41c), fonte única ampla (S41d) e divisão de arquivos
  (S41e, S41f); baixos, exceto um no mesmo trecho que saia de graça.
- Mudar a regra do CNJ ou da data fechada na S41a.

## Tarefas

1. **A5, A6, A7** (`core/tools/all_str.py`, `core/text.py`): tirar o retry de
   xlsx que repete a mesma leitura; reusar `io._read_csv_loose` e
   `_CSV_ENCODINGS`; HTML com retry só em `bs4`; atalho ASCII no
   `remove_emojis`. Comportamento igual (testes atuais de `all_str` verdes).
2. **A8** `core/tools/sort.py`: `-R$ 10,00` converte como `R$ -10,00`.
3. **A9** `core/tools/merge.py`: referência de coluna que não está no frame
   vira `ValueError` em PT-BR (ou é ignorada), nunca `KeyError` cru.
   Confirmar primeiro se a suspeita se reproduz.
4. **B1, B2, B4, B5, B6** (`core/plugins/package.py`, `manifest.py`,
   `plugin_cli.py`): exclusão antes da recusa de symlink (pasta com `.venv`);
   xz truncado vira `archive_corrupt` (confirmar a suspeita antes); `check`
   confere o sidecar antes de inspecionar; `OSError` do `pack` vira
   `PackageError`; `min`/`max` recusados em opção que não é `int`.
5. **C1** `shared/drive_pick.py`: `timeout = 5` no `Handler`, como o web.
6. **C2, C3** `controllers/cnj.py`: PDF cancelado fecha o log sem `[OK]`;
   `without_text` vem do `has_text` do coletor (fonte única).
7. **C4** `shared/accounts.py`: falha do chaveiro propaga; só JSON corrompido
   é ignorado.
8. Marcar S41b na coluna **Sessão** do relatório para os IDs feitos.

## Aceite

- [ ] Cada bug com teste que falhava antes (dizer no aceite como foi visto);
      suspeitas (A9, B2) confirmadas ou descartadas com evidência.
- [ ] `xl-utils-plugin pack`/`check` num plugin com `.venv` (pelo `verificador`).
- [ ] `ruff`/`pytest`/`check_docs` verdes.

## Orçamento de contexto (~300 linhas, ponto de partida)

- `docs/reference/code-review-s41.md`, tabela **Core, controllers, shared e
  plugins** (~20);
- os trechos citados em cada linha da tabela (`offset`/`limit`) e os testes
  vizinhos (`test_all_str*.py`, `test_sort.py`, `test_merge.py`,
  `test_plugin_package.py`, `test_plugin_cli.py`, `test_plugin_manifest.py`,
  `test_drive_pick.py`, `test_cnj_pdf.py`, `test_accounts.py`).

## Arquivos prováveis

`src/xl_utils/core/tools/{all_str,sort,merge}.py`, `core/text.py`,
`core/plugins/{package,manifest}.py`, `plugin_cli.py`,
`shared/{drive_pick,accounts}.py`, `controllers/cnj.py`, os testes e
`CHANGELOG.md`.

## Riscos

- A5/A6 mexem na leitura de todas as ferramentas: rodar `pytest` inteiro e um
  xlsx/CSV/HTML real.
- C4 muda o que o usuário vê com o chaveiro trancado: mensagem clara, sem
  apagar contas.
- B4 inverte ordem de checagem na CLI: o código de erro do `check` muda para
  pacote sem sidecar (conferir `docs/guide` de plugins).

## Próximo depois desta

S41c — Corrigir os médios da UI (conferir `docs/roadmap/main.md`).

# S41a — Corrigir os altos da revisão

> **Ciclo 0012:** item 10 de **Do ciclo, em ordem** (`docs/roadmap/main.md`),
> primeira das sessões de correção da S41.

## Objetivo

Os cinco achados altos de `docs/reference/code-review-s41.md` corrigidos, cada
um com um teste que falha antes da correção e passa depois.

## Fora de escopo

- Os médios e os baixos (S41b em diante), exceto um baixo no mesmo trecho que
  saia de graça (regra do escoteiro).
- Refatorar `tool_layout.py` ou o contrato de plugins (S41e, S41f).

## Tarefas

1. **A1** `core/io.py:232` (`_sniff_csv`): decodificar a amostra de 64 KiB sem
   falhar num caractere cortado no fim (decoder incremental com `final=False`,
   ou descartar até 3 bytes incompletos). Teste: CSV UTF-8 com `ã` cruzando o
   byte 65 536 sai com o acento certo.
2. **A2** `core/io.py:190` (`save_workbook`): `xlsxwriter` com
   `strings_to_formulas=False` e `strings_to_urls=False`. Testes: `=1+1` e
   `=== titulo ===` voltam como texto ao ler o xlsx; URL com mais de 2079
   caracteres continua na célula. Conferir se `dump_workbook` (Drive) usa o
   mesmo writer.
3. **A3** `core/tools/sort.py:131-134`: o ISO aceita a hora zerada
   (`aaaa-mm-dd 00:00:00`) que o pipeline produz para data nativa do Excel. A
   hora digitada continua recusada (ADR 0038): registrar o adendo. Teste pelo
   caminho real: xlsx com data nativa → `prepare_workbook` → ordenação.
4. **A4** `core/tools/cnj.py:16`: limitar `_SEPARATOR` e exigir `-`/`.` no
   formato pontuado quando houver espaço ou quebra entre os blocos. Testes
   negativos: `"Conta 1234567 8920248260100"`, `"123456789\n01234567890"`,
   `"1234567          89\n\n\n2024 8 26 0100"`. Os testes de CNJ atuais
   (inclusive os de bloco partido da S40) continuam passando.
5. **E1-1** `ui/pages/plugins.py:120`, `:128`: na thread, só
   `install_package`/`uninstall_plugin`; `loader.forget`, o `pop` da página e o
   `read()` (que dá `update()` e dispara `on_change`) depois do `await`, no
   loop. Teste headless: o `on_change` roda fora de `to_thread`.
6. Marcar S41a na coluna **Sessão** do relatório para os cinco IDs.

## Aceite

- [ ] Cada achado com teste que falhava antes (dizer no aceite como foi visto).
- [ ] `verificador-visual` no `--web` (spike S28): instalar e remover um plugin
      sem cartão duplicado nem erro no console.
- [ ] `ruff`/`pytest`/`check_docs` verdes.

## Orçamento de contexto (~300 linhas, ponto de partida)

- `docs/reference/code-review-s41.md` → seção **Alto** (~15);
- `core/io.py:180-260`, `core/tools/sort.py:80-140`, `core/tools/cnj.py:1-150`,
  `ui/pages/plugins.py:90-130` e `:440-500`;
- os testes vizinhos: `tests/test_io*.py`, `test_sort.py`, `test_cnj.py`,
  `test_plugins_ui.py` (só os trechos que tocam no assunto).

## Arquivos prováveis

`src/xl_utils/core/io.py`, `core/tools/sort.py`, `core/tools/cnj.py`,
`ui/pages/plugins.py`, os testes correspondentes, `docs/adr/0038-*.md`
(adendo), `docs/reference/code-review-s41.md`, `docs/ajuda.html` (se a regra
do CNJ ou da data mudar para o usuário) e `CHANGELOG.md`.

## Riscos

- A4 pode derrubar CNJ legítimo partido entre linhas no PDF (S40): rodar os
  testes de `test_cnj_pdf.py` e o `PROCESSOS.pdf` do spike S28 antes e depois,
  comparando as contagens.
- A3 não pode abrir a porta para hora digitada (decisão da S39).
- A2: o Drive (`dump_workbook`) também grava; conferir os dois caminhos.

## Próximo depois desta

S41b — Corrigir os médios de core, controllers, shared e plugins (conferir
`docs/roadmap/main.md`).

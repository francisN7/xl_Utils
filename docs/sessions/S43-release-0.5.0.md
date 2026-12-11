# S43 — Lançamento da 0.5.0

**Design:** sem interface · **Porte:** M

## Objetivo

Release `v0.5.0` no GitHub com o instalador do Windows, o AppImage e o `SHA256SUMS.txt`,
como a S23c fez com a 0.4.0.

## Decisão do dono (2026-12-11)

A 0.5.0 sai **com** o instalador do Windows, além do AppImage e do `SHA256SUMS.txt`, mesmo
sem teste manual no Windows (só o smoke test do CI): o dono não tem mais Windows. As notas
avisam que o instalador não teve teste manual e que o OCR nunca rodou num Windows real.

## Fora de escopo

Correção de código e itens de backlog; falha achada no build vira correção só se pequena.

## Tarefas

Lote 1 (commit `S43: versão 0.5.0 e seção 0.5.0 no CHANGELOG`; 1–3 independentes):

1. [x] Versão 0.4.0 → 0.5.0 e `uv lock` — `pyproject.toml:3`, `src/xl_utils/__init__.py:3`,
   `installer/xl_utils.iss:3,6` (manter o BOM do `.iss`) · verificar: `git diff uv.lock` só
   muda a versão do `xl-utils` (mudou outra dependência? parar e avisar) · direto
2. [x] `## Não lançado` vira `## v0.5.0 — <data>` e ganha um `## Não lançado` vazio acima,
   como no `cbe9494` — `CHANGELOG.md:7` · verificar: leitura do topo · direto
3. [x] Exemplo da versão na sidebar — `docs/reference/ui.md:25` (`xl_Utils 0.5.0`) ·
   verificar: `git grep -n "0\.4\.0" -- src docs/reference docs/guide installer pyproject.toml`
   só deixa histórico (ADR 0032, `release-linux.md:129`, exemplos de `min_app_version`) · direto
   Fim do lote: `verificador` (ruff, format, pyright, pytest, docs); `test_about.py` lê `__version__`.

Lote 2 (sem commit; artefatos em `artifacts/release-0.5.0/`, fora do Git):

4. [ ] ⚠ dono Push do lote 1 e disparo do Release (`confirmar` = `build`) no commit novo;
   Claude só com OK explícito · verificar: `gh run list --workflow release.yml -L 1` e
   `gh run watch <id>` (leitura) com `guarda`, `windows` e `linux` verdes · dono
5. [ ] Baixar os dois artefatos e juntar os checksums num `SHA256SUMS.txt` único (como a
   0.4.0) — `gh run download <id> -D artifacts/release-0.5.0` · verificar: `sha256sum -c
   SHA256SUMS.txt` com as duas linhas OK; anotar tamanhos (`ls -l`) · direto
6. [ ] Notas em `artifacts/release-0.5.0/notes.md`: destaques da seção 0.5.0; requisitos
   (Windows 10/11 x64; Linux glibc ≥ 2.39, `chmod +x`); SHA-256; SmartScreen; aviso do
   instalador sem teste manual e OCR nunca testado no Windows — modelo nos guias
   `docs/guide/release-windows.md` (Publicação) e `release-linux.md:127` · verificar: dono lê · direto
7. [ ] ⚠ dono Publicar como Latest: `gh release create v0.5.0 <setup.exe> <AppImage>
   SHA256SUMS.txt --title "xl_Utils 0.5.0" --notes-file .../notes.md` (cria a tag no remoto;
   só o dono ou com OK explícito) · verificar: `gh release view v0.5.0`; baixar e
   `sha256sum -c` · dono
8. [ ] ⚠ dono Conferências fora do CI: AppImage novo aberto no Linux do dono (o da S42f é
   anterior às correções); Pages (`ajuda.html`, home, privacidade) e link do Sobre; S30 no
   desktop (trocar o nome no “Salvar”). Independente de 5–7 · dono

Lote 3 (commit `S43: encerramento (release 0.5.0, ciclo 0012 fechado, ...)`; espelhar `cae5a81`):

9. [ ] Linha da S43 com entrega e aceite (artefatos, tamanhos, run, SHA conferido, Windows
   só CI) — `docs/roadmap/main.md:44`; item 12 do backlog marcado feito — `main.md:187` · direto
10. [ ] Fechar o ciclo: `git mv docs/roadmap/main.md docs/roadmap/0012-backlog-e-release-0-5-0.md`;
    linha no índice — `docs/roadmap/README.md:30`; novo `main.md` com o ciclo 0013 e o backlog
    “Sem ordem definida” e Manutenção/Gatilhos/Descartados levados adiante (⚠ dono: tema do
    0013) · verificar: `check_docs.py` (links) · direto
11. [ ] `CURRENT.md` (≤60 linhas; tirar a decisão em aberto do Windows), spec da próxima
    sessão, `git rm` desta spec · verificar: `verificador` no fim do lote · direto

## Arquivos prováveis

`pyproject.toml`, `src/xl_utils/__init__.py`, `installer/xl_utils.iss`, `uv.lock`,
`CHANGELOG.md`, `docs/reference/ui.md`, `docs/roadmap/{main,README,0012-*}.md`,
`docs/state/CURRENT.md`, `docs/sessions/`.

## Aceite

- [ ] Release `v0.5.0` publicada como Latest com `xl_Utils-0.5.0-setup.exe`,
  `xl_Utils-0.5.0-x86_64.AppImage` e um `SHA256SUMS.txt` único; notas com o aviso do Windows.
- [ ] Run do Release verde nos três jobs no commit da versão; SHA-256 conferidos no download.
- [ ] Lint, tipos, testes e docs verdes; ciclo 0012 fechado e 0013 aberto.

## Orçamento de contexto (~250 linhas, ponto de partida)

`docs/guide/release-windows.md`, `docs/guide/release-linux.md`, item 12 do backlog em
`docs/roadmap/main.md`, `.github/workflows/release.yml`, `CHANGELOG.md` (“Não lançado”).

## Riscos

- O instalador do Windows nunca rodou com o OCR numa máquina real (ADR 0041): só o smoke
  test do CI, que abre o app mas não converte; dito nas notas.
- O AppImage validado na S42f é anterior à correção da coluna sem borda e às 3 colunas do
  Início: usar o artefato novo.
- Artefatos do run duram 7 dias: publicar dentro do prazo ou disparar de novo.
- Os dois artefatos trazem `SHA256SUMS.txt` de mesmo nome: juntar antes de publicar.

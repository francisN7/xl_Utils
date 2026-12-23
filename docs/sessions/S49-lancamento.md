# S49 — Lançamento de nova versão

**Porte:** M · versão 0.6.0 (dono)

**Design:** sem interface

## Objetivo

A versão com o que o ciclo 0013 entregou está publicada como Latest, com o
instalador do Windows e o AppImage.

## Fora de escopo

Funcionalidade nova; tela de cópias salvas; itens do ciclo 0014. Falha achada
no build ou na conferência só é corrigida aqui se for pequena.

## Tarefas

**Lote 1** (commit `S49: versão 0.6.0 e seção no CHANGELOG`; 2–4 independentes):

1. [x] ⚠ dono Fechar o número da versão e o bug do tema claro (Riscos) · 0.6.0; lançar e citar o tema nas notas · dono
2. [x] Trocar 0.5.0 por 0.6.0 e rodar `uv lock` — `pyproject.toml:3`, `src/xl_utils/__init__.py:3`,
   `installer/xl_utils.iss:3,6` (manter o BOM) · verificar: `git diff uv.lock` muda só o
   `xl-utils` (outra dependência mudou? parar e avisar) · direto
3. [x] `## Não lançado` vira `## v0.6.0 — <data>`, com um `## Não lançado` vazio acima —
   `CHANGELOG.md:7` · verificar: leitura do topo · direto
4. [x] Docs: exemplo da sidebar — `docs/reference/ui.md:27`; “a partir da versão seguinte à 0.5.0”
   vira “a partir da 0.6.0” — `docs/plugins/api.md:132` (a frase da 133 sobre a 0.5.0 fica) ·
   verificar: `git grep -n "0\.5\.0" -- src docs/reference docs/plugins installer pyproject.toml`
   só deixa `api.md:133` · direto
   Fim do lote: `verificador`; `tests/test_plugin_controller.py:334` é valor fictício, não mexer.

**Lote 2** (sem commit; tudo em `artifacts/release-0.6.0/`, fora do Git):

5. [ ] ⚠ dono Push da `main` (35 commits à frente antes do lote 1) e, com o CI verde, Actions → Release →
   `confirmar` = `build` · verificar: `gh run list -L 4`; `gh run watch <id>` com `guarda`, `windows` e
   `linux` verdes; `headSha` do run = commit do lote 1 · dono
6. [ ] Baixar e juntar os dois `SHA256SUMS.txt` num só, ao lado dos binários — `gh run download <id>
   -D artifacts/release-0.6.0` · verificar: `sha256sum -c SHA256SUMS.txt` com 2 OK; anotar tamanhos · direto
7. [ ] Escrever `notes.md` no molde da anterior (`gh release view v0.5.0`): novidades da seção do
   CHANGELOG, downloads com tamanho, SmartScreen, glibc ≥ 2.39, `chmod +x`, SHA-256 e o aviso de instalador
   sem teste manual e OCR nunca rodado no Windows; somar que atualizar plugin no Windows também não
   foi testado; citar o tema claro salvo como problema conhecido · verificar: dono lê · direto
8. [ ] Empacotar o exemplo para a tarefa 9 — `uv run xl-utils-plugin pack docs/plugins/exemplos/tres-telas
   -o artifacts/release-0.6.0/tres-telas.tar.xz` · verificar: `.tar.xz` e `.sha256` na pasta · direto
9. [ ] ⚠ dono Abrir o AppImage baixado: Sobre mostra 0.6.0; instalar `tres-telas` e passar por formulário,
   revisão e grupos; instalar de novo (atualizar); disquete; tema; login do Google. Falhou? não
   publicar · verificar: relato do dono · dono (6 e 8 antes)
10. [ ] ⚠ dono Publicar (cria a tag no remoto): `gh release create v0.6.0 <setup.exe> <AppImage>
    SHA256SUMS.txt --target <sha do lote 1> --latest --title "xl_Utils 0.6.0" --notes-file notes.md` ·
    verificar (direto): `gh release list -L 2` mostra Latest; baixar em pasta nova e `sha256sum -c` · dono

**Lote 3** (commit `S49: encerramento`; molde: `git show 4c12457`):

11. [ ] Linha da S49 com entrega e aceite (run, tamanhos, SHA, Windows só no CI) — `docs/roadmap/main.md:23` · direto
12. [ ] Fechar o ciclo: tabela de sessões vai para `docs/roadmap/0013-api-e-contrato-de-plugins.md`
    (cabeçalho como o do 0012); link “seguinte” do 0012 aponta para ele; linha no índice
    `docs/roadmap/README.md:30`; `main.md` abre o 0014 sem “Do ciclo, em ordem” (os 2 itens
    saíram na S48) e mantém backlog, Manutenção, Gatilhos e Descartados · direto
13. [ ] ⚠ dono Escolher os itens da 1ª sessão do 0014; escrever a spec dela · direto
14. [ ] `CURRENT.md` (já está em 60 linhas, o máximo; tirar as conferências feitas na 9), link da
    spec — `docs/README.md:52`, `git rm` desta spec · verificar: `verificador` · direto
    Depois: avisar o dono do push final.

## Aceite

- [ ] run do Release verde nos três jobs, no commit da versão, com os dois artefatos
- [ ] release publicada como Latest, com instalador, AppImage, `SHA256SUMS.txt` único e notas; SHA conferido no download
- [ ] AppImage novo conferido pelo dono com o plugin `tres-telas`
- [ ] lint, tipos, testes e docs verdes; ciclo 0013 fechado em `docs/roadmap/`

## Arquivos prováveis

Os citados nas tarefas. Guias: `docs/guide/release-{windows,linux}.md` (Publicação).

## Riscos

- Sem Windows local: o smoke test do CI só instala e abre o app; não testa OCR nem plugin.
- Tema claro salvo abre com cores misturadas (backlog 0014, valor alto; já existia na 0.5.0): sai como problema conhecido
  nas notas (decidido pelo dono).
- Artefatos do run duram 7 dias. Commit novo antes de publicar não muda a tag: ela usa `--target`.
- Podman limpo dispensado: `uv.lock`, scripts de build e OCR não mudaram desde a 0.5.0.

## Próximo depois desta

Ciclo 0014 — o dono escolhe os itens (`docs/roadmap/main.md`).

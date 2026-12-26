# S67 — Publicar a v0.7.0

**Porte:** M

**Design:** sem interface

## Objetivo

A `v0.7.0` pronta para o dono publicar, com pacotes e os dois plugins do `xl_U-Plugins` conferidos (item 21).

## Fora de escopo

Funcionalidade nova; tag e publicação (dono); Pillow (Riscos); mexer no `xl_U-Plugins` (falha de plugin vai ao dono).

## Tarefas

**Lote 1** (commit `S67: versão 0.7.0 e seção no CHANGELOG`; 1–3 independentes; `verificador` no fim):

1. [x] Trocar 0.6.1 por 0.7.0 e rodar `uv lock` — `pyproject.toml:3`, `src/xl_utils/__init__.py:3`,
   `installer/xl_utils.iss:3,6` (manter o BOM) · verificar: `git diff uv.lock` só muda o `xl-utils` · direto
2. [x] `## Não lançado` vira `## v0.7.0 — <data>`, com um `## Não lançado` vazio acima — `CHANGELOG.md:7`.
   A seção `v0.6.1` fica; a 0.7.0 abre dizendo que a inclui, pois não teve release · verificar: leitura · direto
3. [x] `xl_Utils 0.6.0` → `0.7.0` — `docs/reference/ui.md:30`. Os outros “0.6.1” (`docs/plugins/`, ADR 0044,
   `loader.py:30`, `plugin_tool.py:40`) são história · verificar: `git grep -n "0\.6\.[01]"` · direto

**Lote 2** (dados só em `artifacts/spike_s67/`, nunca `~/.xl_utils`; 6 e 7: 1280×800, dois temas, console e log limpos):

4. [ ] Montar o perfil: copiar `artifacts/spike_s49a_aceite/profile` (tem vinculos 1.2.0 e deduplicar 1.1.0);
   em `../xl_U-Plugins`, `uv run python scripts/pack_plugins.py -o <spike_s67>/pacotes` e `uv run --project
   ../xl_Utils python tests/ficticias.py <spike_s67>/dados`; subir `uv run python scripts/web_isolado.py
   artifacts/spike_s67 --porta 8578`. Cada seletor consome uma linha de `picks.txt` (caminho absoluto):
   reescrever antes de cada passo · verificar: `2 ok, 0 com falha`; página abre · direto
5. [ ] Atualizar os dois por **Instalar plugin** (o Deduplicar 1.1.0 aparece com erro) · verificar: cartões
   mostram 1.3.0 e 1.2.0, sem erro · verificador-visual
6. [ ] Vínculo: (a) AGENDA + PROCESSOS: “6 linha(s) · 4 vínculo(s) · 2 sem vínculo”; (b) FINANCEIRO + PROCESSOS +
   CLIENTES; (c) só AGENDA: recusa clara; (d) saída de (a) como AGENDA: para; com “refazer”, roda; opção sem
   anexo fica apagada · verificar: saída em `dados/output/` contra `tests/test_vinculos_plugin.py:141-211` de lá ·
   verificador-visual na tela, direto no `.xlsx` (depois da 5)
7. [ ] Deduplicar com `DEDUPLICAR.xlsx`: cancelar na revisão e nos grupos (não grava); fluxo inteiro: trocar
   ação, editar nome, `Tirar do grupo`/`Devolver`, prioridade por coluna; rodar de novo só com o padrão ·
   verificar: o padrão dá abas Notas, Clientes (6 linhas) e Homônimos (`test_deduplicar_plugin.py:106-120`) ·
   verificador-visual na tela, direto no `.xlsx` (depois da 5)
8. [ ] Build local — `bash scripts/build_linux.sh` (sem isolar: lê as credenciais do dono) · verificar: `OCR: ok`,
   `AppImage:` e `sha256sum -c` em `artifacts/linux/dist` · direto (depois da 6 e da 7)
9. [ ] Abrir o AppImage com `LOCALAPPDATA=<spike_s67>/perfil_claro`, com `xl_utils/settings.json` =
   `{"theme": "light"}`; repetir com `dark` · verificar: sem `Traceback`; `spectacle -b -n -a -o <png>` mostra
   0.7.0 na barra e cores certas. Outra janela na captura? apagar o PNG e deixar para a 14 · direto
10. [ ] Anotar no `CURRENT.md` o resultado e “S67 aberta: falta publicar” (commit `S67: conferência antes do
    push`); `verificador` verde no estado final. Não começar a S68 antes da 15 · direto

**Lote 3** (sem commit; arquivos em `artifacts/release-0.7.0/`). O dono autorizou **um** push, só nesta sessão (2026-12-26):

11. [ ] Push único, com 1–10 feitas e alertas do code scanning (ligado em 12-26) vistos: `git fetch`; árvore limpa; `git log origin/main..HEAD` só com commits `S67:`;
    então `git push origin main`, sem `--force`, sem tag. Recusado? parar e avisar · verificar: `gh run watch` do
    CI verde. Vermelho por rede ou runner: `gh run rerun <id> --failed`. Vermelho por código: corrigir em commit
    local, **não** empurrar, não gerar build e pedir novo OK ao dono · direto
12. [ ] `gh workflow run release.yml --ref main -f confirmar=build` · verificar: três jobs verdes e `headSha` = HEAD
    empurrado (falhou: mesma regra da 11). `gh run download <id>`; juntar os `SHA256SUMS.txt` num só, `sha256sum -c`
    com 2 OK; repetir a 9 com o AppImage do CI · direto
13. [ ] `notes.md` no molde de `gh release view v0.6.0`: novidades da 0.6.1 e da 0.7.0; plugin com tela pronta para
    até ser atualizado; SmartScreen, glibc ≥ 2.39, SHA-256, “instalador sem teste manual”; tema claro sai se a 9
    passou. Rascunho: `gh release create v0.7.0 --draft --target <headSha> --title "xl_Utils 0.7.0" --notes-file
    notes.md <setup.exe> <AppImage> SHA256SUMS.txt` · verificar: `isDraft` com 3 arquivos; sem tag no remoto · direto
14. [ ] ⚠ dono **Parar e avisar** que chegou a hora do teste no PC, com o caminho do AppImage do CI: login do Google,
    “Abrir do Drive”, seletor nativo (planilha e PDF). Falhou? manter o rascunho, corrigir local e pedir OK para
    novo push; build e rascunho são refeitos · verificar: relato do dono · dono
15. [ ] ⚠ dono Publicar o rascunho na página da release, como Latest (a tag nasce aqui), só depois da 14 · verificar
    (direto): `gh release list -L 2`; tag no `headSha`; baixar em pasta nova e `sha256sum -c` · dono

**Lote 4** (commit local `S67: encerramento`, só depois da 15, sem push; molde: `git show c70cba0`):

16. [ ] Linha da S67 — `docs/roadmap/main.md:34`; `main.md` vira `0014-erros-de-tela-e-acabamento.md`; “seguinte” do
    0013; índice `docs/roadmap/README.md:38` · direto
17. [ ] `main.md` novo: ciclo **0015 — avisos de segurança e PRs automáticos do GitHub** (dono); S68 na tabela.
    O resto do `main.md` fica, com o número dos ciclos do backlog corrigido · verificar: nenhum item se perdeu · direto
18. [ ] Spec da S68, só este repositório (dono): levantar alertas (Dependabot, code e secret scanning), PRs e issues de
    robô e propor a ordem. `CURRENT.md` (tirar “Alerta do Pillow”); `git rm` desta spec · verificar: `verificador` ·
    direto. Depois: avisar que este commit espera o push do dono

## Aceite

- [ ] Versão 0.7.0 nos quatro lugares (`CURRENT.md`, “Arquivos-chave”) e `CHANGELOG.md` com a seção dela
- [ ] vinculos 1.3.0 e deduplicar 1.2.0 rodados no app; AppImage aberto nos dois temas; Windows conferido pelo CI
- [ ] lint, tipos, testes e docs verdes; rascunho pronto e o dono avisado do que fazer (14 e 15)

## Riscos

- Pillow: alerta dispensado no GitHub (2026-12-23, `not_used`); 13.0.0 é a última e o app não usa `ImageMath`.
- Sem Windows: o CI só instala e abre o app. Podman dispensado: dependências e build iguais aos da 0.6.0.
- S68 (visto em 2026-12-26): nenhum PR, issue ou alerta do Dependabot aberto aqui; code scanning sem análise.

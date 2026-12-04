# S28 — Verificação do sistema de plugins com o plugin de Vínculo

> **Ciclo 0011:** primeira sessão. Item 1 do backlog do ciclo. O dono avisou
> em 2026-12-04 que o plugin está pronto no `xl_U-Plugins`.

## Objetivo

O plugin real `francisn7.vinculos` (1.1.0, API 2) passa por todo o ciclo de
vida no app (checar, instalar, listar, abrir, executar, salvar, remover) com
planilhas fictícias, e cada lacuna do sistema de plugins vira correção pequena
nesta sessão ou item de backlog com evidência.

## Fora de escopo

- Mudar a regra do plugin (isso é do `xl_U-Plugins`).
- Plugin como cartão no Início (S29) e o aviso “Lendo as abas...” (backlog
  **Sem ordem definida**; só anotar se aparecer de novo).
- Sandbox de plugin (gatilho).

## Tarefas

1. `uv run xl-utils-plugin check ../xl_U-Plugins/output/vinculos.tar.xz` (com o
   `.sha256` ao lado); se o pacote estiver velho, pedir ao dono para gerar de
   novo no `xl_U-Plugins`, sem editar aquele repositório.
2. No `--web`, com `LOCALAPPDATA`/`HOME` temporários (nunca o perfil real):
   instalar, ver as permissões na lista, abrir a página declarativa
   (`[ui]` e as quatro entradas opcionais).
3. Executar os fluxos com `../xl_U-Plugins/output/ficticias` (AGENDA +
   PROCESSOS, FINANCEIRO + PROCESSOS, FINANCEIRO + CLIENTES, só CLIENTES e uma
   combinação inválida); conferir prévia, log, diagnóstico e salvar.
4. Remover com confirmação e conferir que `data/` saiu.
5. Lacunas: corrigir no host o que for pequeno e do contrato (com teste);
   o resto vira item de backlog com o passo para reproduzir.
6. Atualizar `docs/plugins/` e `reference/ui.md` → **Plugins** se o
   comportamento real divergir do texto, e a seção `#plugins` da
   `docs/ajuda.html` se mudar o que o usuário vê.

## Aceite

- [ ] `check`, instalar, abrir, executar (todos os fluxos), salvar e remover
      conferidos no `--web`, com o resultado de cada passo na linha do roadmap.
- [ ] Lacunas corrigidas com teste ou registradas no backlog.
- [ ] Execução no desktop com arquivo real fica com o dono (anotar no aceite).
- [ ] `ruff`, `pytest` e `uv run python scripts/check_docs.py` verdes.

## Orçamento de contexto (~120 linhas, ponto de partida)

`docs/plugins/README.md` (contrato), `docs/reference/ui.md` → **Plugins**,
`../xl_U-Plugins/vinculos/plugin.toml` e `../xl_U-Plugins/docs/state/CURRENT.md`;
código só por `grep` em `shared/plugins/` e `ui/pages/plugin_tool.py`.

## Arquivos prováveis

- `src/xl_utils/shared/plugins/{install,loader,reader}.py`
- `src/xl_utils/controllers/plugins.py`, `src/xl_utils/ui/pages/{plugins,plugin_tool}.py`
- `tests/test_plugin*.py`, `docs/plugins/*.md`

## Riscos

- O `xl_U-Plugins` tem a S03 aberta (`vinculos` 1.1.0 esperando o teste do
  dono): usar o pacote de `output/` como está e anotar a versão testada.
- Plugin roda sem sandbox: só planilhas fictícias, nunca dados reais.
- Instalar no perfil real do dono por engano: conferir a pasta antes.

## Próximo depois desta

S29 — plugin instalado como cartão no Início (`docs/roadmap/main.md`).

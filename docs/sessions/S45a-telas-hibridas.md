# S45a — Telas híbridas: contrato da área livre, medição e design aprovado

**Porte:** M (a S45, G, foi dividida em S45a–S45d; este arquivo é a S45a)

**Design:** precisa de galeria (conjunto da S44 + moldura da área livre; nenhum código de tela nesta sessão)

## Objetivo

Fechar o contrato da área livre e sair com o design das telas aprovado e medido
no Flet, para a S45b começar direto no código.

## Fragmentos

| Sessão | Objetivo |
|---|---|
| S45a | ADR 0043, contrato da área livre, medição e aprovação do design |
| S45b | Ligar `present` à página; formulário e área livre; cancelar e fechar sem thread presa |
| S45c | Revisão com 5 mil linhas (busca, filtro, lote) e a regra de pendência no contrato |
| S45d | Atualizar plugin no app, mantendo `data/` (independe da b e da c) |

Fora de todos: grupos no app e plugin de exemplo (S46), xl_U-Plugins (S47), release (S48).

## Decisão do dono (2026-12-22): telas híbridas

Telas prontas **e** área livre em que o plugin desenha em Flet. O host dá a
moldura (título, cancelar, continuar), a paleta e a largura; canal, cancelamento
e `close()` da S44 valem. Cor vem da paleta recebida. O plugin passa a depender
da versão do Flet (`min_app_version`).

## Escolhas na galeria da S44 (não é a aprovação final)

| Tela | Direção | Textos |
|---|---|---|
| Formulário | C, passo dentro da página | “Continuar” e “Cancelar” |
| Revisão | C, pendências primeiro | “Revisar nomes”, “Continuar” |
| Grupos (S46) | B, um bloco por grupo | “Não é o mesmo” / “É o mesmo” |
| Atualizar | A, comparação em tabela | “Atualizar”, “Reinstalar”, “Voltar para a X” |

## Respostas do dono (2026-12-22)

- Cancelar: confirma só se houve edição; na área livre o app não sabe, então confirma sempre.
- Sair pela sidebar com a pergunta aberta: cancela, após confirmação.
- Pergunta que chega com o usuário em outra página: espera, com marca na sidebar (leitura das duas respostas; conferir na galeria).
- Área livre: “Cancelar” e “Continuar” são do app; o plugin desenha só o miolo (pode ter botões internos).

## Tarefas

**Lote 1 — contrato (1–5); não espera o dono**
1. [x] Renomear a spec para `S45a-telas-hibridas.md` (`git mv`) e trocar a linha S45 por S45a–S45d — `docs/README.md:52`, `docs/state/CURRENT.md:8`, `docs/roadmap/main.md:16` · verificar: `grep -rn "S45-formulario" docs` vazio · direto
2. [x] Escrever o ADR 0043 (modelo híbrido, contrato abaixo, dependência do Flet, sem sandbox); índice em `docs/adr/README.md`; nota de status/adendo no 0023 e no 0042 · verificar: links · direto
3. [x] Criar `core/plugins/custom_screen.py` e somar os tipos às uniões e ao `check_answer` — `screens.py:186` e `:190`; exportar em `shared/plugins/api.py:15` e `:67`; citar em `docs/reference/architecture.md:89` · verificar: `tests/test_plugin_screens.py`, `test_layers.py` · direto
4. [x] `PendingAsk.fail(error: PluginError)`: acorda o `ask` com o erro, sem cancelar o token; vale a primeira conclusão — `ui_bridge.py:70–87` · verificar: casos novos em `tests/test_plugin_ui_bridge.py`, com `ScriptedUI` + `CustomAnswer` · direto
5. [x] Docs — `docs/plugins/api.md:126`, `README.md:24`, `ui-e-opcoes.md:6` e `:175`, `primeiro-plugin.md:81`, `versionamento.md:43`; dizer que o app ainda não desenha · `verificador` e commit

Contrato: `CustomScreen(title, build, message="")`; `build(context) -> CustomView(control, read)`; `CustomAnswer(value)`, `value` fora do `repr`.
- Controle tipado como `object`: `core` e `shared` não importam Flet (`tests/test_layers.py:16`).
- `context` é `Protocol`: `palette` (`Mapping` token → cor, lida na hora) e `width`. Sai por `api.py`: é a única interface que a `LICENSE-EXCEPTION` cobre.
- `build` e `read` rodam no loop da UI: nada pesado neles. “Continuar” chama `read()`; `ValueError` mostra a mensagem e mantém a tela aberta. Outra exceção vira `fail` com `screen_failed`, só com o tipo (a mensagem pode ter célula).
- Fica na API 2.3, que ainda não saiu em release.

**Lote 2 — medição e galeria (6–8); 6 e 7 independem do lote 1**
6. [ ] Medir em `artifacts/spike_s45/` (fora do Git), desktop e `--web`, 5 mil linhas fictícias: (a) página de 50 com campos editáveis, (b) `ListView` com `item_extent`, (c) 50 em leitura, editando ao clicar. Anotar abrir, trocar página, filtrar e memória. No mesmo spike: `page.on_close`/`on_disconnect` disparam ao fechar com thread esperando? `theme.restyle` recolore controle vindo de fora? · verificar: tabela de números no ADR 0043 · direto
7. [ ] Pesquisar referências de moldura para conteúdo de terceiros (as da S44 cobrem o resto) · `pesquisador-de-referencias`
8. [ ] ⚠ dono — Galeria `artifacts/galeria_s45/index.html` a partir da `galeria_s44` (não sobrescrever): as 4 telas juntas com as escolhas acima + 3 a 5 molduras da área livre. Nada marcado; temas, letra maior, 980 px e estreito. Estados: vazio, erro do `read`, plugin que falhou, título longo. Mostrar as respostas do dono acima aplicadas (diálogos de confirmação e marca na sidebar) · verificar: `verificador-visual` e lista de `regras-de-design.md:197` · direto

**Parar aqui** até o dono responder; marcar opção na página não é aprovação final. Se a medição não sustentar a revisão C, levar os números e novas opções a ele.

**Lote 3 — registro (9–10); depende da aprovação**
9. [ ] ⚠ dono — Registrar no ADR 0043 o aprovado: valores, estados, textos, recusadas, o que não foi testado · direto
10. [ ] Ajustar a spec da S45b ao aprovado e fechar a sessão · `verificador` e commit

## Aceite

- [ ] conjunto aprovado pelo dono e registrado; nenhum código de tela no commit
- [ ] contrato da área livre testado sem Flet em `core`/`shared`; valor fora do `repr` e do erro
- [ ] medição de 5 mil linhas registrada, no desktop e no `--web`

## Pontos para as próximas (conferidos no código)

- S45b: passar `present` em `plugin_tool.py:201`; ele roda na thread do `run`, então vai ao loop. Não abrir se `pending.done`; `close()` ao fechar janela/sessão (`app.py` não trata isso hoje). Conferir no executável que o plugin importa controle Flet que o app não usa.
- S45c: `ReviewScreen` não diz o que é pendência. Proposta: `pending=(coluna choice editável, valor)`; filtros e lote saem das `choices`. O título vem do plugin.
- S45d: `install_package(replace=True)`; bloquear se `layout.busy.reason == "run"` (`page.data["layout"]`); depois, `_after_change` (`plugins.py:132`) já faz o `forget`.

## Orçamento e riscos

ADRs 0023 e 0042, `core/plugins/screens.py`, `shared/plugins/{api,ui_bridge}.py`, `artifacts/galeria_s44/`. Risco: HTML fluido não prova o Flet; por isso a 6 vem antes da 8.

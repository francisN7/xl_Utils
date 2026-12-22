# S45d — Atualizar plugin no app

**Porte:** M

**Design:** aplica o aprovado (ADR 0043, “Design aprovado”, linha Atualizar; galeria `artifacts/galeria_s45/index.html:253`, `telaUpd` opção A)

## Objetivo

O usuário atualiza um plugin instalado sem perder os dados dele.

## Fora de escopo

- Formulário e revisão (S45b, S45c); mudar `install.py`/`swap.py` (prontos na S44); `update` na CLI.
- Bloquear **Remover** com o plugin em execução.
- Botão “Atualizar” no cartão; atualizar plugin ilegível (segue recusado, vai ao backlog) — dono, 2026-12-22.

## Decisões do plano

- Entrada: “Instalar plugin”. Pacote com `id` já instalado (`self._scan.valid`) abre a comparação no lugar de `install_dialog`.
- Bloqueia com qualquer `layout.busy.reason` (`run`, `save`, `pick`), não só `run`: a troca descarta a página.
- Durante a troca, `tool_page(id)` devolve `None`: ninguém abre nem executa a versão antiga enquanto `data/` é copiada.
- Avisos reaproveitados: “Instalando...”, “{nome} {versão} instalado.”, “Não foi possível instalar”.
- `replace=True` só sai do diálogo de comparação; o padrão segue `False`.

## Tarefas

**Lote 1 — regra e diálogo** (1 e 2 independentes)

1. [ ] Função pura que compara duas versões `X.Y.Z` e devolve `newer`/`same`/`older` — `core/plugins/api_version.py:45`, junto de `parse_semver` (comparar tuplas, nunca texto: 1.10.0 > 1.9.0) · verificar: teste novo em `tests/test_plugin_manifest.py` · direto
2. [ ] `update_dialog(installed, info, *, width, on_confirm, on_cancel)` — `ui/components/plugin_cards.py:225`, antes de `remove_dialog` · verificar: teste dos três casos em `tests/test_plugins_ui.py` · direto
   - Tabela “Instalada” × “Do pacote”: Versão, Autor (`authors` com vírgula; vazio “—”), API (`api_label`), Acesso (`describe_permissions`). Linhas de `ft.Text` com `expand`, não `DataTable`: o texto precisa quebrar.
   - Títulos: “Atualizar {nome}?” · “Reinstalar {nome}?” · “Voltar para uma versão mais antiga?”. Botões: “Cancelar” + `FilledButton` “Atualizar” · “Reinstalar” · “Voltar para a {versão}”.
   - Aviso acima da tabela. Igual: “A versão {X} já está instalada. O código será copiado de novo.” Antiga, em `RED` com ⚠: “A versão {X} é mais antiga que a instalada ({Y}). Ela pode não entender os dados gravados pela mais nova.”
   - Rodapé: “Os dados que o plugin guardou (data/) são mantidos.” Largura por `page.width`, como `about_dialog.py:146`.

**Lote 2 — fluxo** (em ordem)

3. [ ] `_install_files` e `_install_async` ganham `replace: bool = False`; `_confirm` escolhe o diálogo — `ui/pages/plugins.py:132,292,311` · verificar: pela tela, 1.0.0 → 2.0.0 com arquivo em `data/` mantido e `_loader` esquecido · direto
4. [ ] `tool_busy(view) -> bool` ao lado de `abort_tool_page` — `ui/pages/plugin_tool.py:110` (página quebrada tem `data` `None`); `_confirm` checa antes de abrir o diálogo **e** de novo no clique, antes de `_set_busy` · verificar: teste com `busy.reason` em `run` e em `save`: nenhuma tarefa, versão antiga intacta · texto do bloqueio: “{nome} está em uso. Espere terminar e tente de novo.” · direto
5. [ ] Guardar o `id` em troca: marcar no clique, no loop; limpar no `finally` de `_install_async`, antes de `_after_change`; `tool_page` (`plugins.py:150`) devolve `None` para ele, mesmo em cache · verificar: teste durante a troca e depois de falha (a página antiga volta) · direto
6. [ ] Página do plugin à vista na hora da troca é remontada — `app.py:143`, `plugins_changed`: se `current` é plugin ainda válido e `content.content is not plugins.open_page(id)`, chamar `open_plugin(id, plugin_origin)`. Sem isso fica na tela a página antiga, com manifesto velho e código novo · verificar: teste em `tests/test_app_plugin_questions.py` (dublê `_Page`) · direto

**Lote 3 — conferência e docs**

7. [ ] Conferir no `--web`, com cópia de `artifacts/spike_s45c/` (`montar.py`, `web.py`, `picks.txt`; perfil isolado): três casos, claro e escuro, janela estreita, nome longo, bloqueio em execução · verificador-visual
8. [ ] Docs (e backlog do roadmap: atualizar plugin ilegível): `docs/plugins/versionamento.md:20` (diz que instalar de novo é recusado), `docs/plugins/pacote.md:127` (“entra na S45”), `docs/ajuda.html:363`, `docs/guide/code-tour.md:52`, `CHANGELOG.md` · verificar: `verificador` · direto

## Aceite

- [ ] atualizar mantém `data/`
- [ ] não atualiza plugin em execução
- [ ] versão igual ou mais antiga avisa antes
- [ ] depois da troca, a tela e o código são os da versão nova

## Orçamento de contexto (~1000 linhas, ponto de partida)

ADR 0043 (37–82), `ui/pages/plugins.py`, `ui/pages/plugin_tool.py:86-116`, `ui/components/plugin_cards.py:178-245`, `app.py:110-153`, `tests/test_plugins_busy.py`.

## Riscos

- Troca com `data/` aberta no Windows segue sem teste: o dono não tem Windows; se falhar, `replace_installed` mantém a antiga e o erro aparece na tela.
- `test_plugins_busy.py` confirma um pacote já instalado: passa a abrir a comparação; o botão de confirmar precisa seguir `FilledButton`.

## Próximo depois desta

S46 — confirmação de grupos e plugin de exemplo.

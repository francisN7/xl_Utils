# ADR 0043 — Telas híbridas de plugin: prontas e área livre

- **Status:** aceita (design das telas pendente de aprovação)
- **Data:** 2026-12-22
- **Sessão:** S45a

## Contexto

As telas prontas da [0042](0042-telas-de-plugin-e-atualizacao.md) não cobrem toda
pergunta que um plugin precisa fazer. O dono decidiu oferecer também uma área em
que o plugin desenha em Flet, herdando tema e largura, o que a
[0023](0023-contrato-de-plugins.md) recusava.

## Decisão

1. **Dois modos.** `FormScreen`, `ReviewScreen` e `GroupsScreen` seguem como
   dados. `CustomScreen(title, build, message)` é a área livre.
2. **Contrato.** `build(context)` devolve `CustomView(control, read)`;
   `read()` vira `CustomAnswer(value)`. O host não confere `value`, que fica fora
   do `repr`.
3. **Contexto.** `ScreenContext` dá `palette` (token → cor, lida na hora) e
   `width`. A cor do plugin vem da paleta, senão não acompanha o tema.
4. **Camadas.** `core` e `shared` não importam Flet: o controle é `object`. Os
   tipos saem por `shared/plugins/api.py`, a interface coberta pela exceção de
   licença ([0033](0033-licenca-gpl-com-excecao-de-plugins.md)).
5. **Moldura do host.** Título, “Cancelar” e “Continuar” são do app, que encerra
   a tela. O plugin desenha só o miolo e pode ter botões internos.
6. **Erros.** `build` e `read` rodam no loop da UI, sem trabalho pesado.
   `ValueError` de `read` mostra a mensagem e mantém a tela. Outra exceção vai por
   `PendingAsk.fail` como `screen_failed`, só com o tipo do erro, porque a
   mensagem pode ter célula. `fail` não cancela a execução.
7. **Cancelar e sair.** Cancelar confirma se houve edição; na área livre,
   sempre. Sair pela sidebar com a pergunta aberta confirma e cancela. Pergunta
   que chega com o usuário em outra página espera, com marca na sidebar.
8. **Versão.** Fica na API 2.3, ainda sem release.

## Consequências

- O plugin que usa a área livre depende da versão do Flet: deve declarar
  `min_app_version`.
- Sem sandbox, como antes: o controle do plugin roda no processo do app.
- O app só desenha as telas a partir da S45b; até lá `ask` falha.
- Revê a 0023 (controle Flet de plugin) e complementa a 0042.

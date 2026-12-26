# ADR 0044 — Página desenhada pelo plugin e fim das telas prontas (API 3)

- **Status:** aceita; design aprovado pelo dono em 2026-12-23
- **Data:** 2026-12-23
- **Sessão:** S49a

## Contexto

O Verificar Vínculos precisa, na primeira página, de opções em abas com
contador e opção apagada quando falta anexo, e o app só montava a página a
partir do manifesto. O dono preferiu uma capacidade geral: o plugin desenha a
própria tela. Com isso, as três telas prontas da [0042](0042-telas-de-plugin-e-atualizacao.md)
passaram a ser excesso.

## Decisão

1. **API 3** (`api_version = 3`). O app aceita a 3 e a 2 (até `"2.3"`).
2. **As telas prontas saem já na 0.6.1** (formulário, revisão em tabela e
   grupos). É exceção à release de transição de
   [`versionamento.md`](../plugins/versionamento.md): o Deduplicar clientes
   1.1.0, único plugin conhecido que as usa, para até ser refeito. Importar um
   nome removido vira `api_removed`, com texto claro na tela.
3. **Área livre:** `CustomScreen` segue (0043) e ganha `wide`, até 1200 px e sem
   a rolagem do app, para as tabelas do próprio plugin.
4. **Página do plugin** (S49b): `[ui] page = "main:page"`, só na API 3, no
   lugar de `[[options]]`. `page(ctx) -> PageView(control, read, changed)`.
   `ctx` dá `palette`, `width`, `inputs`, `files`, os controles `attachments` e
   `result`, `card` e `split`. O modelo dividido é opcional.
5. **Do app:** título, “Voltar”, “Executar”/“Cancelar”, anexos e abas,
   resultado, salvar/Drive e log. O plugin desenha o corpo.
6. **Código ao abrir a página:** com `page`, `lib/` é importado ao abrir a
   página do plugin, o que revê a [0024](0024-carregamento-sob-demanda.md).
   Abrir o app, o Início e a lista de plugins segue sem importar nada.
7. **Erros da página:** ao importar, montar ou em `changed`, o app mostra o
   aviso, desativa “Executar” e continua de pé. A mensagem da exceção nunca
   aparece (pode ter célula), só o tipo.

### Na prática (S49b)

- `read()` roda no loop antes de começar; `[[options]]` passaram a ser lidas no
  mesmo ponto. Os valores não entram no diagnóstico.
- `page()` precisa ler `ctx.attachments` e `ctx.result`.
- Manipuladores dos controles do plugin ficavam fora do isolamento do item 7;
  o adendo da S66 os cobre.
- Controle fora da árvore não acompanha a troca de tema: navegar por `visible`.

## Design aprovado (dono, 2026-12-23)

Sem mascote, som nem animação.

- **Corpo do plugin:** sem marca de autoria na primeira página. A área livre no
  meio da execução mantém a caixa “Tela do plugin {nome}” (0043).
- **Modelo dividido:** anexos e opções em cartões à esquerda, resultado à
  direita. As abas do Vínculo seguem o desenho já aprovado no repo de plugins.
- **Página com erro:** bloco estreito (até 460 px), centralizado no miolo, com
  borda de erro: “⚠ A página do plugin {nome} falhou.”, “O erro foi do tipo
  {tipo}. Nada foi lido nem gravado. Reinstale o plugin ou peça uma versão
  nova.” e “Copiar diagnóstico”. “Executar” desligado.
- **Plugin antigo:** no resultado, “Este plugin precisa ser atualizado” e “Ele
  usa telas que saíram do xl_Utils 0.6.1. Instale uma versão nova do plugin.”
- **Plugin de exemplo:** nome “Modelo de página”, ícone `web`, descrição “Ponto
  de partida para criar um plugin com tela própria.”

**Recusadas:** linha de autoria e caixa identificada no corpo; aviso em faixa no
alto e dentro da tela dividida; “Versão do plugin não funciona mais” e
“Atualize o plugin Deduplicar clientes”; “Página própria (exemplo)” e “Contar
por aba (exemplo)”. Galeria em `artifacts/galeria_s49a/` (fora do Git).

## Adendo S66 — exceção em controle do plugin (dono, 2026-12-25)

- `ui/plugin_events.py` embrulha `BaseControl._trigger_event` (interno do Flet; o
  teste com `Session` real é o alarme numa atualização). Só o tipo sai.
- Vale também para `changed` e para o que o Flet recusa. Antes de qualquer
  execução (inclusive recusa por seleção): o mesmo aviso de página com erro.
- Depois que uma execução começou: o aviso entra no lugar da parte do plugin;
  anexos (desativados, para não perder o resultado) e painel ficam, “Executar”
  desliga e “Executar de novo” some. Texto “Erro do tipo {tipo}.”, mais “A
  execução continua.” ou “Confira o resultado antes de salvar.”; depois de salvar
  ou de execução que acabou sem resultado, só o tipo.
- Volta: reabrindo o app ou reinstalando.
- **Recusadas:** cancelar a execução e descartar o resultado; manter os controles
  com o aviso por cima (valor inválido derrubaria o app no clique seguinte);
  botão “Recarregar a página do plugin”; textos longos. Galeria em
  `artifacts/galeria_s66/` (fora do Git).
- Não cobre `run_task`, `create_task`, `run_thread` nem `will_unmount`. Diálogo
  da área livre que falhe depois de a tela sair quebra a página (raro).

## Spike (Flet, `--web`, 1280×800)

Script em `artifacts/spike_s49a/`, fora do Git.

- Anexos, abas, progresso, resultado, prévia, salvar e tema funcionam com os
  controles do app dentro de um layout alheio.
- Navegar por `visible` e tirar e devolver os controles por troca de `content`
  funcionaram, sem dessincronizar.
- Controle inválido falha no `update()` (`ValueError`) e pode ser trocado por
  aviso, com o app de pé.
- Importar `lib/` com o app já carregado: Vínculo 12–17 ms, Deduplicar 23–29 ms.
- A prévia em tela cheia cobre a página, não a barra lateral nem o topo.
- Não testado: desktop, leitor de tela, teclado, toque.

## Consequências

- Quem usava as telas prontas mantém as próprias tabelas (páginas, busca,
  filtros, lote, janela estreita).
- O plugin que desenha depende da versão do Flet: declare `min_app_version`.
- Sem sandbox, como antes.

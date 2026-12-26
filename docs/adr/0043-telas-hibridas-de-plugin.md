# ADR 0043 — Telas híbridas de plugin: prontas e área livre

- **Status:** aceita; design aprovado pelo dono em 2026-12-22
- **Data:** 2026-12-22
- **Sessão:** S45a
- **Revista em parte:** pela [0044](0044-pagina-desenhada-pelo-plugin.md): só a área
  livre permanece.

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

## Design aprovado (dono, 2026-12-22)

Sem mascote, som nem animação. Cores da paleta, nunca só a cor para informar.

**Passo dentro da página** (vale para formulário e área livre): sem diálogo nem
véu, largura máxima de 720 px; trilha “1 Arquivo ✓ → 2 Opções → 3 Resultado”,
título (quebra em linhas, sem cortar), contexto (arquivo · nº de linhas),
conteúdo com rolagem própria e rodapé com “Cancelar” e “Continuar” (principal).

**Área livre — caixa identificada:** o miolo fica numa superfície própria, borda
de 1 px, raio 10, margem lateral de 12 px, com cabeçalho “Tela do plugin
{nome}” precedido do ícone de extensão, em texto suave. O rodapé fica fora.

| Estado | O que aparece |
|---|---|
| Vazio | “O plugin não mostrou nada nesta tela.” dentro da caixa |
| `read` recusou | aviso com borda de erro e “⚠ {mensagem}” acima do rodapé |
| Tela falhou | a tela sai; na ferramenta, “⚠ A tela do plugin {nome} falhou.” e “A execução parou ({tipo}). Nenhum arquivo foi gravado.”, com “Copiar diagnóstico” e “Executar de novo” |

**Demais telas:**

- Formulário: passo na página; escolha múltipla como botões marcáveis (com ✓),
  “Marcar todas” e “Desmarcar”; “Continuar” desativado enquanto falta resposta.
- Revisão: “Revisar nomes” (título do plugin), pendências primeiro, filtros com
  contagem, busca, edição na linha, ação em lote, páginas de 50; rodapé
  “Cancelar execução” e “Continuar”. Em janela estreita, cada linha vira bloco.
- Grupos (S46): um bloco por grupo, que abre e fecha; “Mesclar” por grupo;
  “Não é o mesmo” / “É o mesmo”; “Continuar (N mesclagem(ns))”.
- Atualizar (S45d): diálogo com tabela “Instalada” × “Do pacote” (versão, autor,
  API, acesso) e a frase de que `data/` é mantida; botão “Atualizar”,
  “Reinstalar” ou “Voltar para a X”, com aviso nos dois últimos casos.

**Confirmações** (o diálogo cobre a janela, inclusive a barra lateral):

| Quando | Título | Texto | Botões |
|---|---|---|---|
| Cancelar | “Descartar o que você preencheu?” | “A execução será cancelada e nenhum arquivo será gravado.” | “Voltar à tela” · “Cancelar execução” |
| Sair pela barra | “Sair desta tela cancela a execução” | “O plugin está esperando sua resposta. Nenhum arquivo será gravado.” | “Continuar aqui” · “Sair e cancelar” |

**Marca na barra lateral:** ponto de 10 px na cor de atenção ao lado do nome do
plugin, com dica e rótulo “Pergunta esperando”; visível na barra estreita.

**Recusadas:** molduras sem fronteira, com divisórias e com faixa lateral; marca
com número ou com texto; confirmações “Não” / “Sim”. **Não testado:** o desenho
em Flet, leitor de tela, teclado completo, toque e pessoas usando.

## Medição (Flet 1.1.4, Linux, 5 mil linhas fictícias)

Segundos até o cliente responder depois do `update()`; não garante o quadro
pintado. Script em `artifacts/spike_s45/`, fora do Git.

| Desenho | Abrir desktop/web | Trocar página | Filtrar | Python |
|---|---|---|---|---|
| Página de 50, campos editáveis | 0,06 / 0,44 | 0,29 / 0,07 | 0,32 / 0,58 | ~45–70 MB |
| Página de 50, leitura | 0,05 / 0,08 | 0,04 / 0,06 | 0,04 / 0,03 | ~45–60 MB |
| `ListView` com as 5 mil editáveis | 2,89 / 3,39 | rolar: 0,43 / 0,58 | 0,67 / 0,80 (limpar: 1,77 / 2,00) | ~115–135 MB |

- A página de 50 sustenta a revisão com edição na linha. As 5 mil de uma vez
  custam ~3 s para abrir e ~0,4 s no servidor a cada `update()`.
- Fechar com uma thread esperando: no desktop dispara `page.on_close` (janela
  fechada por código); no web, `page.on_disconnect` (aba fechada). O host liga
  os dois.
- `theme.restyle` recolore controle vindo de fora que usou cor da paleta
  (conferido num texto, sem tela).

## Consequências

- O plugin que usa a área livre depende da versão do Flet: deve declarar
  `min_app_version`.
- Sem sandbox, como antes: o controle do plugin roda no processo do app.
- O app só desenha as telas a partir da S45b; até lá `ask` falha.
- Revê a 0023 (controle Flet de plugin) e complementa a 0042.

## Adendo (S45b, dono, 2026-12-22)

- **Marca:** a barra lista os plugins (ordem por nome, depois das nativas, sem
  divisão; a lista rola e o rodapé fica fixo; nome em uma linha com reticências;
  no trilho, só o ícone). O ponto fica no **canto do ícone** nas duas larguras, e
  não ao lado do nome.
- **Formulário:** escolha única em rádio até 4 opções, lista suspensa acima.
  `message` sob o contexto. O rodapé diz o que falta: “Falta responder:
  {rótulo}.” ou “Faltam {n} respostas.”.
- Aberto pela barra, “Voltar” leva ao Início; só o item do plugin é destacado.
- Galeria em `artifacts/galeria_s45b/` (fora do Git). Recusadas: ordem única
  com as nativas, rolar só os plugins, atalho “Mais N”, nome em duas linhas,
  iniciais no trilho, destacar também “Plugins”, “Voltar” à página anterior.

## Adendo (S45c, dono, 2026-12-22): revisão em tabela

- **Filtros:** um botão por opção da coluna de ação (a da pendência primeiro),
  “Em branco” (algum texto editável vazio), “Editadas” e “Todas”, com contagem
  da tabela inteira; quebram em linhas; “{n} no filtro” ao lado.
- **Lote:** faixa só com linha marcada: “{n} selecionada(s) · {coluna}:”, lista
  suspensa e “Aplicar”; “Selecionar as {n} do filtro” e “Limpar seleção”.
- **Busca:** dica “Buscar na tabela”; espera 300 ms.
- **Continuar com pendências:** confirmação “Ainda há {n} linhas pendentes” /
  “Elas seguem como estão para o plugin.” / “Voltar à tela” · “Continuar assim
  mesmo”.
- **Colunas:** “Linha” (posição de 1 em diante) antes dos dados; editável com ✎.
- **Medidas:** passo de até 1200 px; trilha mostrada; vira bloco com menos de
  600 px de área de tabela; antes disso, rolagem lateral se faltar largura.
- **Vazio:** ícone, frase e “Limpar busca e filtro” (“Nenhuma linha com essa
  busca e esse filtro.”); sem linhas, “O plugin não trouxe nenhuma linha para
  revisar.”, sem busca, filtros nem botão.
- Galeria em `artifacts/galeria_s45c/` (fora do Git). Recusadas: só o filtro da
  pendência; lista suspensa de filtros; um botão de lote por opção; “Vazios” e
  “Sem {coluna}”; aviso no rodapé, “Continuar” livre ou travado; sem a coluna
  “Linha”; 720 px ou largura toda; sem trilha; bloco em 700 ou 900 px.

**Conferência no app (`--web`, 5 mil linhas fictícias):** abrir a revisão até
~2 s, filtro e página até ~1 s, busca até ~2 s. Tempos aproximados, lidos por
capturas com o painel do navegador oculto. Em janela de 500 px com a faixa de
lote, sobra pouca altura para as linhas (pendência).

## Adendo (S46, dono, 2026-12-22): confirmação de grupos

- **Muitos grupos:** páginas de até 50 linhas com grupos inteiros; grupo maior
  continua na página seguinte, com o título e “(continuação)”; a paginação só
  aparece com mais de uma página.
- **Busca e filtros:** “Buscar nos grupos” (espera 300 ms, todas as colunas, sem
  acento nem maiúscula); “Todos”, “Para mesclar” e “Separados”, com contagem da
  tela inteira; “Mesclar todos” / “Nenhum”, que com busca ou filtro viram
  “Mesclar mostrados (n)” / “Desmarcar mostrados (n)”, desativados com zero.
  Sem resultado: “Nenhum grupo com essa busca e esse filtro.” e “Limpar busca e
  filtro”.
- **Bloco:** todos abertos no início; sem número de linha (a posição só entra no
  nome para leitor de tela).
- **Medidas:** passo de até 720 px; com menos de 600 px de área, cada linha vira
  bloco com rótulo em cada valor; antes disso, rolagem lateral se faltar largura,
  como na revisão.
- **Sem grupos:** “Nada para juntar nesta planilha.” e “Continue para gerar o
  resultado sem mesclagens.”, sem busca nem filtros; a `message` do plugin segue.
- **Plugin de exemplo:** “Três telas (exemplo)”, ícone `extension`; formulário
  “O que conferir” / “Coluna com o nome”; revisão “Revisar nomes” / “Ajuste o que
  precisar. Os nomes pendentes aparecem primeiro.”; grupos “Nomes iguais” /
  “Marque os grupos que são a mesma pessoa ou empresa.”.
- Galeria em `artifacts/galeria_s46/` (fora do Git). Recusadas: páginas sem
  busca; só as ações em massa; lista com “Mostrar mais”; blocos fechados ou
  abertos só os não sugeridos; 1200 px; número da posição; tabela rolando em
  janela estreita e bloco sem rótulos; outros textos de vazio e de exemplo.

**Conferência no app (`--web`, 5 mil linhas em 2.500 grupos fictícios):** abrir a
tela entre 0,3 e 1,5 s; página e “Mesclar todos” ~0,25 s; ações num grupo abaixo
de 1 s; busca e filtros em até 3 s. Tempos aproximados, lidos por capturas com o
painel do navegador oculto. Dentro do cartão o texto suave é `SUBTLE_TEXT`
(`MUTED` não se lia no Dracula) e o rótulo “Mesclar” travado apaga.

## Adendo S59 — a espera entre uma tela e a próxima

Ao “Continuar”, o passo some e a página aparecia por trás até a próxima
pergunta. Agora o passo fica montado; a próxima tela o substitui, e fim, erro ou
cancelamento o fecham.

- **Aviso:** acima do rodapé, o andamento que o plugin informa (`stage`,
  `file_started`, `file_done`, com “etapa · 640 de 1.200” e barra cheia na
  fração). Sem informação, “Trabalhando…” e barra indeterminada. Contagem
  completa volta a indeterminada.
- **Quando:** 0,3 s depois da resposta; resposta mais rápida não mostra nada.
- **Tela:** só o “Continuar” apaga; o miolo não muda.
- **“Cancelar”:** confirma com o texto de sempre e cancela a execução. A
  confirmação fecha sozinha se a execução acabar antes.
- **Acessibilidade:** o leitor de tela anuncia a etapa, não a contagem; com menos
  movimento, a barra indeterminada dá lugar só ao texto.
- **Sem mudar o contrato:** usa os `ProgressEvent` de hoje, via
  `ResultPanel.on_progress`.
- Recusadas: nada mudar; texto no rodapé; anel no botão; barra sem andamento;
  aviso na hora ou após 1 s; tela igual ou miolo apagado; outro texto de
  cancelamento ou cancelar direto. Galeria em `artifacts/galeria_s59/` (fora do
  Git).

## Adendo (S65, dono, 2026-12-25): nome do plugin ao voltar versão

- **Título:** “Voltar a versão de {nome}?”, no lugar de “Voltar para uma versão
  mais antiga?”. O aviso em vermelho, a tabela e o botão “Voltar para a X” não
  mudam.
- **Nome longo** (até 80 caracteres): aparece inteiro, quebrando em linhas.
- Recusadas: a frase antiga com o nome; o número da versão no título; o nome só
  no aviso ou em linha própria; cortar o título na 2ª linha.
- Galeria em `artifacts/galeria_s65/` (fora do Git).

## Adendo S66

Exceção em controle da área livre, ou em diálogo aberto por ela, vale como “Tela
falhou”: a tela sai e só o tipo é registrado. Depois da resposta, só a tela sai e
a execução segue. Mecanismo e página: adendo S66 da [0044](0044-pagina-desenhada-pelo-plugin.md).

# ADR 0042 — Telas declarativas de plugin (API 2.3) e atualização

- **Status:** aceita
- **Data:** 2026-12-22
- **Sessão:** S44
- **Revista em parte:** pela [0044](0044-pagina-desenhada-pelo-plugin.md): as telas
  prontas saíram.
- **Adendo (S45a):** a [0043](0043-telas-hibridas-de-plugin.md) acrescenta a área
  livre, em que o plugin desenha em Flet, e `PendingAsk.fail`.

## Contexto

O plugin Deduplicar clientes precisa perguntar ao usuário depois de ler a
planilha. As opções do manifesto saem antes da leitura, e a
[0023](0023-contrato-de-plugins.md) recusa controle Flet vindo do plugin.

## Decisão

1. **Telas como dados.** `request.ui.ask(tela)` recebe `FormScreen`,
   `ReviewScreen` ou `GroupsScreen` e devolve a resposta correspondente. O host
   desenha; o plugin não importa Flet.
2. **Bloqueio na thread do `run`.** A espera acaba com a resposta, o
   cancelamento ou a tela fechada. Fechar a tela cancela a execução:
   `AskCancelled` no plugin e, se ele não a tratar, execução cancelada.
3. **Validação antes de soltar a espera.** Resposta inválida não chega ao
   plugin. Erros citam chave, linha e grupo, nunca o valor; os campos com
   células ficam fora do `repr`.
4. **API 2.3.** `request.ui` só vale com `api_version = "2.3"`. Abaixo disso, ou
   num host sem tela, `ask` falha na hora com `ui_unavailable`.
5. **Teste sem tela.** `ScriptedUI` entrega respostas em ordem, com a mesma
   validação.
6. **Atualizar preserva `data/`.** Só com confirmação (`replace=True`). `data/`
   é copiada, a versão antiga fica guardada até a nova estar no lugar e volta se
   algo falhar. Versão igual ou mais antiga é permitida, com aviso na tela.

## Consequências

- O app não deve atualizar um plugin em execução: o que ele gravar em `data/`
  depois da cópia se perde. A tela da S45 garante isso e descarta o código em
  cache (`PluginLoader.forget`).
- A atualização precisa de espaço para duas cópias de `data/`. No Windows,
  arquivo aberto na versão antiga impede a troca, e ela continua.
- Plugins 2, 2.1 e 2.2 seguem iguais: `ui` é o último campo do request, com
  padrão.
- Voltar à tela anterior não existe.
- O desenho das telas entra no app na S45 e na S46; até lá `ask` falha no app.
- Quem desenhar as telas precisa chamar `close()` ao fechar a janela ou a
  sessão, senão a thread fica presa.
- Complementa a [0023](0023-contrato-de-plugins.md) e a
  [0035](0035-api-2-1-e-primeira-aba.md).

## Adendo (S48) — salvar `data/`, guia e plugin com erro

- **Cópia:** `backups/<pasta>-<AAAAMMDD-HHMMSS>/` na pasta do app, com `data/` e
  `backup.json` (`id`, `name`, `version`, `saved_at`); nome repetido ganha `-2`.
  Só aparece completa e não altera o plugin. Plugin em uso não salva, e a página
  dele fica travada durante a cópia. Restaurar é o formato que a futura tela de
  cópias vai ler (backlog).
- **Cabeçalho:** cartão abaixo do texto com “API de plugins X.Y” e o botão suave
  “Como criar um plugin” (ícone de link externo). Se o navegador não abrir, o
  aviso mostra o endereço sem `https://`.
- **Cartões:** disquete na fileira (apagado sem dados, com a dica “Este plugin
  não tem dados”); o resultado aparece dentro do cartão. O cartão com erro ganha
  “Remover” (só se o nome da pasta for um id) e “Salve os dados antes de
  remover.” quando há dados.
- **Instalar sobre um com erro:** janela “Não dá para atualizar”, com “Salvar
  dados” só quando há dados; sem dados, não fala deles.
- **Recusado na galeria:** botão contornado ou chip para o guia; botão com texto
  ou linha própria para salvar; aviso na página ou em janela para o resultado.
  Regra do projeto: nada clicável com cara de hiperlink puro.

## Adendo (S63) — substituir o plugin com erro

Revê “Instalar sobre um com erro” do adendo S48.

- **Começo:** só “Instalar plugin”. Pacote com o `id` de uma pasta com erro abre
  “Substituir o plugin com erro?” (“Cancelar” / “Substituir”).
- **Janela:** “O plugin instalado (versão X) não abre:” (versão do
  `install.json`; sem ela, sem o parêntese), `código · motivo`, aviso de versão
  mais antiga quando for o caso, resumo e permissões do pacote, “Os dados que o
  plugin guardou (data/) são mantidos.” (só com dados) e o aviso de confiança.
  Ícones de erro e de aviso em vermelho, texto na cor comum, pelo contraste.
- **Dados:** só mantidos, sem cópia automática.
- **Cartão com erro:** “Para trocar, use “Instalar plugin” com o pacote novo.” e,
  com dados, “Salve os dados antes de remover.”.
- **Sucesso:** “Nome X instalado no lugar da versão com erro.” e, com dados,
  “Os dados foram mantidos.”. **Falha:** a mensagem de instalação de sempre.
- **Recusas:** link ou junction segue em “Não dá para atualizar”, só com
  “Fechar”; plugin em uso espera. Vale o nome da pasta, não o `id` do manifesto
  antigo. Pasta que quebra depois da confirmação abre a janela, não troca sozinha.
- **Recusado na galeria:** janela curta ou comparação lado a lado; “Atualizar”
  ou “Instalar por cima”; cópia automática ou caixa para escolher; botão no
  cartão; a frase de sucesso comum; falha com frase extra.


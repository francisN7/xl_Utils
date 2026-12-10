# ADR 0040 — Design do Converter PDF para XLSX e ordem das ferramentas

- **Status:** aceita
- **Data:** 2026-12-10
- **Sessão:** S42d

## Contexto

Ferramenta nova pede galeria e aprovação do dono antes do código da tela
(regras de design 1.2). O layout das ferramentas e o tema já estavam aprovados;
a galeria tratou só do que era novo.

## Decisão

- Ícone `DOCUMENT_SCANNER`; descrição “Transforma PDF, foto ou documento
  escaneado em planilha editável.”
- Nota da ferramenta: “PDF com texto, escaneado ou misto e imagens. Páginas
  emendadas sem repetir o cabeçalho; o resto vai para a aba TEXTO.” Fica onde o
  layout já põe a nota, no cartão de entrada.
- Resultado com números em destaque: linhas, páginas, por OCR e sem conteúdo,
  sempre os quatro; no lote, a soma.
- Nada encontrado: mensagem direta, “<arquivo> não tem conteúdo que dê para ler.”
- O aviso de PDF escaneado do Extrair CNJs indica a ferramenta nova.
- Ferramentas nativas em ordem alfabética no Início e na sidebar.
- Sem mascote, movimento ou imagens.

## Recusadas

Ícones de tabela, PDF e grade; descrições técnica e curta; resumo numa linha e
mapa das páginas; dica do que tentar quando nada é encontrado; passo a passo ou
botão no aviso do CNJ; ferramenta nova por último ou ao lado do CNJ.

## Consequências

- Ferramenta nova entra na posição alfabética, não no fim.
- Separar os plugins visualmente, abaixo das nativas, ficou no backlog.
- Não testado com usuários nem no desktop; conferido no `--web`.

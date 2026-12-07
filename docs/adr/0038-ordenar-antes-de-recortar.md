# ADR 0038 — Ordenar antes de recortar: por aba, com chave derivada

- **Status:** aceita
- **Data:** 2026-12-07
- **Sessão:** S39

## Contexto

O Recortar divide cada aba em blocos na ordem do arquivo. Para que cada recorte
saia agrupado (por data, por valor, por cliente), o dono pediu uma ordenação
antes da divisão. Toda ferramenta lê pelo `all_str`, então as células chegam
como texto: “1.000,00” e “31/12/2024” não ordenam certo como texto, mas
converter e gravar mudaria o arquivo do usuário. Abas diferentes podem ter
colunas diferentes, e cada aba já é recortada à parte.

## Decisão

1. **Chave derivada, valor intacto.** `core/tools/sort.sort_frame` calcula, por
   coluna, uma chave conforme o tipo escolhido e só reordena as linhas; a
   célula gravada continua o texto lido.
   - Texto: sem diferença de maiúsculas nem acentos.
   - Número: `1.234,56`, `1234,56`, `1234.56`, `1,234.56`, `R$` opcional; só
     ponto no formato de milhar (`1.234`) é milhar, como no Brasil.
   - Data BR (`dd/mm/aaaa`) e EUA (`mm/dd/aaaa`), separador `/`, `-` ou `.`;
     ISO `aaaa-mm-dd` vale nas duas; ano com 2 dígitos: 00–68 → 2000, 69–99 →
     1900. Hora e data impossível não convertem.
2. **Sem chave vai para o fim.** Vazios e não convertidos ficam depois dos
   válidos nos dois sentidos, na ordem original, e o painel e o log mostram a
   contagem. Ordenação estável: empate mantém a ordem do arquivo.
3. **Por aba.** Cada aba marcada tem até 3 prioridades (coluna, tipo, sentido);
   a UI escolhe a aba num menu e o botão “Copiar para as outras abas” repete a
   ordem pelo nome da coluna onde ela existe. Aba sem prioridade não é
   ordenada. As colunas vêm de `read_headers` (sem ler os dados).

## Consequências

- O arquivo gravado é o mesmo de antes, só com as linhas em outra ordem.
- Uma coluna que sumiu do arquivo entre a escolha e o Executar é ignorada, com
  aviso no log.
- Ordenar em outras ferramentas, filtros e data com hora ficam de fora; entram
  em sessão própria se o dono pedir.

## Adendo — data nativa do Excel (S41a)

A data gravada como data no xlsx chega do pipeline do `all_str` como
`aaaa-mm-dd 00:00:00`, e o ISO exigia o fim logo após o dia: nenhuma data
nativa convertia e a ordenação por data não fazia nada. O ISO passa a aceitar
exatamente o sufixo ` 00:00:00`. Hora diferente de zero, hora sem segundos e
hora junto de data curta (`01/03/2024 00:00:00`) continuam sem converter: a
decisão de não ordenar por hora digitada fica de pé.

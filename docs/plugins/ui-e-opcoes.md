# UI declarativa e opções

Por padrão o plugin não desenha a tela. O manifesto declara **quais arquivos**
e **quais opções** a ferramenta aceita, e o host monta a página com o mesmo
`ToolLayout` das ferramentas nativas. Isso mantém tema, espaçamento, prévia, log
e salvamento consistentes, e evita acoplar o plugin à versão do Flet. As
exceções são a [página própria](#página-própria-ui-page) e a área livre de
`request.ui` (ADR 0043, em [`api.md`](api.md)).

## O que o host monta

1. Cabeçalho com `name` e `description`.
2. O seletor de arquivos (genérico ou slots nomeados) e, abaixo, os chips de
   abas, salvo com `first_sheet_only`.
3. A dica `note`, se houver.
4. Os controles de `[[options]]`, na ordem do manifesto.
5. O botão de executar, o painel de resultado e o log.

A ordem dos controles é a ordem das tabelas no TOML. Layout livre, abas
internas e botões extras só existem na [página própria](#página-própria-ui-page).

## Arquivos: genérico ou nomeado

### Seletor genérico

```toml
[ui]
multiple_files = true
default_all_sheets = true
```

- `multiple_files = false` mostra um arquivo; `true` mostra uma lista.
- `default_all_sheets = true` marca todas as abas dos livros selecionados. Sem
  ele, vale a [marcação inicial](#marcação-inicial-das-abas).
- Se o plugin não declarar `[[ui.inputs]]`, o seletor genérico aparece.
- Os arquivos chegam em `request.files`; as abas, em `request.sheets`.
  `request.reader.read(path)` já devolve só as abas marcadas.

### Slots nomeados

Use quando cada arquivo tem um papel fixo:

```toml
[ui]
multiple_files = false
default_all_sheets = false

[[ui.inputs]]
key = "agenda"
label = "AGENDA"
required = true

[[ui.inputs]]
key = "financeiro"
label = "FINANCEIRO"
required = true
```

- Até 8 slots.
- `key` é o nome usado em `request.inputs["agenda"]`; `label` é o texto da tela.
- `required = false` permite executar sem aquele arquivo; o valor ausente não
  entra no mapping.
- Com slots nomeados, o seletor genérico não aparece e `multiple_files` deve ser
  `false`.
- Os chips de abas aparecem abaixo dos slots, um grupo por arquivo com o rótulo
  do slot. As abas marcadas chegam em `request.sheets`, pela chave `Path`, e
  `request.reader.read(path)` respeita essa seleção.
- A seleção inicial segue a [marcação inicial](#marcação-inicial-das-abas).

### Marcação inicial das abas

- Com `default_all_sheets = true`, todas as abas de todos os arquivos.
- Sem ele, quando as abas são lidas: um arquivo só marca todas; dois ou mais
  marcam a primeira de cada.
- Um arquivo que continua na lista mantém as marcas que já tinha.
- Por isso o resultado depende da ordem de anexar: anexar A e depois B deixa A
  com todas as abas (marcadas quando estava só) e B só com a primeira; na ordem
  inversa, é B que fica com todas. `default_all_sheets = true` evita isso.

### Só a primeira aba: `first_sheet_only`

```toml
[plugin]
api_version = "2.1"

[ui]
first_sheet_only = true
```

- Para o plugin que lê sempre e só a primeira aba de cada arquivo.
- O host marca só a primeira aba, esconde os chips e `request.reader.read(path)`
  devolve só ela, mesmo com `all_sheets=True`. Arquivo que não veio da tela
  (tabela em `data_dir`) volta inteiro.
- Exige `api_version = "2.1"` e não pode vir junto com `default_all_sheets`.

### Chips de abas e `all_sheets`

- Os chips aparecem sempre, menos com `first_sheet_only`.
- O que estiver marcado vai em `request.sheets` e limita
  `request.reader.read(path)`.
- `read(path, all_sheets=True)` ignora a marcação; os chips continuam na tela.

Usos:

- Buscar só no marcado com `read(path)` e gravar o livro inteiro com
  `all_sheets=True`, avisando no `[ui] note` (caso do plugin Vínculo).
- Tudo marcado, com o usuário podendo tirar: `default_all_sheets` + `read(path)`.
- `first_sheet_only` tira as outras abas também da saída.

Não há opção para esconder os chips. Quando rever (seria um campo novo, com
`api_version` nova e galeria de design):

- **Vale** se surgir um plugin que só lê com `all_sheets=True` e nunca usa a
  seleção: o chip não faz nada e engana quem usa.
- **Não vale** se a seleção muda alguma coisa (caso do Vínculo) ou se um campo
  atual já resolve.

### Ícone do cartão: `icon`

```toml
[plugin]
api_version = "2.2"

[ui]
icon = "table_chart"
```

- Cada plugin válido vira um cartão no Início; `icon` escolhe o ícone dele.
- O valor é o nome de um ícone Material em minúsculas, com `_` (o mesmo de
  `ft.Icons.TABLE_CHART`, escrito `table_chart`). Sem o campo, ou com um nome
  que o Flet não conhece, o cartão usa `extension`; o `check` avisa.
- Exige `api_version = "2.2"`.

## Página própria: `[ui] page`

```toml
[plugin]
api_version = 3
min_app_version = "0.6.1"
dependencies = ["pandas", "flet"]

[ui]
page = "main:page"
```

`page` desenha o **corpo** da página em Flet (ADR 0044). O app continua dono do
título, de “Voltar”, de “Executar”/“Cancelar”, dos anexos e abas, do resultado,
de salvar e do log. Exemplo completo em
[`exemplos/com-pagina/`](exemplos/com-pagina/plugin.toml).

- `page` é `modulo:funcao` em `lib/`, exige `api_version = 3` e não convive com
  `[[options]]`. `[[ui.inputs]]`, `multiple_files`, `first_sheet_only`,
  `default_all_sheets`, `note` e `icon` continuam valendo.

```python
from xl_utils.shared.plugins.api import PageContext, PageView


def page(ctx: PageContext) -> PageView:
    def read():
        return {"modo": "resumo"}  # chega em request.options

    body = ctx.split(
        ctx.card("1. Entrada", ctx.attachments),
        ctx.card("2. Resultado", ctx.result),
    )
    return PageView(body, read)
```

### O que `ctx` entrega

Os valores são lidos na hora.

| Nome | O que é |
|---|---|
| `palette` | token → cor do tema atual, como `"MUTED"` |
| `width` | largura do corpo, em pixels; o app não avisa quando a janela muda |
| `inputs` | chave de `[[ui.inputs]]` → `Path`, só dos anexados |
| `files` | todos os arquivos anexados |
| `attachments` | controle com os anexos, as abas e a `note`, sem cartão |
| `result` | controle do painel de resultado, com prévia e salvar, sem cartão |
| `card(titulo, controle)` | o cartão das nativas; o título e o número são seus |
| `split(esquerda, direita)` | duas colunas com rolagem própria, empilhadas abaixo de 700 px de janela; cada lado aceita um controle ou uma lista |

`page()` **precisa ler** `ctx.attachments` e `ctx.result`; sem isso a página é
recusada. Eles podem ficar numa tela interna ainda oculta. O modelo dividido é
opcional: sem `split`, o corpo não ganha rolagem do app, então ponha a sua.

### `PageView(control, read, changed=None)`

- `control`: o corpo.
- `read()`: chamada no “Executar” e no “Executar de novo”; devolve um mapeamento
  com chaves de texto, que chega em `request.options`. O app não confere os
  valores nem os põe no diagnóstico. `ValueError` mostra “Confira a seleção” com a
  sua mensagem, que também vai para o log: **não ponha valor de célula nela**.
  Outra exceção, ou um retorno que não é mapeamento, mostra só o tipo do erro.
  Se o resultado está numa tela oculta, mostre-a aqui.
- `changed()`: chamada quando um anexo ou a marcação de abas muda. O app
  reenvia o corpo depois dela.

`page`, `read` e `changed` rodam na thread da UI: nada pesado nelas.

### Navegar e tema

- Troque de tela interna pelo `visible` dos seus blocos. Mantenha
  `attachments` e `result` sempre na árvore: controle fora dela não acompanha a
  troca de tema.
- Use as cores de `ctx.palette`; o app as troca junto com o tema.

### Erros da página

Falha ao importar ou montar, ou antes de executar em `changed` ou num controle
que o Flet recusa, troca o corpo por um aviso com o **tipo** do erro, desliga “Executar” e mantém “Voltar”.
A mensagem da exceção nunca aparece, porque pode ter conteúdo de célula. A página
fica guardada: o erro só some ao reinstalar o plugin ou reabrir o app.

Os manipuladores dos seus controles (`on_click`, `on_change`, também em diálogo
aberto por você) seguem a mesma regra: só o tipo aparece. Antes de executar, a
página inteira vira o aviso; depois, o aviso entra no lugar da sua parte, o
resultado fica e “Executar” e os anexos desligam (vale também para `changed`). Na área livre, a tela sai como
em “Tela falhou”. O que você dispara por fora (`run_task`, `create_task`,
`run_thread`) não passa por aqui: a mensagem sai no terminal. Trate os erros ali.

## Opções

```toml
[[options]]
key = "modo"
label = "Modo"
type = "choice"
default = "resumo"
choices = ["resumo", "detalhado"]
help = "Detalhado mantém uma linha por registro."
```

- Até 20 opções; `key` único e estável (é a chave em `request.options`).
- A ordem no TOML é a ordem na tela.
- `label` é exibição; `help` vira dica curta.
- O host valida o valor antes de chamar `run`; o plugin recebe o tipo já
  convertido.

### Tipos

| `type` | Controle | Valor em `request.options` | Regras |
|---|---|---|---|
| `text` | campo de texto | `str` | até 500 caracteres; default `""` |
| `int` | campo numérico | `int` | `min`/`max` opcionais; default `0` |
| `bool` | caixa de seleção | `bool` | default `false` |
| `choice` | lista suspensa | `str` | `choices` obrigatório, 2–50 itens; `default` obrigatório e presente na lista |

- `choices` só vale em `choice`; `min`/`max` só em `int`.
- O campo `int` da página só aceita digitar números, sem o `-`: não dependa de
  valor negativo digitado.
- `default` de `int` precisa caber em `min`/`max`.
- `choices` não aceita itens vazios, repetidos ou com mais de 60 caracteres.
- `text` não tem `choices`; o limite de 500 é fixo na API 2.

## Exemplo de página completa

```toml
[plugin]
id = "autor.resumo"
name = "Resumo"
version = "1.0.0"
api_version = 2
entrypoint = "main:run"
description = "Gera um resumo a partir de uma planilha."

[ui]
multiple_files = false
default_all_sheets = true
note = "A primeira linha é usada como cabeçalho."

[[ui.inputs]]
key = "origem"
label = "Planilha de origem"
required = true

[[options]]
key = "modo"
label = "Modo"
type = "choice"
default = "resumo"
choices = ["resumo", "detalhado"]

[[options]]
key = "limite"
label = "Máximo de linhas"
type = "int"
default = 100
min = 1
max = 10000
```

Nesse exemplo, `request.inputs["origem"]` é a planilha, `request.sheets` traz as
abas marcadas e `request.options` chega como
`{"modo": "resumo", "limite": 100}`.

## O que não existe

- Nas `[[options]]`: opções condicionais, visibilidade dinâmica ou dependência
  entre campos. Para isso, use a [página própria](#página-própria-ui-page).
- Filtros de extensão por slot, arrastar e soltar ou múltiplos slots do mesmo
  tipo.
- Trocar o título, o “Executar” ou o painel de resultado.
- Aviso de redimensionamento da janela ao plugin.
- Internacionalização: os rótulos são os do manifesto, em PT-BR.

Para perguntar algo durante a execução, use a área livre de `request.ui`
(API 2.3, em [`api.md`](api.md)), que não muda a página.

## Erros de UI

Um manifesto com `multiple_files = true` e slots nomeados, `choice` sem
`default`, `choices` repetido, `min > max`, `key` duplicado ou tipo desconhecido
é recusado inteiro com `manifest_invalid` ou `duplicate_option` antes de
qualquer instalação. Veja a tabela de erros em
[`manifesto.md`](manifesto.md).

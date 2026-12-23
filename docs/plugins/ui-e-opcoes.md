# UI declarativa e opções

O plugin não desenha a tela. O manifesto declara **quais arquivos** e **quais
opções** a ferramenta aceita, e o host monta a página com o mesmo `ToolLayout`
das ferramentas nativas. Isso mantém tema, espaçamento, prévia, log e
salvamento consistentes, e evita acoplar o plugin à versão do Flet. A exceção é
a área livre de `request.ui` (ADR 0043, em [`api.md`](api.md)).

## O que o host monta

1. Cabeçalho com `name` e `description`.
2. O seletor de arquivos (genérico ou slots nomeados) e, abaixo, os chips de
   abas, salvo com `first_sheet_only`.
3. A dica `note`, se houver.
4. Os controles de `[[options]]`, na ordem do manifesto.
5. O botão de executar, o painel de resultado e o log.

A ordem dos controles é a ordem das tabelas no TOML. Não existe layout livre,
abas internas, gráficos ou botões extras na API 2.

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

## O que não existe na API 2

- Controles Flet personalizados na página (só na área livre de `request.ui`).
- Opções condicionais, visibilidade dinâmica ou dependência entre campos.
- Filtros de extensão por slot, arrastar e soltar ou múltiplos slots do mesmo
  tipo.
- Abas internas, gráficos, botões extras ou ações próprias na página.
- Internacionalização: os rótulos são os do manifesto, em PT-BR.

Esses itens exigem uma versão nova da API; não tente contornar com código na
função `run`. Para perguntar algo durante a execução, use as telas de
`request.ui` (API 2.3, em [`api.md`](api.md)), que não mudam a página.

## Erros de UI

Um manifesto com `multiple_files = true` e slots nomeados, `choice` sem
`default`, `choices` repetido, `min > max`, `key` duplicado ou tipo desconhecido
é recusado inteiro com `manifest_invalid` ou `duplicate_option` antes de
qualquer instalação. Veja a tabela de erros em
[`manifesto.md`](manifesto.md).

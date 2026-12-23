# A API do plugin

O host chama uma função só:

```python
def run(request: PluginRequest) -> PluginResult: ...
```

Ela roda **fora da UI thread**, no mesmo processo do app. O plugin não importa
Flet (só na [área livre](#perguntar-ao-usuário-requestui)), não abre diálogo, não imprime e não chama `sys.exit`; ele recebe dados,
faz o trabalho e devolve tabelas. A página é montada pelo host a partir do
manifesto.

## `PluginRequest`

Importe de `xl_utils.shared.plugins.api`:

| Campo | Tipo | O que é |
|---|---|---|
| `files` | `tuple[Path, ...]` | arquivos escolhidos: os do seletor genérico, na ordem da tela, ou os dos slots, na ordem do manifesto |
| `inputs` | `Mapping[str, Path]` | slots nomeados de `[[ui.inputs]]`, por `key` |
| `sheets` | `Mapping[Path, tuple[str, ...]]` | abas marcadas para cada arquivo |
| `reader` | `WorkbookReader` | lê planilhas pelo pipeline das nativas; veja abaixo |
| `options` | `Mapping[str, object]` | opções já convertidas para `str`, `int` ou `bool` |
| `log` | `RunLog` | log canônico da execução |
| `progress` | `ProgressReporter` ou `NullReporter` (mesmos métodos) | marcos ao vivo da barra |
| `cancel` | `CancelToken` | pedido cooperativo de parada |
| `data_dir` | `Path` | pasta `data/` do plugin, criada e persistente |
| `plugin_dir` | `Path` | raiz instalada do plugin; trate como somente leitura |
| `app_version` | `str` | versão do xl_Utils em execução |
| `ui` | `PluginUI` | perguntas ao usuário no meio do `run` (API 2.3); veja abaixo |

Com `[[ui.inputs]]`, o seletor genérico não aparece; `inputs` diz qual arquivo
está em cada slot. `sheets` cobre os arquivos escolhidos nos dois modos, com as abas que
o usuário deixou marcadas nos chips; abas não se aplicam a formatos que não são
planilha. Com `first_sheet_only` (API 2.1), `sheets` traz só a primeira aba.

## Ler planilhas: `request.reader`

Leia planilhas sempre pelo `reader`, não com `pd.read_excel`. Ele usa o mesmo
pipeline das ferramentas de planilha: tudo como texto (zeros à esquerda e
quebras de linha preservados), sem emojis, com tipo real detectado e reparo de
CSV. Lê `.xlsx`, `.xlsm`, `.xls`, `.csv`, `.html` e `.htm`, inclusive a cópia
local de uma planilha aberta do Drive, que chega como `Path` igual à do
computador.

```python
frames = request.reader.read(path)                   # só as abas marcadas
livro = request.reader.read(path, all_sheets=True)   # todas as abas
```

- Volta `dict[str, DataFrame]` na ordem do livro. CSV vira a aba `Planilha1`;
  cada tabela HTML vira `PáginaN`.
- Sem `all_sheets`, valem as abas de `request.sheets[path]`. Um arquivo que
  não veio da tela (por exemplo, uma tabela em `data_dir`) volta inteiro.
- Com `first_sheet_only` no `[ui]`, arquivo vindo da tela volta só com a
  primeira aba, mesmo com `all_sheets=True`.
- Os chips de abas continuam na tela com `all_sheets=True`: ver
  [Chips de abas e `all_sheets`](ui-e-opcoes.md#chips-de-abas-e-all_sheets).
- Cada arquivo é lido uma vez por execução; as chamadas seguintes saem do
  cache. Cada chamada devolve um dicionário novo: alterar os DataFrames não
  muda a próxima leitura.
- Na primeira leitura de cada arquivo, o `reader` mostra "Lendo
  <arquivo>" na barra e registra "<arquivo>: N aba(s)" no log.
- Arquivo ilegível, mesmo após o reparo, levanta `ReadError` (importe de
  `xl_utils.shared.plugins.api`). Sem tratar, o host mostra "Não foi possível
  ler a planilha"; um plugin de lote pode capturar e seguir para o próximo.
- Seleção vazia ou aba inexistente levanta `ValueError` e o host mostra
  "Confira a seleção".
- A leitura não é interrompível e o `reader` não olha `request.cancel`:
  confira o cancelamento entre arquivos. Use o `reader` de uma thread só.

## `PluginResult`

| Campo | Tipo | Padrão | O que é |
|---|---|---|---|
| `frames` | `Mapping[str, DataFrame]` | `{}` | tabelas de resultado; a chave vira o nome da aba na prévia |
| `message` | `str` | `""` | resumo curto exibido no cartão |
| `save_items` | `tuple[SaveItem, ...]` | `()` | livros opcionais para a ação de salvar |

`SaveItem` vem de `xl_utils.core.save` e tem `suggested_name`, `sheets` e
`output_dir`. Na dúvida, devolva só `frames` e `message`: o host monta a prévia
e a gravação como faz nas ferramentas nativas.

Recomendação: devolva células como texto, preservando quebras de linha, para
ficar igual ao pipeline das ferramentas de planilha. A prévia aceita outros tipos,
mas texto é o mais previsível.

## Log, progresso e cancelamento

Use o log para o que deve ficar no diagnóstico:

```python
request.log.info("Lendo 3 arquivos")
request.log.warning("Aba vazia ignorada")
request.log.success("Resumo pronto")
```

Use o progresso para o que aparece ao vivo:

```python
request.progress.start(len(request.files))
request.progress.file_started(path.name)
# ... trabalho ...
request.progress.file_done(path.name)
request.progress.finish()
```

O host costuma chamar `start` e `finish`; o plugin chama `file_started`,
`file_done` e, se quiser, `stage(text)`. `progress.note(request.log, text)`
registra no log e mostra ao vivo ao mesmo tempo.

Nunca registre conteúdo de célula no log ou no progresso. Nomes de arquivo,
aba e coluna bastam para o diagnóstico.

Cancelamento é cooperativo:

```python
for path in request.files:
    if request.cancel.cancelled:
        break
    ...
```

O host sinaliza `request.cancel.cancelled`; o plugin decide onde parar. Devolva
o que já produziu e uma mensagem curta; não chame `sys.exit`.

## Perguntar ao usuário: `request.ui`

Exige `api_version = "2.3"`. `request.ui.ask(tela)` espera e devolve a
resposta; chame quantas vezes precisar. O app desenha o formulário, a revisão, os
grupos e a área livre a partir da 0.6.0. Nas telas prontas,
`"2.3"` basta: o app 0.5.0 vai até a API 2.2 e recusa o plugin com
`unsupported_api`. No formulário, texto vazio é resposta válida; número vazio e
escolha sem marca travam o “Continuar”. O exemplo
[`exemplos/tres-telas`](exemplos/tres-telas) passa pelo formulário, pela revisão e
pelos grupos.

Além das telas prontas há a **área livre**, `CustomScreen(title, build,
message)`, em que o plugin desenha o miolo em Flet (ADR 0043). O app põe o
título, “Cancelar” e “Continuar”.

- `build(context)` devolve `CustomView(control, read)`; `context` tem `palette`
  (token → cor do tema atual) e `width`.
- “Continuar” chama `read()`; o resultado chega em `CustomAnswer.value`.
  `ValueError` mostra a mensagem e mantém a tela: não ponha valor de célula nela.
- `build` e `read` rodam na thread da UI: nada pesado neles.
- Declare `min_app_version`: a tela depende da versão do Flet do app.
- `ScriptedUI` aceita `CustomAnswer` e não chama `build`: teste `read` à parte.

| Tela | Resposta |
|---|---|
| `FormScreen(title, fields, message)` | `FormAnswer.values[key]` |
| `ReviewScreen(title, columns, rows, message, pending)` | `ReviewAnswer.rows` |
| `GroupsScreen(title, columns, groups, message)` | `GroupsAnswer.decisions` |

- `FormField(key, label, kind, choices, multiple, default, help)`: `kind` é
  `text`, `int`, `bool` ou `choice`. Para escolher colunas da planilha, use
  `choice` com os nomes em `choices`; com `multiple=True` a resposta é uma tupla
  com ao menos um nome.
- `Column(key, label, kind, editable, choices)`: `kind` é `text`, `bool` ou
  `choice`. Cada linha tem exatamente as chaves das colunas. A resposta traz
  todas as linhas, na ordem original; só colunas `editable` mudam.
- `ReviewScreen.pending=(coluna, valor)`, opcional, marca as linhas que pedem
  atenção: a coluna é um `choice` editável e o valor está nas `choices`. A tela
  abre filtrada nelas e “Continuar” confirma se ainda houver alguma. A mudança
  em várias linhas age nessa coluna (sem `pending`, no primeiro `choice`
  editável).
- `Group(rows, merge)`: ao menos 2 linhas; `merge` é a sugestão. Cada
  `GroupDecision(merge, rows)` traz as posições (a partir de 0) das linhas que
  continuam no grupo; mesclar exige ao menos 2.

Tela inválida levanta `PluginError` (`screen_invalid`); tela que falha ao montar,
`screen_failed`; sem tela para perguntar (ou com outra pergunta aberta),
`ui_unavailable`. Resposta inválida não chega ao plugin: o app avisa e mantém a
tela; só o `ScriptedUI` levanta `answer_invalid`. Nenhum erro cita valor de
célula. Não escreva valores de célula no log.

Se o usuário cancelar ou fechar a tela, `ask` levanta `AskCancelled`. Deixe a
exceção subir, ou trate-a para devolver o resultado parcial.

Para testar o plugin sem tela, monte o `PluginRequest` com
`ui=ScriptedUI([...])`: as respostas saem em ordem e passam pela mesma
validação. `AskCancelled()` na lista simula o cancelamento, e `ui.screens`
guarda as telas pedidas.

## Erros

Levante uma exceção normal. O host captura, registra o tipo, a mensagem e o
traceback no diagnóstico e mostra o erro sem derrubar o app. Um erro dentro do
plugin não deve virar `print`, `os._exit` ou alteração global do processo.

Falhas duras (segfault, `os._exit`, consumo total de memória) não são
recuperáveis no mesmo processo; por isso a API trata plugin como código
confiável. Sandbox/subprocesso é decisão futura, não promessa desta API.

## Esqueleto

```python
from xl_utils.shared.plugins.api import PluginRequest, PluginResult


def run(request: PluginRequest) -> PluginResult:
    request.progress.start(len(request.files))
    frames = {}

    for path in request.files:
        if request.cancel.cancelled:
            break
        request.progress.file_started(path.name)
        for name, frame in request.reader.read(path).items():
            # trabalhe sobre o DataFrame já tratado
            frames[f"{path.stem} · {name}"] = frame
        request.progress.file_done(path.name)

    request.progress.finish()
    return PluginResult(frames=frames, message="Pronto")
```

A função só existe de verdade quando o plugin é carregado; instalar e listar
**não** importam `lib/`. O host importa na primeira execução, confere ali a
função e a assinatura, valida o retorno e isola a falha; a página é montada a
partir do manifesto.

## Compatibilidade

A API é versionada por `api_version` no manifesto. Esta versão aceita a major
`3` (`api_version = 3`, a atual) e a `2` (até a minor `"2.3"`); a API 1 (sem
`reader`) foi aposentada e aparece como inválida com o motivo (ADR 0028).
Mudança de campo, de tipo, de semântica ou de schema de UI exige uma versão
nova; veja [`versionamento.md`](versionamento.md).

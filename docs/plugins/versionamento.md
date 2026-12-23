# Versionamento e compatibilidade

São três números independentes. Confundi-los é a causa mais comum de plugin que
instala e não carrega.

| Número | Onde | Quem muda | Para quê |
|---|---|---|---|
| `version` | `[plugin]` | autor do plugin | versão do próprio plugin |
| `api_version` | `[plugin]` | contrato do host | versão do manifesto, request/result e UI |
| `min_app_version` | `[plugin]` | autor do plugin | versão mínima do xl_Utils, quando a API não basta |

## `version` do plugin

SemVer `MAJOR.MINOR.PATCH`, sem pré-release nem build nesta versão:

- `PATCH`: correção sem mudar contrato nem comportamento esperado.
- `MINOR`: funcionalidade nova compatível.
- `MAJOR`: mudança que quebra quem depende do plugin.

O host exibe a versão e o `install.json` a registra. Duas versões do mesmo `id`
não convivem: instalar um pacote de `id` já instalado, na área “Plugins”, compara
as duas e, com a confirmação do usuário, troca o código e mantém `data/`
([atualização](pacote.md#atualização)).

## `api_version`

As APIs 2 e 3 cobrem:

- os campos do `plugin.toml` e as regras de validação;
- `PluginRequest` (com `reader`) e `PluginResult`;
- o schema de `[ui]` e `[[options]]`;
- o comportamento de instalação e descoberta.

O host declara o conjunto suportado. Esta versão aceita a major `3`, a atual
(`api_version = 3`, sem aspas), e a `2`, escrita como o inteiro `2` (lido como
2.0) ou como texto com a minor, até `"2.3"`. Um manifesto com outro valor é
recusado com `unsupported_api`, sem tentativa de adaptação. A minor vai entre
aspas: `2.1` sem aspas é recusado.

| Versão | O que acrescenta |
|---|---|
| `2` | contrato da API 2 (`request.reader`) |
| `"2.1"` | `[ui] first_sheet_only` |
| `"2.2"` | `[ui] icon` (ícone do cartão no Início) |
| `"2.3"` | `request.ui`: telas no meio da execução (ADRs 0042 e 0043) |
| `3` | a mesma base da 2.3; a major em que as telas prontas saíram (ADR 0044) |

A API 1 (sem `reader`) foi aposentada: o motivo aparece na área Plugins e no
`check`.

**Quebra de API** é qualquer mudança que faça um plugin válido na versão antiga
deixar de funcionar ou mudar de significado: campo obrigatório novo, remoção,
tipo diferente, default diferente, semântica diferente, schema de UI diferente.
Isso exige `api_version` novo. O host pode suportar mais de uma versão durante
uma transição.

Campos novos opcionais também exigem versão nova, porque o validador recusa
chaves desconhecidas de propósito. Preferimos erro cedo a campo ignorado em
silêncio. Campo opcional sobe só a **minor** (`"2.1"`) e só vale a partir dela:
num manifesto `2`, `first_sheet_only` é recusado com a dica de declarar
`"2.1"` (ADR 0035); `icon` pede `"2.2"` (ADR 0036); `request.ui` pede `"2.3"`
(ADR 0042).

## `min_app_version`

Use quando o plugin depende de um recurso do app que não está coberto pela API,
como uma correção de leitura ou uma tela nova. É um SemVer comparado com
`xl_utils.__version__`; se o app for mais antigo, a instalação falha com
`app_too_old`.

Na dúvida, prefira `api_version`: ela descreve o contrato, enquanto
`min_app_version` engessa a versão do produto. A primeira versão com a área
“Plugins” é o marco inicial; use-a só quando necessário.

## `dependencies`

Lista de nomes de distribuições que o host deve ter, por exemplo
`["pandas", "openpyxl"]`. O host confere a presença com `importlib.metadata`;
não instala, não atualiza e não valida faixa de versão nesta API. Dependência
ausente falha com `missing_dependency`.

Dependência Python pura que o app não oferece deve ir dentro de `lib/`. Não
declare `pip`, `requirements.txt` ou instalação em tempo de execução.

## Compatibilidade na prática

| Situação | Resultado |
|---|---|
| Plugin API 2 ou 3 em host API 3 | instala e carrega |
| Plugin API 3 em host API 2 | recusa com `unsupported_api` |
| Plugin API 1 em host API 2 | recusa com `unsupported_api` (API aposentada) |
| Plugin API 2 em host API 1 | recusa com `unsupported_api` |
| `min_app_version` maior que o app | recusa com `app_too_old` |
| Dependência ausente | recusa com `missing_dependency` |
| Campo desconhecido | recusa com `manifest_invalid` |

## Aposentadoria de uma API

Quando uma versão de API sair de moda, o host deve:

1. anunciar no `CHANGELOG` e no ADR;
2. manter a versão antiga por pelo menos uma release de transição;
3. avisar no carregamento qual versão ainda funciona;
4. remover só depois que os plugins conhecidos migrarem.

Exceção registrada: a API 1 saiu na 2 sem release de transição, porque só os
exemplos e o molde a usavam (ADR 0028).

O repo privado de plugins deve fixar a faixa de `api_version` que testa e rodar
o validador do app no CI antes de publicar um pacote.

## Checklist de release do plugin

- [ ] `version` incrementada conforme a mudança.
- [ ] `api_version` correta para o host alvo.
- [ ] `min_app_version` só se realmente necessário.
- [ ] `plugin.toml` validado pelo CLI.
- [ ] Pacote `.tar.xz` e sidecar SHA-256 gerados juntos.
- [ ] Teste em pasta limpa: instalar, listar, desinstalar.
- [ ] CHANGELOG do plugin com a mudança.

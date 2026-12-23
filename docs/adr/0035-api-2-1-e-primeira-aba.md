# ADR 0035 — API 2.1: chips de abas nos plugins e `first_sheet_only`

- **Status:** aceita
- **Data:** 2026-12-05
- **Sessão:** S28a

## Contexto

A S28 mostrou que, com entradas nomeadas (`[[ui.inputs]]`), o `ToolLayout`
escondia o seletor de abas, mas a seleção padrão continuava valendo sem o
usuário ver: um arquivo marcava todas as abas; dois ou mais, a primeira de cada.
O plugin recebia abas diferentes conforme quantas entradas foram preenchidas.
Um plugin como o Vínculo lê sempre a primeira aba e precisava dizer isso no
manifesto. O validador recusa chave desconhecida, então campo opcional novo
exige versão nova da API (`versionamento.md`); o dono quis **2.x**, não 3.

## Decisão

1. **Chips em todo plugin.** Com entradas nomeadas, o seletor de abas aparece
   abaixo dos slots, igual às nativas; o grupo de cada arquivo leva o rótulo do
   slot (`AGENDA · agenda.xlsx · 2 aba(s)`). A seleção inicial é a das nativas
   (`default_selection`): com `default_all_sheets`, todas; sem, um arquivo →
   todas e vários → a primeira de cada. O usuário vê e muda.
2. **`[ui] first_sheet_only = true`** declara que o plugin lê só a primeira aba
   de cada arquivo. O host marca só ela, esconde os chips e o
   `request.reader.read(path)` devolve só ela, **mesmo com `all_sheets=True`**.
   Arquivo sem seleção na tela (tabela em `data_dir`) continua voltando
   inteiro. Ligar junto com `default_all_sheets` é `manifest_invalid`.
3. **Minor da API.** `api_version` aceita o inteiro `2` (lido como 2.0) ou o
   texto `"MAJOR.MINOR"`, como `"2.1"`. O host aceita a major 2 com minor até
   `API_MINOR = 1`. Float TOML (`2.1` sem aspas) é recusado para não haver
   arredondamento. Campo opcional novo sobe a minor e só vale a partir dela:
   `first_sheet_only` num manifesto 2.0 é `manifest_invalid` com a dica
   `"2.1"`. Quebra continua subindo a major.
4. **Tipos.** `PluginManifest.api_version` segue inteiro (a major) e ganha
   `api_minor`; `api_label` (`"2"` ou `"2.1"`) é o que a área Plugins e a CLI
   mostram. O registro da instalação grava `api_minor` ao lado.

## Consequências

- Manifestos `api_version = 2` seguem válidos sem mudança; o `xl_U-Plugins`
  adota `"2.1"` e a flag quando quiser.
- Um plugin 2.0 com entradas nomeadas passa a ter abas visíveis e editáveis;
  a seleção inicial não mudou.
- As nativas não mudam: nenhuma usa entradas nomeadas nem a flag.
- Complementa a [0023](0023-contrato-de-plugins.md) (versão inteira) e a
  [0028](0028-api-2-reader.md) (API 2).

## Adendo — S47 (2026-12-23)

- O Contexto erra ao dizer que o Vínculo lê sempre a primeira aba: ele sempre
  leu todas e acha a aba alvo pelo cabeçalho (como a ferramenta antiga,
  `4be82ef`). `first_sheet_only` segue válida para outros plugins.
- A marcação inicial também guarda as abas de um arquivo que continua na lista
  (S41c), então depende da ordem de anexar.
- Os chips continuam na tela com `all_sheets=True`. Decisão do dono: só
  documentar, sem opção para escondê-los.
- Rever se surgir um plugin que só lê com `all_sheets=True` e nunca usa a
  seleção. Não vale se a seleção muda alguma coisa ou se um campo atual já
  resolve.

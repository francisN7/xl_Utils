# Testes

**O que responde:** como rodar e escrever testes. **O que não responde:** a
arquitetura (ver `reference/architecture.md`) nem o setup (ver `guide/setup.md`).

## Comandos

```bash
uv run pytest
uv run pytest tests/test_core.py -q
uv run pytest --cov=xl_utils --cov-report=term-missing
uv run ruff check src tests
```

## O que testar

- `core/` é o alvo principal: funções puras, sem Flet e sem diálogo.
- Use `tmp_path` para arquivos temporários e dados fictícios.
- Cubra o caminho feliz e uma borda por função: arquivo vazio, extensão errada,
  planilha sem abas, nome de aba inválido.
- A UI tem testes headless para o que dá para montar sem janela (layout,
  tema, navegação, menu do topo, quadro do merge); a lista completa, com o que
  cada arquivo prova, está no
  [code tour](code-tour.md#11-testes--tests). O smoke manual continua para o
  visual: abrir o app e executar a ferramenta com um arquivo real.
- `tests/conftest.py` troca o chaveiro real por um cofre em memória: nenhum
  teste toca o token de verdade.

## Exemplo

```python
from pathlib import Path

import pandas as pd

from xl_utils.core.io import read_workbook, save_workbook


def test_roundtrip(tmp_path: Path) -> None:
    source = tmp_path / "entrada.xlsx"
    pd.DataFrame({"nome": ["Ana"]}).to_excel(source, index=False)

    sheets = read_workbook(source, dtype=str)
    saved = save_workbook(sheets, tmp_path / "saida.xlsx")

    assert read_workbook(saved, dtype=str)["Sheet1"]["nome"].tolist() == ["Ana"]
```

## Base fictícia

`tests/test_all_str_bulk.py` gera 1.000 linhas inventadas em memória, com zeros
à esquerda, texto no formato CNJ (ano 0000, inválido de propósito), emojis e
quebras de linha. Nenhum dado de teste é versionado. O teste roda o pipeline
completo em CSV e XLSX e confere que nada disso se perde.

`tests/conftest.py` monta as mesmas linhas fictícias em `.xlsx`, `.csv` e
`.html` dentro de `tmp_path` e copia `tests/fixtures/minimo.xls`. O `.xls` é o
único binário versionado; foi gerado uma vez com `uv run --with xlwt` e contém
três linhas inventadas. `tests/test_formats.py` cobre leitura, abas, cabeçalhos
e reparo; `tests/test_integration.py` roda as quatro ferramentas nos quatro
formatos. Para criar uma amostra local em `samples/` (fora do Git):

```bash
uv run python scripts/make_fixture.py
```

## Conferência visual pelo navegador

`uv run xl-utils --web` serve a mesma interface em `http://127.0.0.1:8550`
(`--port` troca a porta; `flet-web` é dependência de dev e não entra no exe).
No Claude Code, um `.claude/launch.json` local (fora do Git) com uma entrada
que roda `uv run xl-utils --web` na porta 8550 abre essa rota no navegador do
app, para capturar a tela sem a janela desktop. O Flet
desenha num canvas: confira por captura, não pelo texto da página. Seletor
nativo de arquivos, ícone da janela e login do Drive só existem no desktop.
Trocar o tema por ali grava a preferência de verdade.

Para não tocar em preferências e plugins reais, use o perfil isolado:

```bash
uv run python scripts/web_isolado.py artifacts/spike_s48 --porta 8573
```

A pasta indicada guarda `profile/` e `picks.txt`: cada seletor de arquivo
consome a primeira linha (vários caminhos separados por `|`). `--atraso 2`
atrasa a leitura das abas, para ver o progresso.

## Drive sem credenciais

`tests/test_drive_flow.py` roda o fluxo de navegador de ponta a ponta contra um
Google falso em `127.0.0.1`: o servidor devolve o redirecionamento, confere o
PKCE (S256) e o `state`, e responde ao pedido de token com dados fictícios. O
navegador é substituído por uma função que busca a URL. Nenhum teste usa rede,
conta ou cliente OAuth real.

O consentimento real do Google é o único passo manual; ele é exercitado por
`uv run python scripts/check-drive-login.py`, que imprime só e-mail, nome,
escopos e a presença do refresh token.

## Convenções

- Um arquivo de teste por módulo de core: `tests/test_all_str.py`, etc.
- Nome do teste descreve o comportamento, não o método.
- Não use dados reais, CPF, CNPJ ou nomes de clientes.
- Fixtures compartilhadas só quando houver repetição real.

# S42 — OCR de PDF escaneado ou imagem para planilha

> **Ciclo 0012:** item 11 de `docs/roadmap/main.md`. Antes dela: S41k (ruff).
> Depois: S43 (release 0.5.0).
> **Porte:** G (a confirmar pelo `planejador` ao abrir; deve propor fragmentos)

## Objetivo

Ferramenta nova que recebe PDF escaneado ou imagem, sem texto selecionável,
reconhece o texto por OCR e gera `.xlsx` ou `.csv`.

## Fora de escopo

- Reescrever as ferramentas existentes; OCR de manuscrito.
- Mudar o contrato de plugins.

## Tarefas

O `planejador` detalha na abertura (porte G: propor fragmentos com letra).
Decisões em aberto, a fechar por questionário ao dono: motor de OCR, peso dele
no instalador (Windows e AppImage) e formato da saída.

## Aceite

- [ ] Arquivo real escaneado vira planilha, pelo pipeline do `all_str`.
- [ ] Lint, formato, pyright, testes e docs verdes; testes de OCR com dados
  fictícios.

## Orçamento de contexto (~200 linhas)

Seção 11 do roadmap; `docs/guide/code-tour.md` (tools e PDF); `core/io.py`
(pseudo-aba `PDF`, `accepts_pdf`); `shared/drive.py` (`PDF_MIME`, catálogo).

## Arquivos prováveis

`src/xl_utils/core/tools/`, `core/io.py`, `controllers/`, `ui/pages/`,
`shared/drive.py`, `pyproject.toml`, `installer/`, `packaging/`.

## Riscos

- Dependência de OCR pesada no instalador e no AppImage.
- Camadas: `core/` sem Flet (`tests/test_layers.py` falha).
- Imagem pede MIME novo no catálogo de `shared/drive.py`.

## Próximo depois desta

S43 — lançamento da 0.5.0 (conferir `docs/roadmap/main.md`).

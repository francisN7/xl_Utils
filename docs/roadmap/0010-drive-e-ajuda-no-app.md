# Ciclo 0010 — Drive e ajuda no app

Fechado em 2026-12-04, sem release. Ciclo anterior:
[`0009-investigacoes-de-ui.md`](0009-investigacoes-de-ui.md) · seguinte: [`0011-plugins-no-inicio-e-correcoes.md`](0011-plugins-no-inicio-e-correcoes.md).

## Sessões

Estado: `[ ]` pendente · `[~]` em andamento · `[x]` concluída. Ao concluir,
a linha recebe entrega e aceite e a spec sai de `docs/sessions/`.

| Sessão | Entrega | Aceite | Estado |
|---|---|---|---|
| S24 | Picker JS em página efêmera de `127.0.0.1` com o token da conta (`drive_web_pick.py`), `drive_picker.json`, Picker de desktop como fallback, só planilhas nos dois e recusa antes de baixar, botão × e Cancelar da pasta, adendo do ADR 0026 | teste real sem consentimento após o login (arquivo, vários, pasta, três jeitos de cancelar); `files.list` na pasta concedida: 1 item, 1,35 s; 687 testes | [x] |
| S25 | `scripts/embed_credentials.py` (embed/restore/check) só na cópia do build, falha dura com o guia `credenciais-google.md`, Environment `release` no CI com `check` no smoke test, testes de modelos vazios e varredura de segredos, adendo do ADR 0018 | build Linux sem credenciais para com o guia; com as do dono, `check` ok no bundle e no AppImage extraído, venv volta vazio, 0 valor real no log e nos arquivos; teste real: Google exige `client_secret` mesmo com PKCE; 702 testes. Pendente com o dono: Environment + `release.yml` (Windows) e login no artefato limpo | [x] |
| S26 | Licença GPL-3.0-or-later com exceção de plugins (`LICENSE`, `LICENSE-EXCEPTION`, PEP 639 no `pyproject`, builds levam os dois, README, CONTRIBUTING, site, ADR 0033); Sobre como diálogo compacto aberto pela versão no rodapé (`shared/about.py`, `about_dialog.py`), rodapé na ordem Plugins → tema → versão, Python só no Sobre | galeria com 4 entradas × 3 formatos e rodada 2 aprovada pelo dono (A + 1); `--web` nos dois temas: abre, mostra 0.4.0, Python 3.15.2, fecha; wheel com `License-Expression` e os dois arquivos; links por teste com `open_url` falso (o clique real no desktop e no navegador padrão não foi feito); 710 testes | [x] |
| S27 | Página `docs/ajuda.html` no Pages como fonte única das regras de uso: página única com índice fixo, só Dracula, grade discreta no cabeçalho com pausa no canto, seção comum e uma por ferramenta e por Plugins; linha **Ajuda → Como usar** no Sobre (`about.HELP_URL`); links na home e na privacidade; `architecture.md` cita a página; ADR 0034. O ( i ) por ferramenta foi recusado pelo dono | galeria com 4 grupos (forma, tema, movimento, troca) e escolhas do dono, com a pausa no canto para cumprir a WCAG 2.2.2; versão juntada aprovada; página conferida em ~700 px e 375 px sem erro no console; Sobre no `--web` mostra a linha Ajuda; links por teste com `open_url` falso (clique real e página publicada ficam com o dono após o push); 712 testes | [x] |

Ordem definida pelo dono: **S24 → S25 → S26 → S27**. O objetivo era escolher
arquivos do Drive sem consentimento repetido (ADR 0026) e explicar o app dentro
dele; a explicação acabou indo para o site (ADR 0034), aberta pelo Sobre. A
licença GPL (ADR 0033) entrou na S26, ao procurar o `LICENSE` que a spec citava.

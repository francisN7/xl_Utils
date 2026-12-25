# Índice dos ADRs

Uma linha por decisão. O arquivo completo guarda contexto, alternativas e
consequências; ele não muda depois de aceito (adendos entram no próprio ADR).

| # | Decisão | Status |
|---|---|---|
| [0001](0001-stack-ui-e-ambiente.md) | Stack, uv, Flet e fim do CLI | Aceita |
| [0002](0002-arquitetura-core-ui.md) | Arquitetura core/controllers/ui | Aceita, com adendo |
| [0003](0003-ui-sidebar-e-inicio.md) | Sidebar com Início e anatomia de ferramenta | Aceita |
| [0004](0004-leitura-segura-e-emojis.md) | Leitura segura e limpeza compartilhada | Aceita, com adendo |
| [0005](0005-selecao-de-abas-e-merge.md) | Seleção de abas e mesclagem com origem | Aceita, com adendo |
| [0006](0006-lote-de-arquivos.md) | Lote de arquivos nas ferramentas | Aceita |
| [0007](0007-log-e-diagnostico.md) | Log estruturado e diagnóstico copiável | Aceita, com adendo |
| [0008](0008-saida-escolhida.md) | Saída escolhida depois da prévia | Aceita |
| [0009](0009-publicacao-main-legacy.md) | UI na `main`, história antiga na `legacy` | Aceita |
| [0010](0010-leitura-fiel-csv-html.md) | Leitura fiel de CSV/HTML e `NA` como texto | Aceita |
| [0011](0011-execucao-fora-da-ui.md) | Execução fora da UI thread e progresso por arquivo | Aceita, com adendo |
| [0012](0012-cnj-texto-sujo.md) | CNJ em texto sujo sem validar o dígito verificador | Aceita |
| [0013](0013-tema-claro-e-preferencia.md) | Tema claro opcional e preferência salva | Aceita |
| [0014](0014-regra-de-vinculacao.md) | Vinculação por valor bruto e `MIGRAÇÃO` | Substituída pela 0027 |
| [0015](0015-config-empacotada.md) | Config empacotada e estado por máquina | Aceita, com adendo |
| [0016](0016-fluxos-e-opcoes-da-vinculacao.md) | Fluxos independentes e opções da vinculação | Substituída pela 0027 |
| [0017](0017-tela-cheia-do-quadro.md) | Tela cheia por overlay no conteúdo do merge | Aceita |
| [0018](0018-drive-autenticacao.md) | OAuth do Drive, contas e tokens | Aceita, com adendo |
| [0019](0019-publicacao-do-site.md) | Publicação do site por workflow com filtro | Aceita, com adendo |
| [0020](0020-arquivo-do-historico.md) | Histórico em texto, uma página por ciclo | Substituída pela 0022 |
| [0021](0021-instalador-windows.md) | Instalador Windows com PyInstaller e Inno Setup | Aceita, com adendo |
| [0022](0022-ciclos-no-roadmap.md) | Ciclos fechados no roadmap, sem pasta `history` | Aceita |
| [0023](0023-contrato-de-plugins.md) | Contrato de plugins e pacote `.tar.xz` | Aceita; API 1 substituída pela 0028; Flet revisto na 0043 |
| [0024](0024-carregamento-sob-demanda.md) | Plugin importado só na primeira execução | Aceita |
| [0025](0025-seletor-de-arquivos.md) | Seletor do Drive em Flet; local no nativo | Aceita, com adendo; seletor do Drive substituído pela 0026 |
| [0026](0026-drive-sem-consentimento.md) | Picker JS no navegador com o token do login | Aceita, com adendo |
| [0027](0027-vinculacao-vira-plugin.md) | Verificar Vínculos sai do app e vira plugin privado | Aceita |
| [0028](0028-api-2-reader.md) | API 2 dos plugins: `request.reader` e fim da API 1 | Aceita |
| [0029](0029-painel-de-perfis-do-drive.md) | Painel de perfis do Drive com conta selecionada | Aceita |
| [0030](0030-token-no-chaveiro-fora-do-windows.md) | Token do Drive no chaveiro do sistema fora do Windows | Aceita, com adendo |
| [0031](0031-perfil-local-da-conta.md) | Perfil local da conta: foto e apelido | Aceita |
| [0032](0032-appimage-linux.md) | AppImage como formato da versão Linux | Aceita |
| [0033](0033-licenca-gpl-com-excecao-de-plugins.md) | Licença GPL-3.0-or-later com exceção de plugins | Aceita |
| [0034](0034-ajuda-no-site.md) | Ajuda de uso no site, aberta pelo Sobre | Aceita |
| [0035](0035-api-2-1-e-primeira-aba.md) | API 2.1: chips de abas nos plugins e `first_sheet_only` | Aceita, com adendo |
| [0036](0036-plugin-no-inicio-e-api-2-2.md) | Plugin como cartão no Início, página própria e API 2.2 (`icon`) | Aceita, com adendo |
| [0037](0037-janela-estreita.md) | Janela estreita: trilho de ícones e faixa do menu do topo | Aceita |
| [0038](0038-ordenar-antes-de-recortar.md) | Ordenar antes de recortar: por aba, com chave derivada | Aceita, com adendo |
| [0039](0039-cnj-aceita-pdf.md) | Extrair CNJs aceita PDF: pypdfium2, páginas e REVISAR | Aceita |
| [0040](0040-design-converter-pdf-xlsx.md) | Design do Converter PDF para XLSX e ferramentas em ordem alfabética | Aceita |
| [0041](0041-motor-de-ocr.md) | Motor de OCR: tesserocr e tessdata_best no pacote | Aceita |
| [0042](0042-telas-de-plugin-e-atualizacao.md) | Telas declarativas de plugin (API 2.3) e atualização | Aceita, com adendo |
| [0043](0043-telas-hibridas-de-plugin.md) | Telas híbridas de plugin: prontas e área livre | Aceita, com adendo |
| [0044](0044-pagina-desenhada-pelo-plugin.md) | Página desenhada pelo plugin e fim das telas prontas (API 3) | Aceita |

## Como ler

- O ADR responde **por quê**; o código e `docs/reference/` respondem **o que é**.
- "Substituída" não apaga a decisão: mostra o que mudou e onde olhar agora.
- Decisão nova entra como `NNNN-titulo-curto.md` e ganha uma linha aqui.

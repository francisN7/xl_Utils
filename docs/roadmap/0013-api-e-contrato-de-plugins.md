# Ciclo 0013 — API e contrato de plugins

Fechado em 2026-12-23, com a release `v0.6.0`. Ciclo anterior:
[`0012-backlog-e-release-0-5-0.md`](0012-backlog-e-release-0-5-0.md) · seguinte: [`0014-erros-de-tela-e-acabamento.md`](0014-erros-de-tela-e-acabamento.md).

## Sessões

Estado: `[ ]` pendente · `[~]` em andamento · `[x]` concluída. Ao concluir,
a linha recebe entrega e aceite e a spec sai de `docs/sessions/`.

| Sessão | Entrega | Aceite | Estado |
|---|---|---|---|
| S44 | Canal `request.ui.ask` (API 2.3, ADR 0042), atualização que mantém `data/` e galeria das 4 telas, aprovação pendente | Testes de canal, cancelamento e atualização; galeria conferida no navegador | [x] |
| S45a | ADR 0043, contrato da área livre (`CustomScreen`) e design das telas de plugin aprovado | Testes do contrato, medição de 5 mil linhas no desktop e web, aprovação do dono na galeria | [x] |
| S45b | Formulário e área livre no app; plugins na barra lateral com marca de pergunta esperando | Testes com thread e loop real, conferência no `--web` e fechamento no desktop; área livre e fechamento pelo X no executável conferidos pelo dono | [x] |
| S45c | Revisão em tabela para plugins (busca, filtros, lote, 50 por página) e `pending` no contrato | Testes da regra e da tela; 5 mil linhas no `--web`; galeria aprovada pelo dono (ADR 0043) | [x] |
| S45d | Atualizar plugin no app pelo “Instalar plugin”, com comparação e bloqueio do plugin em uso | Testes da comparação, do diálogo e do fluxo; conferência no `--web` | [x] |
| S46 | Confirmação de grupos e plugin de exemplo com as três telas | Testes da regra, da tela e do exemplo (cancela em cada tela); 5 mil linhas no `--web`; galeria aprovada pelo dono (ADR 0043) | [x] |
| S47 | Contrato de plugins igual ao código (abas, chips, divergências, “Onde o código garante”) e docs do xl_U-Plugins alinhadas, sem commit lá | Testes das duas ordens de anexar e da versão da API na doc; auditoria do contrato; check de docs nos dois | [x] |
| S48 | Página Plugins: versão da API, botão do guia, `data/` salva de qualquer plugin e plugin com erro removível, sem código cru (ADR 0042, adendo) | Testes da cópia e da tela; galeria aprovada em duas rodadas; conferência no `--web` | [x] |
| S49 | Release 0.6.0 publicada como Latest, a partir do `50cf347` (run 51379046632): instalador (109,3 MiB), AppImage (96,8 MiB), `SHA256SUMS.txt` e notas | CI verde nos três jobs; SHA conferido no download; AppImage testado pelo dono com o `tres-telas`; Windows só no CI | [x] |

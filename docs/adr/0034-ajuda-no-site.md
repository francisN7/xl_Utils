# ADR 0034 — Ajuda de uso no site, aberta pelo Sobre

- **Status:** aceita
- **Data:** 2026-12-04
- **Sessão:** S27

## Contexto

O backlog pedia um botão ( i ) em cada ferramenta abrindo uma página local que
explicasse a tela e a lógica. As ferramentas mudam com frequência, e as regras
de comportamento já estavam descritas em prosa no `reference/architecture.md`,
misturadas com o mapa técnico. Uma ajuda separada com o mesmo conteúdo viraria
edição dupla a cada mudança e envelheceria antes da hora.

## Decisão

1. A ajuda é uma página do site do Pages, `docs/ajuda.html`, publicada com a
   home e a privacidade. O app só aponta para ela: linha **Ajuda → Como usar**
   no diálogo Sobre (`shared/about.HELP_URL`, `AboutDialog.open_help`).
2. A página é a **fonte única das regras de uso**: entrada, opções, saída e
   garantias, no nível do contrato, sem posição de botão nem nome de função.
   O `architecture.md` mantém o mapa técnico e cita `ajuda.html#<seção>`.
   Mudou um comportamento visível: atualiza a página (e o CHANGELOG), não a
   prosa do `architecture.md`.
3. Seções com endereço próprio: `#comum` (o que vale para todas), `#tratamento`,
   `#cnj`, `#recortar`, `#mesclar` e `#plugins`. Um teste confere que elas e
   os chips existem e que o link do Sobre aponta para a página.
4. A página descreve a versão atual do `main` (o Pages não publica por tag);
   recurso novo leva "desde a versão X".

## Design aprovado (galeria da S27)

- **Forma:** página única com índice fixo (chips `position: sticky` que levam
  a cada seção). Escolhida contra abas no topo, índice lateral e cartões que
  abrem: abas escondem o painel do Ctrl+F (W3C APG Tabs Pattern; NICE e
  gov.scot, que seguem o GOV.UK, consultados em 2026-12-02).
- **Tema:** só Dracula, igual à home (`--bg #21222c`, `--surface #282a36`,
  `--border #44475a`, `--text #f8f8f2`, `--muted #b8b9c4`, `--purple #bd93f9`).
  Recusados: acompanhar o sistema (Alucard) e botão de troca.
- **Movimento constante:** grade de células no cabeçalho, `48 × 24 px`,
  opacidade 0,35, deslizando `480 × 240 px` em 40 s, linear, sem fim. Recusados:
  sem movimento, só na abertura e "mais presente".
- **Pausa:** o dono pediu o discreto sem pausa; como fere a WCAG 2.2.2 (nível
  A), ficou um botão redondo de 36 px no canto inferior direito da página, não
  no cabeçalho. É `checkbox` + `label` (funciona sem JS); com JS, a escolha fica
  no `localStorage` (`xl-ajuda-pausa`).
- **Troca de seção:** o chip da seção atual ganha realce (`aria-current`) com
  esmaecimento de 150 ms `ease-out`. A rolagem até a seção é instantânea.
  Recusados: sem efeito e indicador deslizante.
- **Menos movimento:** com `prefers-reduced-motion: reduce`, a grade fica
  parada, o botão some e o realce troca sem transição.

## Consequências

- Nada novo no bundle, no `ToolLayout` nem no manifesto de plugin; corrigir
  texto não exige release.
- A ajuda precisa de internet e só existe depois do push do dono; até lá o
  link do Sobre leva a 404.
- Plugins de terceiros não têm ajuda própria; a seção `#plugins` explica o
  sistema e aponta para o guia do autor.
- Mudar `docs/` republica o Pages (ADR 0019).

## Testes que faltam

- Clique real no Sobre abrindo o navegador padrão, no desktop e no `--web`.
- Página publicada no Pages: endereços com `#`, Ctrl+F, leitor de tela e 125%
  num navegador real.

## Plano B

Se a página no site não servir (sem internet frequente, por exemplo), o mesmo
HTML pode ir no bundle e abrir por `file://` ou servidor efêmero, como o
`drive_web_pick.py`; o conteúdo não muda.

## Alternativas recusadas

- ( i ) em cada ferramenta com HTML empacotado e `help/*.md` no pacote, com
  teste de rótulos e campo de ajuda no manifesto: custo maior que o ganho
  (dono, 2026-12-02).
- Linkar a visão de arquivo do GitHub (`blob/main/docs/...`): crua para quem
  não é dev.

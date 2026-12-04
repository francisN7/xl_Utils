# S27 — Ajuda no site, aberta pelo Sobre

> **Ciclo 0010:** quarta sessão, depois do Sobre (S26). Item 3 do backlog do
> ciclo e último do ciclo. Escopo refeito com o dono em 2026-12-02: sai o
> ( i ) por ferramenta com página empacotada; entra uma página de ajuda no
> site do Pages, aberta por um link no Sobre.

## Objetivo

Uma página `docs/ajuda.html` no site, com uma aba por ferramenta nativa e uma
de Plugins, explicando a tela, o que cada opção faz e o que sai. O app só
aponta para ela, por um link "Ajuda" no diálogo Sobre.

## Por que assim

- Fonte única: as regras que o usuário sente moram na página; o
  `docs/reference/architecture.md` fica com o mapa técnico e cita a página.
  Uma mudança de comportamento edita um lugar só.
- Nada novo no bundle, no `ToolLayout` nem no manifesto de plugin; corrigir
  texto não exige release.
- Recusado: ( i ) por ferramenta com HTML empacotado, `help/*.md` no pacote
  com teste de rótulos e campo de ajuda no manifesto — custo maior que o
  ganho (dono, 2026-12-02).

## Fora de escopo

- Ajuda dentro do app ou por ferramenta; campo de ajuda no manifesto.
- Mudar a lógica das ferramentas ou o Sobre além do link.
- Linkar por versão (tag): o Pages só publica o `main`.

## Tarefas

1. Galeria antes de codar (regras de design): forma das abas, tema (o site
   hoje é só Dracula; oferecer acompanhar `prefers-color-scheme` com
   Alucard), tela estreita e **pergunta sobre movimento constante**, com a
   opção sem efeito e `prefers-reduced-motion`.
2. `docs/ajuda.html` no estilo de `index.html`/`privacy.html`: abas com
   endereço próprio (`#tratamento`, `#cnj`, `#recortar`, `#mesclar`,
   `#plugins`) que funcionam sem JavaScript; acessível por teclado.
3. Conteúdo no nível do contrato (entrada, opções, saída, garantias como não
   renomear o original e preservar quebras de linha), sem posição de botão
   nem nomes de função. Recursos novos levam "desde a versão X".
4. `architecture.md`: tirar a prosa de regra que passa para a página e citar
   `ajuda.html#<aba>`; manter o mapa técnico.
5. Links: home e rodapé do site; "Ajuda" no Sobre (`shared/about.py` e
   `ui/components/about_dialog.py`) pelo `open_url`, com teste igual aos da S26.
6. ADR curto (ajuda no site como fonte única das regras de uso), CHANGELOG,
   `docs/reference/ui.md` e o mapa de docs.

## Aceite

- [ ] `ajuda.html` abre em cada aba pelo endereço, sem JS, nos temas aprovados,
      legível em 125% e em 360 px.
- [ ] "Ajuda" no Sobre abre a página (teste com `open_url` falso; clique real
      no `--web`).
- [ ] `architecture.md` não repete regra que está na página.
- [ ] Movimento conforme o aprovado, e nenhum com reduced motion.
- [ ] `ruff`, `pytest` e `uv run python scripts/check_docs.py` verdes.

## Orçamento de contexto (~120 linhas, ponto de partida)

`docs/index.html` (estilo do site), `docs/_config.yml`,
`docs/reference/architecture.md` → **Ferramentas**, **Extração de CNJ**,
**Recorte**, **Mesclagem**, `shared/about.py`, `ui/components/about_dialog.py`
e `docs/rules/regras-de-design.md`.

## Riscos

- Mexer em `docs/` republica o Pages (ADR 0019); a home é a página do app
  registrada no Google: conferir home e privacidade depois do push do dono.
- `_config.yml` exclui pastas, não arquivos da raiz: `ajuda.html` publica.
- A página só fica no ar depois do push; até lá o link do Sobre leva a 404.

## Próximo depois desta

Fechar o ciclo 0010 (`main.md` vira `docs/roadmap/0010-*.md`); o dono escolhe
os itens do ciclo 0011.

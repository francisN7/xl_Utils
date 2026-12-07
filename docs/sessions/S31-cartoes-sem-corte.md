# S31 — Cartões do Início sem corte de texto

> **Ciclo 0011:** item 4 de **Do ciclo, em ordem** (`docs/roadmap/main.md`),
> o último do ciclo: ao fechar, o ciclo 0011 também fecha.

## Objetivo

Nos cartões do Início, o título quebra linha sem reticências e a descrição usa
o espaço do cartão, com reticências só quando o texto não couber mais.

## Contexto

- Hoje o título sai “Tratamento...” e a descrição corta na 2ª linha com espaço
  sobrando.
- `ui/pages/home.py:tool_card`: título com `max_lines=1` (l. 36) e descrição
  com `max_lines=2` (l. 49), ambos `ELLIPSIS`; cartão com `height=200` (l. 69).
- O Início é refeito inteiro por `set_plugins` (armadilha no CURRENT): a
  mudança é só no `tool_card`, sem mexer na grade fora da tela.
- Cartões de plugin usam o mesmo `tool_card` (S29): nome e descrição longos
  vêm do manifesto.

## Fora de escopo

- Rótulos longos das opções de plugin (item do backlog sem ordem).
- Mudar a grade, o ícone ou a altura do cartão além do necessário.

## Tarefas

1. Título sem `max_lines` (ou com 2–3 linhas) e sem `ELLIPSIS`; descrição
   ocupando o resto do cartão (`expand`) com `ELLIPSIS` só no fim.
2. Ver se `height=200` comporta título de 2 linhas e descrição; ajustar o
   mínimo, sem cartões de alturas diferentes na mesma linha.
3. Teste em `tests/test_home.py`: título sem `max_lines=1`, descrição sem o
   limite fixo de 2.
4. Conferir com `verificador-visual` em `--web`: janela estreita e larga, temas
   escuro e claro, com um plugin de nome e descrição longos.
5. `docs/reference/ui.md` se citar o corte; `CHANGELOG.md` (Fixed).
6. Fechar o ciclo 0011 (`main.md` → `docs/roadmap/0011-*.md`, novo `main.md`).

## Aceite

- [ ] Nenhum título com reticências; descrição corta só quando falta espaço.
- [ ] Estreita e larga, nos dois temas, sem sobreposição nem console com erro.
- [ ] `ruff`/`pytest`/`check_docs` verdes.

## Orçamento de contexto (~250 linhas, ponto de partida)

`ui/pages/home.py` (169), `tests/test_home.py`, seção de layout do Início em
`docs/rules/` (design) por `grep -n "cartão\|card" docs/rules/*.md`.

## Arquivos prováveis

`src/xl_utils/ui/pages/home.py`, `tests/test_home.py`, `CHANGELOG.md`.

## Riscos

- Flet não mede texto: “usar o espaço” depende de `expand` dentro de altura
  fixa; conferir no navegador, não só no teste.
- Título de 2 linhas pode empurrar o ícone: medir na janela estreita.

## Próximo depois desta

Fechamento do ciclo 0011; o dono escolhe os itens do ciclo 0012.

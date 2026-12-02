# ADR 0033 — Licença GPL-3.0-or-later com exceção de plugins

- **Status:** aceita
- **Data:** 2026-12-02
- **Sessão:** S26

## Contexto

O repositório é público, mas não tinha arquivo `LICENSE`. O README dizia
"todos os direitos reservados", o que pela Lei 9.610/98 só deixa os outros
lerem o código. A S26 precisava mostrar a licença no Sobre do app e, ao
procurar o `LICENSE` que a spec citava, achou o vazio. O dono decidiu abrir o
código, mas com as melhorias voltando abertas.

Plugins (ADR 0023 e 0028) importam `xl_utils.shared.plugins.api` e rodam no
mesmo processo. Sob a GPL pura, um plugin distribuído tende a ser obra baseada
no app e teria de sair sob a GPL também.

## Decisão

1. Licença `GPL-3.0-or-later`: texto canônico da FSF em `LICENSE` (SHA-256
   `3972dc97…b36986`, igual ao `gpl-3.0.txt` do gnu.org).
2. Permissão adicional da seção 7 em `LICENSE-EXCEPTION`: plugins que usam só a
   interface pública (pacote, manifesto e `xl_utils.shared.plugins.api`) podem
   ter qualquer licença. Não cobre versão modificada do app nem código copiado
   dele.
3. `pyproject.toml` declara `license = "GPL-3.0-or-later"` e os dois arquivos em
   `license-files` (PEP 639); o wheel leva os dois em `dist-info/licenses/`.
4. Os builds (Windows e AppImage) levam `LICENSE` e `LICENSE-EXCEPTION` na raiz
   do bundle, como a GPL pede para quem distribui o binário.
5. O Sobre mostra o nome curto da licença e o link para o `LICENSE` no GitHub.

## Alternativas

- **Manter os direitos reservados:** controle total, mas ninguém reaproveita
  nem contribui sem pedir autorização.
- **MIT ou Apache-2.0:** máxima adoção, mas as melhorias podem ser fechadas.
- **GPL-3.0-only:** fica presa à versão 3; o "or later" é o uso mais comum e
  evita relicenciar se a FSF publicar uma versão nova.
- **AGPL-3.0:** a cláusula de rede não tem uso num app desktop.
- **PolyForm Noncommercial:** fecha o uso comercial, mas não é open source.
- **Licença escrita pelo dono:** texto sem revisão jurídica tende a ter
  lacunas; descartada.

## Consequências

- Contribuições entram sob a mesma licença (`CONTRIBUTING.md`).
- Todas as dependências diretas são permissivas (MIT, BSD, Apache-2.0) e
  compatíveis com a GPL 3.
- O badge do README e o rodapé do site mudaram; o site é republicado (ADR 0019).
- Os commits anteriores não tinham licença; a partir desta decisão vale a GPL
  para o código publicado.

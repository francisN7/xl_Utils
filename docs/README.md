# Mapa da documentação

Este arquivo é o índice. Comece pela **seção** necessária e amplie se a tarefa
exigir.

> **Orçamento por sessão (ponto de partida, não teto):** `AGENTS.md` (≤100
> linhas) + `docs/state/CURRENT.md` (≤60) + a spec da sessão (≤90). Tudo além
> disso é consulta pontual; `plugins/` (manual do autor de plugin) e `rules/`
> (regras gerais) só entram quando a tarefa pede. Se a informação não está
> aqui, ela vive no Git (`git log`, `git show`) ou num ADR.

## Quem lê o quê

| Público | Documentos | Regra |
|---|---|---|
| 🤖 agente | `AGENTS.md`, `state/CURRENT.md`, `sessions/` (spec da vez) | carregado na abertura (orçamento = ponto de partida) |
| 🤝 ambos | este mapa, `guide/`, `reference/`, `plugins/`, `rules/`, `roadmap/`, `adr/` | o agente começa pela seção necessária e amplia se precisar |
| 👤 pessoas | `README.md`, `CONTRIBUTING.md`, `CHANGELOG.md`, `SECURITY.md`, `assets/`, o site (`index.html`, `ajuda.html`) | o agente não carrega por iniciativa; só quando a tarefa pedir |

## Por pergunta

| Você quer… | Leia |
|---|---|
| chegar do zero à primeira contribuição | [`guide/onboarding.md`](guide/onboarding.md) |
| saber o que um termo quer dizer | [`reference/glossary.md`](reference/glossary.md) |
| contribuir (fluxo, regras e validação) | [`../CONTRIBUTING.md`](../CONTRIBUTING.md) |
| entender o projeto e ver as ferramentas | [`../README.md`](../README.md) |
| saber onde paramos | [`state/CURRENT.md`](state/CURRENT.md) |
| saber o que vem agora | [`roadmap/main.md`](roadmap/main.md) |
| entender o processo do roadmap | [`roadmap/README.md`](roadmap/README.md) |
| ver o que já foi entregue | [`roadmap/README.md`](roadmap/README.md) |
| entender as regras do agente | [`../AGENTS.md`](../AGENTS.md) |
| seguir as regras gerais de código e design | [`rules/README.md`](rules/README.md) |
| relatar uma falha de segurança | [`../SECURITY.md`](../SECURITY.md) |
| rodar o projeto | [`guide/setup.md`](guide/setup.md) |
| criar, guardar ou trocar as credenciais do Google | [`guide/credenciais-google.md`](guide/credenciais-google.md) |
| gerar e publicar o instalador | [`guide/release-windows.md`](guide/release-windows.md) |
| gerar e publicar o AppImage Linux | [`guide/release-linux.md`](guide/release-linux.md) |
| testar | [`guide/testing.md`](guide/testing.md) |
| evitar erros já vistos no projeto | [`guide/armadilhas.md`](guide/armadilhas.md) |
| entender como o código é organizado | [`reference/architecture.md`](reference/architecture.md) |
| ler o código em ordem guiada | [`guide/code-tour.md`](guide/code-tour.md) |
| entender a UI e o tema | [`reference/ui.md`](reference/ui.md) |
| ver os achados da revisão do código e as sessões de correção | [`reference/code-review-s41.md`](reference/code-review-s41.md) |
| criar um plugin | [`plugins/README.md`](plugins/README.md) |
| criar o primeiro plugin, passo a passo | [`plugins/primeiro-plugin.md`](plugins/primeiro-plugin.md) |
| empacotar e testar um plugin | [`plugins/empacotar-testar.md`](plugins/empacotar-testar.md) |
| ver o site público | [`index.html`](index.html) |
| trocar banner ou capturas (README e site) | [`assets/`](assets/) e [`guide/setup.md` → Site público](guide/setup.md#site-público) |
| ler a política de privacidade | [`privacy.html`](privacy.html) |
| ler a ajuda de uso (regras de cada ferramenta) | [`ajuda.html`](ajuda.html) |
| saber **por que** algo é assim | [`adr/README.md`](adr/README.md) (uma linha por decisão) |
| ver o que mudou | [`../CHANGELOG.md`](../CHANGELOG.md) |
| ler a spec da próxima sessão | [`sessions/`](sessions/) |
| ver a medição da reconstrução de tabela (spike S42b) | [`reference/spike-s42b-tabela.md`](reference/spike-s42b-tabela.md) |

## Por seção (atalho)

| Preciso de… | Vá direto a | ~linhas |
|---|---|---|
| camadas e fluxo de dados (diagramas) | `reference/architecture.md` → **Camadas** e **Fluxo de dados** | 60 |
| mapa dos módulos do core | `reference/architecture.md` → **Mapa do core** | 20 |
| papel de cada módulo fora do core | `reference/architecture.md` → **Mapa dos módulos** | 55 |
| ordem de leitura do código | `guide/code-tour.md` → **As paradas** | 90 |
| limites conhecidos da leitura | `reference/architecture.md` → **Limites conhecidos** | 10 |
| pipeline de leitura segura | `reference/architecture.md` → **Leitura segura** | 20 |
| detecção de formato e MIME | `reference/architecture.md` → **Detecção de formato** | 15 |
| saída e gravação | `reference/architecture.md` → **Saída** | 12 |
| layout, navegação e tema | `reference/ui.md` → **Layout** | 30 |
| contrato de plugins | `plugins/README.md` → **Mapa do contrato** | 20 |
| criar, empacotar e testar um plugin | `plugins/primeiro-plugin.md` → **4. Empacotar e instalar** | 40 |
| carregamento e ciclo de vida do plugin | `reference/architecture.md` → **Plugins** | 15 |
| comandos do dia a dia | `guide/setup.md` → **Rodando** | 15 |
| como escrever teste | `guide/testing.md` → **O que testar** | 20 |
| o que cada arquivo de teste prova | `guide/code-tour.md` → **11. Testes** | 50 |

## Regras do mapa

- **Guide** responde "como eu faço"; **reference**, "como X é".
- **ADR** guarda o **por quê** e não muda depois de aceito.
- **Spec de sessão** é escopo fechado e temporário: no encerramento, entrega e
  aceite viram linha em `roadmap/main.md` e a spec sai (`git rm`).
- **Histórico** é a página `NNNN-titulo.md` em `roadmap/`, uma por ciclo, ao
  lado do `main.md`. O passado fica em texto no Git; não existe arquivo
  comprimido no repositório.
- **CURRENT** é estado, não narrativa: sem medições, diffs ou tabelas antigas.
- Referência não conta em que sessão a coisa foi feita; isso é histórico.
- Documento novo só entra se responder uma pergunta que nenhum outro responde.

## O que é histórico

`CHANGELOG.md`, os ADRs e os ciclos fechados em `roadmap/NNNN-*.md` registram o
passado: nomes de documentos e sessões citados neles podem não existir mais. O
check de docs valida os documentos vivos, ignora o corpo do CHANGELOG, das specs
de sessão e dos ADRs, e confere os índices, inclusive `adr/README.md`. Ele
também exige que todo módulo de `src/xl_utils/` apareça em
`reference/architecture.md` ou `guide/code-tour.md`.

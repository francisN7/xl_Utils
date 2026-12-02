# Regras gerais de código e design

**O que responde:** quais regras gerais o projeto segue, quando ler cada uma e
como manter as cópias. **O que não responde:** as decisões específicas do
xl_Utils, que estão em [`../adr/`](../adr/README.md) e no
[`AGENTS.md`](../../AGENTS.md).

Os três arquivos desta pasta são **cópias sem alteração** das regras gerais do
dono, mantidas num repositório próprio, fora deste projeto. O guia de
atualização dessas regras fica só no original.

| Arquivo | Versão | Quando ler |
|---|---|---|
| [`manifesto-de-codigo.md`](manifesto-de-codigo.md) | 1.0 (30/11/2026) | antes de escrever ou mudar código: os princípios |
| [`clean-code-rules.md`](clean-code-rules.md) | 2.0 (30/11/2026) | antes de escrever ou mudar código: as regras práticas |
| [`regras-de-design.md`](regras-de-design.md) | 1.0 (30/11/2026) | antes de propor ou mudar o visual, a UI ou animações |

## Prioridade

Decisão explícita do dono → regras e decisões deste projeto (`AGENTS.md`,
ADRs, `docs/reference/`) → manifesto → regras de código limpo. Em design: dono
→ projeto → regras de design. Divergências conhecidas, em que o projeto vence:

- `shared/` é uma camada decidida no ADR 0002, não um depósito genérico.
- Os limites de tamanho (20 linhas por função, 500 por arquivo) são alertas para
  avaliar, não motivo para dividir código antigo fora da tarefa.
- O tema Dracula/Alucard e os tokens de `docs/reference/ui.md` são o visual
  aprovado; aplicá-los sem mudança não exige galeria.

## Atualizar as cópias

Não edite os arquivos daqui: a mudança é feita no original e o dono avisa
quando houver versão nova. Então:

1. Copie os três arquivos por cima destes, sem alterar o conteúdo.
2. Confira com `cmp <original> docs/rules/<arquivo>` (nenhuma saída = igual).
3. Atualize as versões da tabela acima e rode o check de docs.
4. Commite só esta pasta com `docs: atualiza as regras gerais para <versões>`.

Se uma cópia aqui tiver sido alterada, não a substitua: mostre a diferença ao
dono, porque ela pode ser específica do projeto.

# Credenciais do Google

Passo a passo para criar, guardar, recuperar e trocar as credenciais que o
build embute no instalador e no AppImage (S25). Sem elas o build não segue: o
`scripts/embed_credentials.py` para e aponta para este guia.

## O que é cada valor

| Valor | Onde aparece | Para quê |
|---|---|---|
| `client_id` do cliente OAuth “App para computador” | `drive_client.json` | identifica o app no login |
| `client_secret` do mesmo cliente | `drive_client.json` | o Google o exige na troca do código e no refresh, mesmo com PKCE (testado na S25) |
| API key restrita à Picker API | `drive_picker.json` | carrega o Picker JS |
| número do projeto (só dígitos) | `drive_picker.json` | `setAppId` do Picker JS |

## O que é público e o que é segredo

Tudo que vai dentro de um app instalado pode ser extraído por quem o baixa.
Por isso, para app de desktop, o padrão é tratar o cliente OAuth como
**cliente público**:

- RFC 8252 (BCP 212), §8.5: segredo embutido em app distribuído não é
  confidencial e não serve de prova de identidade; §6: PKCE é obrigatório.
- Guia do Google para apps nativos: apps de desktop "não conseguem manter
  segredos"; use PKCE e redirecionamento em `127.0.0.1`.
- A API key do Picker vai para a página do navegador em qualquer app que use o
  Picker JS; a proteção é restringi-la por API, não escondê-la.

Ofuscar ou cifrar com uma chave que também vai no pacote não protege nada, e o
projeto não faz isso. O que é segredo de verdade, e nunca sai da máquina de
quem usa:

- o `refresh_token` de cada conta (DPAPI no Windows, chaveiro no Linux);
- o access token, que só existe em memória e no corpo da página efêmera do
  Picker (`no-store`, nonce, `127.0.0.1`);
- os segredos do GitHub, que só o passo **Build** do `release.yml` recebe.

A blindagem, então, é reduzir o que alguém consegue fazer com os valores
públicos: escopo `drive.file` (o app só vê o que criou ou o que a pessoa
escolheu no Picker), PKCE, API key só com a Picker API, projeto sem
faturamento e rotação quando preciso.

## Criar do zero

1. No [Google Cloud Console](https://console.cloud.google.com/), crie um
   projeto só para o xl_Utils. **Não vincule conta de faturamento**: sem
   faturamento, abuso de cota não vira cobrança.
2. Em **APIs e serviços → Biblioteca**, ative a **Google Drive API** e a
   **Google Picker API**.
3. Em **Google Auth Platform**: preencha a marca (nome, e-mail de suporte), o
   público (externo) e, em **Acesso a dados**, só os escopos `openid`,
   `https://www.googleapis.com/auth/userinfo.email` e
   `https://www.googleapis.com/auth/drive.file`.
4. Em **Clientes → Criar cliente**, escolha **App para computador** e baixe o
   JSON. O segredo pode aparecer só nessa hora: guarde o JSON até o passo de
   gravação abaixo e depois apague o download.
5. Em **APIs e serviços → Credenciais → Criar credenciais → Chave de API**,
   edite a chave: **Restrições de API → Restringir chave → Google Picker API**.
   Não use restrição por referenciador HTTP nem por IP: a página do Picker é
   local (`127.0.0.1`) e a chave pararia de funcionar.
6. No painel do projeto, copie o **número do projeto** (só dígitos; não é o
   ID do projeto).

## Onde gravar

### Build local (sua máquina)

| Sistema | Pasta |
|---|---|
| Windows | `%LOCALAPPDATA%\xl_utils\` |
| Linux | `~/.xl_utils/` |

- `drive_client.json`: o jeito certo é pelo próprio app (**Entrar com Google**
  → escolher o JSON baixado); ele valida e grava só o necessário. No Windows o
  segredo fica cifrado por DPAPI e o build o abre na hora de embutir.
- `drive_picker.json`: grave à mão, no formato do modelo
  `src/xl_utils/configs/drive_picker.json`:
  `{"api_key": "...", "project_number": "..."}`.

Os dois ficam fora do repositório. O `.gitignore` cobre `drive_client*.json` e
`drive_picker*.json` em qualquer pasta, e `tests/test_no_secrets.py` quebra a
suíte se um valor com formato real entrar num arquivo versionado.

### Build no GitHub Actions

Os segredos ficam num **Environment**, não no repositório inteiro:

1. **Settings → Environments → New environment** → nome `release`.
2. Em **Deployment branches and tags**, escolha **Selected branches and tags**
   e adicione só `main`.
3. Em **Environment secrets**, crie os quatro, colando só o valor:
   `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_PICKER_API_KEY` e
   `GOOGLE_PROJECT_NUMBER`.

Só os jobs `windows` e `linux` do `release.yml` declaram `environment:
release`, e só o passo **Build** recebe os valores, por variável de ambiente.
O GitHub mascara cada um no log. Nunca passe valor por argumento de comando,
`echo` ou arquivo commitado.

## Conferir

- O build imprime só a fonte: `Credenciais do Google embutidas (fonte:
  arquivos locais)` ou `(fonte: variáveis de ambiente)`.
- Depois do `flet pack`, o build roda
  `scripts/embed_credentials.py check --bundle <app>`, devolve os modelos
  vazios ao venv de `artifacts/` e o smoke test do CI repete o `check` no app
  instalado (Windows) ou extraído (Linux).
- No app instalado, **Entrar com Google** abre o navegador direto, sem pedir o
  JSON, e o botão do Drive abre o Picker JS.

## Perdeu, vazou ou quer trocar

| Situação | O que fazer | Efeito em quem já usa |
|---|---|---|
| Perdeu o `drive_picker.json` | Copie a API key em **Credenciais** e o número no painel; grave de novo | nenhum |
| Perdeu o JSON do cliente, mas o app desta máquina já o importou | nada: o build lê o arquivo de `%LOCALAPPDATA%`/`~/.xl_utils` | nenhum |
| Perdeu o segredo do cliente (não aparece mais no Console) | No mesmo cliente, **Adicionar segredo**; atualize o arquivo local (reimporte) e o `GOOGLE_CLIENT_SECRET`; gere e publique a versão nova; só então desative o segredo antigo | versões antigas param de renovar o token quando o segredo antigo for desativado: atualize o app |
| Sem a opção de novo segredo, ou o cliente foi apagado | Crie outro cliente **App para computador** e siga “Criar do zero” a partir do passo 4 | todos entram com Google de novo |
| API key usada por terceiros (cota estourando) | Crie outra chave com a mesma restrição, troque local e no GitHub, gere versão nova, apague a antiga | nas versões antigas o Picker JS para de abrir (o Google recusa a chave e o app espera até o tempo-limite): atualize o app |
| Segredo do GitHub exposto ou Environment alterado sem você | Gire os quatro valores como acima e revise **Settings → Environments** e o histórico do `release.yml` | como nas linhas acima |

Sempre que trocar algo, rode o build e confirme o `ok` do `check` antes de
publicar a release.

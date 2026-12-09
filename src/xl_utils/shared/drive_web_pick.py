"""Escolha de arquivos e pastas do Drive pelo Picker JavaScript (ADR 0026).

O Picker de apps desktop (``drive_pick``) pede consentimento a cada escolha. O
Picker JavaScript não: ele recebe o token de acesso da conta do app
(``setOAuthToken``) e só precisa de uma **API key** e do **número do projeto**
do Google Cloud. Os dois são públicos por natureza, mas ficam fora do Git: o
pacote traz ``configs/drive_picker.json`` vazio e o valor real fica ao lado do
cliente OAuth (``%LOCALAPPDATA%/xl_utils/drive_picker.json`` ou
``~/.xl_utils/``). Sem eles, o app continua no Picker de desktop.

A página é servida por um servidor efêmero em ``127.0.0.1``, num caminho com
nonce, com ``no-store``, e o servidor morre com a resposta. O token só existe
no corpo dessa página: nunca em URL, log ou mensagem de erro. Como o Picker não
chama o callback quando o token é recusado (403), a espera tem tempo-limite, a
aba avisa ao ser fechada e o app pode cancelar.
"""

from __future__ import annotations

import hmac
import json
import re
import secrets
import threading
import time
from collections.abc import Sequence
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, HTTPServer
from importlib import resources
from pathlib import Path
from typing import Any, TypeGuard

from xl_utils.shared.drive import FOLDER_MIME, SPREADSHEET_MIMES
from xl_utils.shared.drive_auth import DriveAuthError, DriveConfigError, client_path
from xl_utils.shared.drive_pick import PickedFiles, open_in_browser

PICKER_FILE = "drive_picker.json"
#: Navegar por pastas leva mais que o consentimento do Picker de desktop.
WEB_PICK_TIMEOUT = 300
MAX_EVENT_BYTES = 16 * 1024
_POLL_SECONDS = 0.5
_FILE_ID = re.compile(r"[A-Za-z0-9_-]{1,200}")
_LOAD_FAILED = (
    "Não foi possível carregar o seletor do Google. Verifique a conexão e "
    "tente de novo."
)
_TIMED_OUT = (
    "O seletor do Drive não respondeu a tempo. Confira se a página abriu no "
    "navegador e tente de novo; se o Google mostrou um erro, saia e entre de "
    "novo na conta."
)
# A API key do Google tem 39 caracteres de base64 URL; o número do projeto,
# só dígitos. O formato é conferido sem nunca ecoar o valor em mensagem.
_API_KEY = re.compile(r"[A-Za-z0-9_-]{20,100}")
_PROJECT_NUMBER = re.compile(r"[0-9]{1,20}")


@dataclass(frozen=True, slots=True)
class PickerConfig:
    """API key (restrita à Google Picker API) e número do projeto."""

    api_key: str = field(repr=False)
    project_number: str


def picker_path() -> Path:
    """Arquivo local da config do Picker, na mesma pasta do cliente OAuth."""
    return client_path().parent / PICKER_FILE


def pick_in_browser(
    config: PickerConfig,
    token: str,
    *,
    multiple: bool = False,
    folders: bool = False,
    mimetypes: Sequence[str] = SPREADSHEET_MIMES,
    timeout: float = WEB_PICK_TIMEOUT,
    cancel: threading.Event | None = None,
    open_browser: bool = True,
) -> PickedFiles:
    """Abre o Picker JS no navegador padrão e devolve os IDs escolhidos.

    ``token`` é o token de acesso já renovado da conta do app: a concessão de
    cada arquivo vale para ele, sem segundo OAuth (``access_token`` volta
    vazio). ``folders`` troca para a visão só de pastas, com seleção de pasta;
    ``mimetypes`` é o que a ferramenta lê. Cancelar no Picker, fechar a aba ou
    setar ``cancel`` devolve uma escolha vazia, que não é erro. Tempo esgotado
    ou falha ao carregar o Picker viram ``DriveAuthError`` com texto claro.
    """
    page = _page(
        config,
        token,
        multiple=multiple,
        folders=folders,
        mimetypes=mimetypes,
    )
    server = _PickerPage(page, multiple=multiple)
    try:
        if open_browser:
            open_in_browser(server.url)
        event = server.wait(timeout, cancel or threading.Event())
    finally:
        server.close()
    if event is None:
        raise DriveAuthError(_TIMED_OUT)
    if "error" in event:
        raise DriveAuthError(_LOAD_FAILED)
    return PickedFiles(ids=tuple(event.get("ids", ())))


def load_picker_config(path: Path | None = None) -> PickerConfig | None:
    """Carrega a config do Picker JS; ``None`` quando ela não foi preenchida.

    Ordem: caminho explícito, arquivo local e, por fim, o modelo empacotado.
    Os dois campos vazios significam "usar o Picker de desktop". Um campo só ou
    um valor fora do formato é erro de configuração, com texto que não repete
    a key.
    """
    if path is None:
        local = picker_path()
        path = local if local.exists() else None
    if path is not None:
        return _parse(_read(path), path.name)
    resource = resources.files("xl_utils.configs").joinpath(PICKER_FILE)
    try:
        raw = resource.read_text(encoding="utf-8")
    except OSError:
        return None
    return _parse(raw, PICKER_FILE)


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise DriveConfigError(f"Não foi possível ler {path.name}.") from error


def _parse(raw: str, source: str) -> PickerConfig | None:
    try:
        data = json.loads(raw)
    except ValueError as error:
        raise DriveConfigError(f"{source}: JSON inválido.") from error
    if not isinstance(data, dict):
        raise DriveConfigError(f"{source}: esperado um objeto JSON.")
    api_key = _text(data.get("api_key"))
    project_number = _text(data.get("project_number"))
    if not api_key and not project_number:
        return None
    if not api_key or not project_number:
        raise DriveConfigError(
            f"{source}: preencha a API key e o número do projeto do Google "
            "Cloud, ou deixe os dois vazios para usar o seletor de desktop."
        )
    if not _API_KEY.fullmatch(api_key):
        raise DriveConfigError(f"{source}: a API key não parece uma chave do Google.")
    if not _PROJECT_NUMBER.fullmatch(project_number):
        raise DriveConfigError(
            f"{source}: o número do projeto deve ter só dígitos (não é o ID do "
            "projeto)."
        )
    return PickerConfig(api_key=api_key, project_number=project_number)


def _text(value: object) -> str:
    """Campo de texto aparado; número inteiro no JSON também vale."""
    if isinstance(value, bool):
        return ""
    if isinstance(value, int):
        return str(value)
    return value.strip() if isinstance(value, str) else ""


# Página do Picker. ``__CONFIG__`` recebe um JSON com ``<``, ``>`` e ``&``
# escapados, para nenhum valor fechar o ``<script>``. Os eventos voltam por
# POST no mesmo caminho com nonce; ao fechar a aba, ``sendBeacon`` avisa o app.
_PAGE = """<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>xl_Utils · Google Drive</title>
<style>
body{font-family:system-ui,sans-serif;margin:0;padding:2rem;
background:#f8f8f2;color:#282a36}
@media (prefers-color-scheme:dark){body{background:#282a36;color:#f8f8f2}}
</style></head>
<body><h1 id="status">Abrindo o Google Drive…</h1>
<script>
const CONFIG = __CONFIG__;
let sent = false;
function finish(event, message) {
  if (sent) return;
  sent = true;
  const body = JSON.stringify(event);
  fetch(CONFIG.done, {method: "POST", body: body, keepalive: true})
    .catch(() => navigator.sendBeacon(CONFIG.done, body));
  document.getElementById("status").textContent = message;
}
function onPicked(data) {
  const picker = google.picker;
  const action = data[picker.Response.ACTION];
  if (action === picker.Action.PICKED) {
    const ids = data[picker.Response.DOCUMENTS].map((doc) => doc.id);
    finish({ids: ids}, "Pronto. Volte ao xl_Utils e feche esta aba.");
  } else if (action === picker.Action.CANCEL) {
    finish({cancel: true}, "Nada escolhido. Volte ao xl_Utils e feche esta aba.");
  }
}
function build() {
  try {
    const picker = google.picker;
    const view = CONFIG.folders
      ? new picker.DocsView(picker.ViewId.FOLDERS)
          .setParent("root").setSelectFolderEnabled(true)
          .setMimeTypes(CONFIG.mimes)
      : new picker.DocsView(picker.ViewId.DOCS)
          .setParent("root").setIncludeFolders(true)
          .setMimeTypes(CONFIG.mimes);
    let builder = new picker.PickerBuilder()
      .setDeveloperKey(CONFIG.apiKey).setAppId(CONFIG.appId)
      .setOAuthToken(CONFIG.token).setLocale("pt-BR")
      .addView(view).setCallback(onPicked);
    if (CONFIG.multiple) {
      builder = builder.enableFeature(picker.Feature.MULTISELECT_ENABLED);
    }
    builder.build().setVisible(true);
    document.getElementById("status").textContent =
      "Escolha no seletor do Google Drive.";
  } catch (error) {
    failed();
  }
}
function failed() {
  finish({error: "load"}, "Não foi possível abrir o Google Drive. Volte ao xl_Utils.");
}
function onApi() { gapi.load("picker", {callback: build, onerror: failed}); }
window.addEventListener("pagehide", () => {
  if (!sent) { sent = true; navigator.sendBeacon(CONFIG.done, '{"cancel":true}'); }
});
</script>
<script src="https://apis.google.com/js/api.js" onload="onApi()" onerror="failed()">
</script>
</body></html>
"""


def _page(
    config: PickerConfig,
    token: str,
    *,
    multiple: bool,
    folders: bool,
    mimetypes: Sequence[str],
) -> str:
    """Monta a página sem o caminho de retorno (o servidor completa o nonce)."""
    shown = (FOLDER_MIME,) if folders else (*mimetypes, FOLDER_MIME)
    values = {
        "apiKey": config.api_key,
        "appId": config.project_number,
        "token": token,
        "mimes": ",".join(shown),
        "folders": folders,
        "multiple": multiple,
        "done": "__DONE__",
    }
    return _PAGE.replace("__CONFIG__", _script_json(values))


def _script_json(values: dict[str, Any]) -> str:
    """JSON seguro dentro de ``<script>``: nada de ``</script>`` ou entidade."""
    raw = json.dumps(values, ensure_ascii=False)
    return raw.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


class _PickerPage:
    """Serve a página do Picker e espera um único evento final."""

    def __init__(self, page: str, *, multiple: bool) -> None:
        self._nonce = secrets.token_urlsafe(24)
        self._multiple = multiple
        self._event: dict[str, Any] | None = None
        self._done = threading.Event()
        self._server = HTTPServer(("127.0.0.1", 0), self._handler())
        self._server.timeout = _POLL_SECONDS
        self._body = page.replace("__DONE__", f"/done/{self._nonce}").encode()

    @property
    def origin(self) -> str:
        """Origem própria; o ``Host`` de toda requisição tem de bater com ela."""
        return f"http://127.0.0.1:{self._server.server_port}"

    @property
    def url(self) -> str:
        """Endereço da página, com o nonce no caminho."""
        return f"{self.origin}/p/{self._nonce}"

    def wait(self, timeout: float, cancel: threading.Event) -> dict[str, Any] | None:
        """Serve até chegar um evento final, o app cancelar ou o tempo acabar."""
        deadline = time.monotonic() + timeout
        while not self._done.is_set() and time.monotonic() < deadline:
            if cancel.is_set():
                return {"cancel": True}
            self._server.handle_request()
        return self._event

    def close(self) -> None:
        """Fecha a porta; a página antiga deixa de responder."""
        self._server.server_close()

    def _accept(self, raw: bytes) -> bool:
        """Valida o evento da página; só um evento final encerra a espera."""
        try:
            event = json.loads(raw)
        except ValueError:
            return False
        if not isinstance(event, dict):
            return False
        if event.get("cancel") is True:
            self._finish({"cancel": True})
            return True
        if isinstance(event.get("error"), str):
            self._finish({"error": "load"})
            return True
        ids = event.get("ids")
        if not _valid_ids(ids, multiple=self._multiple):
            return False
        self._finish({"ids": tuple(ids)})
        return True

    def _finish(self, event: dict[str, Any]) -> None:
        self._event = event
        self._done.set()

    def _handler(self) -> type[BaseHTTPRequestHandler]:
        outer = self

        class Handler(BaseHTTPRequestHandler):
            # Conexão aberta sem requisição (pré-conexão do navegador) não pode
            # travar o laço de espera, que também confere cancelar e prazo.
            timeout = 5

            def log_message(self, *_args: object) -> None:
                return  # a página carrega o token: nada de log de acesso

            def do_GET(self) -> None:
                if not self._trusted(f"/p/{outer._nonce}"):
                    return
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(outer._body)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("Referrer-Policy", "no-referrer")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("X-Frame-Options", "DENY")
                self.end_headers()
                self.wfile.write(outer._body)

            def do_POST(self) -> None:
                if not self._trusted(f"/done/{outer._nonce}"):
                    return
                try:
                    size = int(self.headers.get("Content-Length", "0"))
                except ValueError:
                    size = -1
                if not 0 < size <= MAX_EVENT_BYTES:
                    self.send_error(413)
                    return
                if not outer._accept(self.rfile.read(size)):
                    self.send_error(400)
                    return
                self.send_response(204)
                self.end_headers()

            def _trusted(self, expected: str) -> bool:
                """Confere o caminho com nonce, o ``Host`` e a ``Origin``."""
                host = self.headers.get("Host", "")
                origin = self.headers.get("Origin")
                if f"http://{host}" != outer.origin or origin not in (
                    None,
                    outer.origin,
                ):
                    self.send_error(403)
                    return False
                if not hmac.compare_digest(self.path.encode(), expected.encode()):
                    self.send_error(404)
                    return False
                return True

        return Handler


def _valid_ids(ids: object, *, multiple: bool) -> TypeGuard[list[str]]:
    """IDs do Drive em lista não vazia; um só quando a ferramenta pede um."""
    if not isinstance(ids, list) or not ids:
        return False
    if not multiple and len(ids) > 1:
        return False
    return all(isinstance(item, str) and _FILE_ID.fullmatch(item) for item in ids)


__all__ = [
    "PickerConfig",
    "load_picker_config",
    "pick_in_browser",
    "picker_path",
]

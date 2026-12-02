"""Embute as credenciais do Google na cópia do build, nunca no repositório (S25).

Uso (sempre com o Python do venv do build, que tem o ``xl_utils`` do wheel):

    python -I scripts/embed_credentials.py embed   --target <venv>/.../xl_utils/configs
    python -I scripts/embed_credentials.py restore --target <venv>/.../xl_utils/configs
    python -I scripts/embed_credentials.py check   --bundle <app instalado ou extraído>

Fontes do ``embed``, nesta ordem, sem misturar:

1. Ambiente (CI): ``GOOGLE_CLIENT_ID``, ``GOOGLE_CLIENT_SECRET``,
   ``GOOGLE_PICKER_API_KEY`` e ``GOOGLE_PROJECT_NUMBER``. Se qualquer uma
   existir, todas são exigidas.
2. Arquivos locais do dono: ``drive_client.json`` e ``drive_picker.json`` em
   ``%LOCALAPPDATA%/xl_utils/`` (Linux: ``~/.xl_utils/``). No Windows o segredo
   do cliente está cifrado por DPAPI e é aberto aqui.

Sem credenciais completas o build não segue. Nenhum valor sai em tela, log,
argumento de linha de comando ou mensagem de erro: só nomes de campo e
caminhos. O passo a passo para gerar ou recuperar as credenciais está em
``docs/guide/credenciais-google.md``.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path

from xl_utils.shared.drive_auth import (
    CLIENT_FILE,
    ClientConfig,
    DriveError,
    client_path,
    load_client,
)
from xl_utils.shared.drive_web_pick import (
    PICKER_FILE,
    PickerConfig,
    load_picker_config,
    picker_path,
)

GUIDE = "docs/guide/credenciais-google.md"
GUIDE_URL = "https://github.com/francisN7/xl_Utils/blob/main/" + GUIDE

ENV_CLIENT_ID = "GOOGLE_CLIENT_ID"
ENV_CLIENT_SECRET = "GOOGLE_CLIENT_SECRET"
ENV_API_KEY = "GOOGLE_PICKER_API_KEY"
ENV_PROJECT_NUMBER = "GOOGLE_PROJECT_NUMBER"
ENV_NAMES = (ENV_CLIENT_ID, ENV_CLIENT_SECRET, ENV_API_KEY, ENV_PROJECT_NUMBER)

# Mesmo conteúdo dos modelos de src/xl_utils/configs (conferido em teste).
CLIENT_TEMPLATE = {
    "installed": {
        "client_id": "",
        "client_secret": "",
        "auth_uri": "https://accounts.google.com/o/oauth2/v2/auth",
        "token_uri": "https://oauth2.googleapis.com/token",
        "redirect_uris": ["http://127.0.0.1"],
    }
}
PICKER_TEMPLATE = {"api_key": "", "project_number": ""}


class CredentialsError(Exception):
    """Falta ou erro nas credenciais; a mensagem nunca repete um valor."""


def collect(environ: Mapping[str, str]) -> tuple[dict, dict, str]:
    """Junta os dois JSON do ambiente ou dos arquivos locais, sem validar."""
    present = [name for name in ENV_NAMES if environ.get(name, "").strip()]
    if present:
        missing = [name for name in ENV_NAMES if name not in present]
        if missing:
            raise CredentialsError(
                "faltam variáveis de ambiente: " + ", ".join(missing) + "."
            )
        client = {
            "installed": {
                **CLIENT_TEMPLATE["installed"],
                "client_id": environ[ENV_CLIENT_ID].strip(),
                "client_secret": environ[ENV_CLIENT_SECRET].strip(),
            }
        }
        picker = {
            "api_key": environ[ENV_API_KEY].strip(),
            "project_number": environ[ENV_PROJECT_NUMBER].strip(),
        }
        return client, picker, "variáveis de ambiente"

    client_file, picker_file = client_path(), picker_path()
    missing_files = [str(p) for p in (client_file, picker_file) if not p.is_file()]
    if missing_files:
        raise CredentialsError(
            "nenhuma variável GOOGLE_* no ambiente e faltam os arquivos locais: "
            + ", ".join(missing_files)
            + "."
        )
    client, picker = _load(client_file, picker_file)
    # O as_installed() devolve o segredo em texto (no Windows, aberto do DPAPI).
    payload = {"api_key": picker.api_key, "project_number": picker.project_number}
    return client.as_installed(), payload, "arquivos locais"


def embed(target: Path, environ: Mapping[str, str]) -> str:
    """Grava as credenciais em ``target`` e confere o que gravou.

    Se a conferência falhar, os modelos vazios voltam antes do erro subir.
    """
    _require_dir(target)
    client, picker, source = collect(environ)
    _write_json(target / CLIENT_FILE, client)
    _write_json(target / PICKER_FILE, picker)
    try:
        check_configs(target)
    except CredentialsError:
        restore(target)
        raise
    return source


def restore(target: Path) -> None:
    """Volta os modelos vazios na cópia do build."""
    _require_dir(target)
    _write_json(target / CLIENT_FILE, CLIENT_TEMPLATE)
    _write_json(target / PICKER_FILE, PICKER_TEMPLATE)


def check_configs(configs: Path) -> None:
    """Confere que a pasta ``configs`` tem cliente e Picker completos."""
    _load(configs / CLIENT_FILE, configs / PICKER_FILE)


def find_configs(bundle: Path) -> Path:
    """Acha ``xl_utils/configs`` dentro do app instalado ou extraído."""
    matches = sorted(bundle.rglob(f"xl_utils/configs/{CLIENT_FILE}"))
    if not matches:
        raise CredentialsError(f"xl_utils/configs/{CLIENT_FILE} não está em {bundle}.")
    if len(matches) > 1:
        raise CredentialsError(f"mais de um xl_utils/configs em {bundle}.")
    return matches[0].parent


def main(
    argv: Sequence[str] | None = None, environ: Mapping[str, str] | None = None
) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("embed", "restore"):
        sub.add_parser(name).add_argument("--target", type=Path, required=True)
    sub.add_parser("check").add_argument("--bundle", type=Path, required=True)
    args = parser.parse_args(argv)
    env = os.environ if environ is None else environ
    try:
        if args.command == "embed":
            source = embed(args.target, env)
            print(f"Credenciais do Google embutidas (fonte: {source}).")
        elif args.command == "restore":
            restore(args.target)
            print("Modelos vazios restaurados na cópia do build.")
        else:
            check_configs(find_configs(args.bundle))
            print("ok: cliente OAuth e Picker JS embutidos no app.")
    except CredentialsError as error:
        print(_failure(str(error), args.command), file=sys.stderr)
        return 1
    except OSError as error:
        # Só o tipo e o arquivo: nada do conteúdo.
        print(
            _failure(f"{type(error).__name__} em {error.filename}", args.command),
            file=sys.stderr,
        )
        return 1
    return 0


def _failure(reason: str, command: str) -> str:
    if command != "embed":
        return f"ERRO: {reason}"
    return "\n".join(
        [
            f"ERRO: credenciais do Google incompletas; o build não segue. {reason}",
            "",
            "Como gerar, recuperar ou trocar as credenciais e onde gravá-las:",
            f"  {GUIDE}",
            f"  {GUIDE_URL}",
            f"Build local: {client_path()} e {picker_path()}.",
            "Build no GitHub: segredos "
            + ", ".join(ENV_NAMES)
            + " no Environment release.",
        ]
    )


def _load(client_file: Path, picker_file: Path) -> tuple[ClientConfig, PickerConfig]:
    """Valida os dois arquivos com as regras do app; erro sem valor nenhum."""
    try:
        client = load_client(client_file)
        picker = load_picker_config(picker_file)
    except DriveError as error:
        raise CredentialsError(str(error)) from None
    if not client.client_secret:
        raise CredentialsError(f"{client_file.name}: falta o client_secret.")
    if picker is None:
        raise CredentialsError(
            f"{picker_file.name}: preencha a API key e o número do projeto."
        )
    return client, picker


def _require_dir(target: Path) -> None:
    if not target.is_dir():
        raise CredentialsError(f"a pasta configs do build não existe: {target}.")


def _write_json(path: Path, payload: dict) -> None:
    temporary = path.with_name(f"{path.name}.tmp")
    temporary.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    os.replace(temporary, path)


if __name__ == "__main__":
    raise SystemExit(main())

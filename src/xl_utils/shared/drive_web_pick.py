"""Escolha de arquivos e pastas do Drive pelo Picker JavaScript (ADR 0026).

O Picker de apps desktop (``drive_pick``) pede consentimento a cada escolha. O
Picker JavaScript não: ele recebe o token de acesso da conta do app
(``setOAuthToken``) e só precisa de uma **API key** e do **número do projeto**
do Google Cloud. Os dois são públicos por natureza, mas ficam fora do Git: o
pacote traz ``configs/drive_picker.json`` vazio e o valor real fica ao lado do
cliente OAuth (``%LOCALAPPDATA%/xl_utils/drive_picker.json`` ou
``~/.xl_utils/``). Sem eles, o app continua no Picker de desktop.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from importlib import resources
from pathlib import Path

from xl_utils.shared.drive_auth import DriveConfigError, client_path

PICKER_FILE = "drive_picker.json"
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


__all__ = ["PickerConfig", "load_picker_config", "picker_path"]

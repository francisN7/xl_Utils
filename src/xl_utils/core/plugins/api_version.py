"""Versão da API de plugins e SemVer do manifesto (ADR 0035).

Não importa a validação do manifesto: é a base da cadeia de módulos.
"""

from __future__ import annotations

import re
from typing import Any, Literal

from xl_utils.core.plugins.errors import ManifestError

API_VERSION = 3
# Minor mais nova de cada major aceita: campos opcionais novos sobem a minor
# (ADR 0035). A 2 segue ao lado da 3, que é a atual.
MAX_MINOR = {2: 3, 3: 0}
API_MINOR = MAX_MINOR[API_VERSION]
SUPPORTED_API_VERSIONS = frozenset(MAX_MINOR)
# Versões que já existiram e saíram: o motivo aparece na listagem e no check.
RETIRED_API_VERSIONS = {
    1: "a API 1 foi aposentada; migre para a 2 (leitura por request.reader)",
}

_SEMVER_RE = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$")
_API_TEXT_RE = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)$")


def api_label(major: int, minor: int = 0) -> str:
    """Formata a versão da API para a tela e a CLI."""
    return f"{major}.{minor}" if minor else str(major)


def read_api_version(raw: Any, source: str) -> tuple[int, int]:
    """Lê ``3`` (inteiro, minor 0) ou ``"2.1"`` (texto MAJOR.MINOR)."""
    if type(raw) is int:
        return raw, 0
    if isinstance(raw, float):
        raise ManifestError(
            "manifest_invalid",
            f"{source}: 'api_version' com minor vai entre aspas, como \"2.1\".",
        )
    if isinstance(raw, str):
        match = _API_TEXT_RE.fullmatch(raw)
        if match:
            return int(match[1]), int(match[2])
    raise ManifestError(
        "manifest_invalid",
        f"{source}: 'api_version' deve ser inteiro (2 ou 3) ou texto \"2.1\".",
    )


def parse_semver(
    value: str,
    *,
    field: str,
    source: str,
) -> tuple[int, int, int]:
    """Converte ``X.Y.Z`` em tupla comparável."""
    match = _SEMVER_RE.fullmatch(value)
    if match is None:
        raise ManifestError(
            "manifest_invalid",
            f"{source}: '{field}' deve ser SemVer X.Y.Z.",
        )
    major, minor, patch = (int(part) for part in match.groups())
    return major, minor, patch


def compare_versions(
    installed: str, incoming: str
) -> Literal["newer", "same", "older"]:
    """Diz como a versão do pacote se situa em relação à instalada."""
    current = parse_semver(installed, field="version", source="instalada")
    offered = parse_semver(incoming, field="version", source="pacote")
    if offered == current:
        return "same"
    return "newer" if offered > current else "older"

"""Leitores de campo do ``plugin.toml``: tabelas, textos, chaves e booleanos."""

from __future__ import annotations

import re
from typing import Any

from xl_utils.core.plugins.errors import ManifestError

_KEY_RE = re.compile(r"^[a-z][a-z0-9_]{0,31}$")


def text_list(
    table: dict[str, Any],
    key: str,
    source: str,
    *,
    section: str,
    max_items: int,
    max_len: int,
) -> list[str]:
    raw = table.get(key, [])
    if not isinstance(raw, list):
        raise ManifestError(
            "manifest_invalid",
            f"{source}: '{key}' em {section} deve ser lista.",
        )
    if len(raw) > max_items:
        raise ManifestError(
            "manifest_invalid",
            f"{source}: no máximo {max_items} itens em '{key}'.",
        )
    values: list[str] = []
    for item in raw:
        if not isinstance(item, str) or not 1 <= len(item) <= max_len:
            raise ManifestError(
                "manifest_invalid",
                f"{source}: item inválido em '{key}'.",
            )
        if any(ord(char) < 32 for char in item):
            raise ManifestError(
                "manifest_invalid",
                f"{source}: controle em '{key}'.",
            )
        values.append(item)
    return values


def read_table(
    raw: Any,
    section: str,
    source: str,
    *,
    required: bool,
) -> dict[str, Any]:
    if raw is None:
        if required:
            raise ManifestError(
                "manifest_invalid",
                f"{source}: falta a tabela {section}.",
            )
        return {}
    if not isinstance(raw, dict):
        raise ManifestError(
            "manifest_invalid",
            f"{source}: {section} deve ser tabela.",
        )
    return raw


def check_keys(
    table: dict[str, Any],
    allowed: frozenset[str],
    section: str,
    source: str,
) -> None:
    unknown = sorted(set(table) - allowed)
    if unknown:
        raise ManifestError(
            "manifest_invalid",
            f"{source}: chave desconhecida em {section}: {', '.join(unknown)}.",
        )


def required_text(
    table: dict[str, Any],
    key: str,
    source: str,
    *,
    max_len: int,
) -> str:
    value = optional_text(table, key, source, max_len=max_len)
    if not value:
        raise ManifestError(
            "manifest_invalid",
            f"{source}: campo '{key}' obrigatório.",
        )
    return value


def optional_text(
    table: dict[str, Any],
    key: str,
    source: str,
    *,
    max_len: int,
) -> str:
    if key not in table:
        return ""
    value = table[key]
    if not isinstance(value, str):
        raise ManifestError(
            "manifest_invalid",
            f"{source}: '{key}' deve ser texto.",
        )
    if len(value) > max_len:
        raise ManifestError(
            "manifest_invalid",
            f"{source}: '{key}' passa de {max_len} caracteres.",
        )
    if any(ord(char) < 32 for char in value):
        raise ManifestError(
            "manifest_invalid",
            f"{source}: '{key}' contém caractere de controle.",
        )
    return value


def read_key(table: dict[str, Any], key: str, source: str, section: str) -> str:
    value = required_text(table, key, source, max_len=32)
    if not _KEY_RE.fullmatch(value):
        raise ManifestError(
            "manifest_invalid",
            f"{source}: chave inválida em {section}: {value!r}.",
        )
    return value


def read_bool(
    table: dict[str, Any],
    key: str,
    source: str,
    *,
    default: bool,
) -> bool:
    value = table.get(key, default)
    if type(value) is not bool:
        raise ManifestError(
            "manifest_invalid",
            f"{source}: '{key}' deve ser booleano.",
        )
    return value

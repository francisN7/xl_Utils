"""Validação das ``[[options]]`` do ``plugin.toml``, uma função por tipo."""

from __future__ import annotations

from typing import Any

from xl_utils.core.plugins.errors import ManifestError
from xl_utils.core.plugins.manifest_fields import (
    check_keys,
    optional_text,
    read_key,
    read_table,
    required_text,
)
from xl_utils.core.plugins.manifest_model import (
    MAX_OPTIONS,
    MAX_TEXT_LENGTH,
    OptionSpec,
)

_OPTION_KEYS = frozenset(
    {"choices", "default", "help", "key", "label", "max", "min", "type"}
)
_KINDS = ("text", "int", "bool", "choice")


def parse_options(raw: Any, source: str) -> list[OptionSpec]:
    """Valida a lista ``[[options]]`` e devolve as opções tipadas."""
    if raw is None:
        return []
    if not isinstance(raw, list):
        raise ManifestError("manifest_invalid", f"{source}: 'options' deve ser lista.")
    if len(raw) > MAX_OPTIONS:
        raise ManifestError(
            "manifest_invalid",
            f"{source}: no máximo {MAX_OPTIONS} opções.",
        )
    options: list[OptionSpec] = []
    seen: set[str] = set()
    for index, item in enumerate(raw):
        entry = read_table(item, f"[[options]][{index}]", source, required=True)
        check_keys(entry, _OPTION_KEYS, f"[[options]][{index}]", source)
        key = read_key(entry, "key", source, f"[[options]][{index}]")
        if key in seen:
            raise ManifestError(
                "duplicate_option",
                f"{source}: chave de opção repetida: {key}.",
            )
        seen.add(key)
        options.append(_one_option(entry, source, key))
    return options


def _one_option(entry: dict[str, Any], source: str, key: str) -> OptionSpec:
    label = required_text(entry, "label", source, max_len=60)
    kind = required_text(entry, "type", source, max_len=10)
    if kind not in _KINDS:
        raise ManifestError(
            "manifest_invalid",
            f"{source}: tipo desconhecido em '{key}': {kind}.",
        )
    help_text = optional_text(entry, "help", source, max_len=200)
    if kind != "int" and ("min" in entry or "max" in entry):
        raise ManifestError(
            "manifest_invalid",
            f"{source}: min/max só valem para int.",
        )
    if kind != "choice" and "choices" in entry:
        raise ManifestError(
            "manifest_invalid",
            f"{source}: choices só vale para choice.",
        )
    if kind == "choice":
        return _choice_option(entry, source, key, label, help_text)
    if kind == "text":
        return _text_option(entry, source, key, label, help_text)
    if kind == "bool":
        return _bool_option(entry, source, key, label, help_text)
    return _int_option(entry, source, key, label, help_text)


def _choice_option(
    entry: dict[str, Any],
    source: str,
    key: str,
    label: str,
    help_text: str,
) -> OptionSpec:
    choices = _choices(entry, source, key)
    if "default" not in entry:
        raise ManifestError(
            "manifest_invalid",
            f"{source}: '{key}' do tipo choice exige default.",
        )
    default = entry["default"]
    if not isinstance(default, str) or default not in choices:
        raise ManifestError(
            "manifest_invalid",
            f"{source}: default de '{key}' não está em choices.",
        )
    return OptionSpec(
        key=key,
        label=label,
        kind="choice",
        default=default,
        choices=choices,
        help=help_text,
    )


def _text_option(
    entry: dict[str, Any],
    source: str,
    key: str,
    label: str,
    help_text: str,
) -> OptionSpec:
    return OptionSpec(
        key=key,
        label=label,
        kind="text",
        default=_text_default(entry, source, key),
        help=help_text,
    )


def _bool_option(
    entry: dict[str, Any],
    source: str,
    key: str,
    label: str,
    help_text: str,
) -> OptionSpec:
    default = entry.get("default", False)
    if type(default) is not bool:
        raise ManifestError(
            "manifest_invalid",
            f"{source}: default de '{key}' deve ser booleano.",
        )
    return OptionSpec(
        key=key, label=label, kind="bool", default=default, help=help_text
    )


def _int_option(
    entry: dict[str, Any],
    source: str,
    key: str,
    label: str,
    help_text: str,
) -> OptionSpec:
    minimum, maximum = _bounds(entry, source, key)
    default = entry.get("default", 0)
    if type(default) is not int:
        raise ManifestError(
            "manifest_invalid",
            f"{source}: default de '{key}' deve ser inteiro.",
        )
    if minimum is not None and default < minimum:
        raise ManifestError(
            "manifest_invalid",
            f"{source}: default de '{key}' abaixo do mínimo.",
        )
    if maximum is not None and default > maximum:
        raise ManifestError(
            "manifest_invalid",
            f"{source}: default de '{key}' acima do máximo.",
        )
    return OptionSpec(
        key=key,
        label=label,
        kind="int",
        default=default,
        help=help_text,
        min=minimum,
        max=maximum,
    )


def _choices(entry: dict[str, Any], source: str, key: str) -> tuple[str, ...]:
    raw = entry.get("choices")
    if not isinstance(raw, list) or not 2 <= len(raw) <= 50:
        raise ManifestError(
            "manifest_invalid",
            f"{source}: '{key}' exige de 2 a 50 choices.",
        )
    choices: list[str] = []
    for item in raw:
        if not isinstance(item, str) or not 1 <= len(item) <= 60:
            raise ManifestError(
                "manifest_invalid",
                f"{source}: choice inválido em '{key}'.",
            )
        if item in choices:
            raise ManifestError(
                "manifest_invalid",
                f"{source}: choice repetido em '{key}': {item}.",
            )
        choices.append(item)
    return tuple(choices)


def _text_default(entry: dict[str, Any], source: str, key: str) -> str:
    default = entry.get("default", "")
    if not isinstance(default, str):
        raise ManifestError(
            "manifest_invalid",
            f"{source}: default de '{key}' deve ser texto.",
        )
    if len(default) > MAX_TEXT_LENGTH:
        raise ManifestError(
            "manifest_invalid",
            f"{source}: default de '{key}' passa de {MAX_TEXT_LENGTH} caracteres.",
        )
    return default


def _bounds(
    entry: dict[str, Any],
    source: str,
    key: str,
) -> tuple[int | None, int | None]:
    minimum = entry.get("min")
    maximum = entry.get("max")
    if minimum is not None and type(minimum) is not int:
        raise ManifestError(
            "manifest_invalid",
            f"{source}: min de '{key}' deve ser inteiro.",
        )
    if maximum is not None and type(maximum) is not int:
        raise ManifestError(
            "manifest_invalid",
            f"{source}: max de '{key}' deve ser inteiro.",
        )
    if minimum is not None and maximum is not None and minimum > maximum:
        raise ManifestError(
            "manifest_invalid",
            f"{source}: min de '{key}' maior que max.",
        )
    return minimum, maximum

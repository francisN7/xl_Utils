"""Leitura e validação do ``plugin.toml``.

Entrada: bytes ou texto do manifesto.
Saída: ``PluginManifest`` tipado, sem importar código do plugin.
Erros: ``ManifestError`` com código estável.
"""

from __future__ import annotations

import re
import tomllib
from typing import Any

from xl_utils.core.plugins.api_version import (
    API_MINOR,
    API_VERSION,
    MAX_MINOR,
    RETIRED_API_VERSIONS,
    SUPPORTED_API_VERSIONS,
    api_label,
    parse_semver,
    read_api_version,
)
from xl_utils.core.plugins.errors import ManifestError
from xl_utils.core.plugins.manifest_fields import (
    check_keys,
    optional_text,
    read_bool,
    read_key,
    read_table,
    required_text,
    text_list,
)
from xl_utils.core.plugins.manifest_model import (
    MAX_AUTHORS,
    MAX_DEPENDENCIES,
    MAX_INPUTS,
    MAX_MANIFEST_BYTES,
    MAX_OPTIONS,
    MAX_TEXT_LENGTH,
    FilesystemAccess,
    InputSpec,
    OptionKind,
    OptionSpec,
    Permissions,
    PluginManifest,
    UiSpec,
)
from xl_utils.core.plugins.manifest_options import parse_options
from xl_utils.core.plugins.naming import is_windows_reserved

__all__ = [
    "API_MINOR",
    "API_VERSION",
    "MAX_AUTHORS",
    "MAX_DEPENDENCIES",
    "MAX_INPUTS",
    "MAX_MANIFEST_BYTES",
    "MAX_OPTIONS",
    "MAX_TEXT_LENGTH",
    "RETIRED_API_VERSIONS",
    "SUPPORTED_API_VERSIONS",
    "FilesystemAccess",
    "InputSpec",
    "OptionKind",
    "OptionSpec",
    "Permissions",
    "PluginManifest",
    "UiSpec",
    "api_label",
    "entrypoint_parts",
    "parse_manifest",
    "parse_semver",
    "validate_id",
]

_ID_RE = re.compile(r"^[a-z0-9](?:[a-z0-9._-]{1,62})[a-z0-9]$")
# Nome de ícone Material em minúsculas (ex.: ``table_chart``); a UI resolve (ADR 0036).
_ICON_RE = re.compile(r"^[a-z][a-z0-9_]*$")
_ENTRYPOINT_RE = re.compile(
    r"^[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*:"
    r"[A-Za-z_][A-Za-z0-9_]*$"
)
_DIST_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


_PLUGIN_KEYS = frozenset(
    {
        "authors",
        "api_version",
        "dependencies",
        "description",
        "entrypoint",
        "homepage",
        "id",
        "license",
        "min_app_version",
        "name",
        "version",
    }
)
_TOP_KEYS = frozenset({"options", "permissions", "plugin", "ui"})
_PERMISSION_KEYS = frozenset({"filesystem", "network", "subprocess"})
_UI_KEYS = frozenset(
    {
        "default_all_sheets",
        "first_sheet_only",
        "icon",
        "inputs",
        "multiple_files",
        "note",
        "page",
    }
)
_INPUT_KEYS = frozenset({"key", "label", "required"})
_OPTION_KEYS = frozenset(
    {"choices", "default", "help", "key", "label", "max", "min", "type"}
)


def validate_id(value: str, *, source: str = "plugin.toml") -> str:
    """Valida o ID que também vira nome de pasta; devolve o próprio valor."""
    if not isinstance(value, str) or not _ID_RE.fullmatch(value):
        raise ManifestError(
            "invalid_id",
            f"{source}: id inválido: use autor.ferramenta em minúsculas.",
        )
    if ".." in value:
        raise ManifestError("invalid_id", f"{source}: id não pode conter '..'.")
    if is_windows_reserved(value):
        raise ManifestError(
            "invalid_id",
            f"{source}: id usa um nome reservado do Windows: {value}.",
        )
    return value


def entrypoint_parts(value: str) -> tuple[str, str]:
    """Separa ``modulo:funcao`` em módulo e função."""
    module, function = value.split(":", 1)
    return module, function


def parse_manifest(
    raw: str | bytes,
    *,
    source: str = "plugin.toml",
    app_version: str | None = None,
) -> PluginManifest:
    """Valida o TOML e devolve o manifesto tipado."""
    if isinstance(raw, bytes):
        if len(raw) > MAX_MANIFEST_BYTES:
            raise ManifestError(
                "manifest_too_large",
                f"{source}: manifesto maior que {MAX_MANIFEST_BYTES} bytes.",
            )
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as error:
            raise ManifestError(
                "manifest_invalid",
                f"{source}: manifesto não é UTF-8: {error}",
            ) from error
    else:
        text = raw
        if len(text) > MAX_MANIFEST_BYTES:
            raise ManifestError(
                "manifest_too_large",
                f"{source}: manifesto maior que {MAX_MANIFEST_BYTES} bytes.",
            )

    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise ManifestError(
            "manifest_invalid",
            f"{source}: TOML inválido: {error}",
        ) from error
    if not isinstance(data, dict):
        raise ManifestError("manifest_invalid", f"{source}: raiz não é tabela.")
    return _build(data, source, app_version)


def _build(
    data: dict[str, Any],
    source: str,
    app_version: str | None,
) -> PluginManifest:
    check_keys(data, _TOP_KEYS, "manifesto", source)
    plugin = read_table(data.get("plugin"), "[plugin]", source, required=True)

    check_keys(plugin, _PLUGIN_KEYS, "[plugin]", source)
    plugin_id = validate_id(
        required_text(plugin, "id", source, max_len=64),
        source=source,
    )
    name = required_text(plugin, "name", source, max_len=80)
    version = required_text(plugin, "version", source, max_len=20)
    parse_semver(version, field="version", source=source)

    api_raw, api_minor = read_api_version(plugin.get("api_version"), source)
    if api_raw in RETIRED_API_VERSIONS:
        raise ManifestError(
            "unsupported_api",
            f"{source}: api_version {api_raw} não é mais aceito: "
            f"{RETIRED_API_VERSIONS[api_raw]}.",
        )
    if api_raw not in SUPPORTED_API_VERSIONS:
        raise ManifestError(
            "unsupported_api",
            f"{source}: api_version {api_raw} não é suportado; "
            f"aceito: {sorted(SUPPORTED_API_VERSIONS)}.",
        )
    if api_minor > MAX_MINOR[api_raw]:
        raise ManifestError(
            "unsupported_api",
            f"{source}: api_version {api_label(api_raw, api_minor)} não é "
            f"suportado; aceito até {api_label(api_raw, MAX_MINOR[api_raw])}.",
        )

    entrypoint = required_text(plugin, "entrypoint", source, max_len=200)
    if not _ENTRYPOINT_RE.fullmatch(entrypoint):
        raise ManifestError(
            "manifest_invalid",
            f"{source}: 'entrypoint' deve ser modulo:funcao.",
        )
    description = required_text(plugin, "description", source, max_len=MAX_TEXT_LENGTH)
    authors = text_list(
        plugin,
        "authors",
        source,
        section="[plugin]",
        max_items=MAX_AUTHORS,
        max_len=80,
    )
    dependencies = _dependency_list(plugin, source)
    license_text = optional_text(plugin, "license", source, max_len=40)
    homepage = optional_text(plugin, "homepage", source, max_len=200)
    if homepage and not homepage.startswith(("https://", "http://")):
        raise ManifestError(
            "manifest_invalid",
            f"{source}: 'homepage' deve começar com http(s)://.",
        )

    min_app_version = optional_text(
        plugin,
        "min_app_version",
        source,
        max_len=20,
    )
    if min_app_version:
        minimum = parse_semver(
            min_app_version,
            field="min_app_version",
            source=source,
        )
        if app_version is not None:
            current = parse_semver(app_version, field="app_version", source=source)
            if minimum > current:
                raise ManifestError(
                    "app_too_old",
                    f"{source}: exige app {min_app_version} ou mais novo "
                    f"(atual {app_version}).",
                )

    permissions = _permissions(data.get("permissions"), source)
    ui = _ui(data.get("ui"), source, api=(api_raw, api_minor))
    options = parse_options(data.get("options"), source)
    if ui.page and options:
        raise ManifestError(
            "manifest_invalid",
            f"{source}: use [ui] page ou [[options]], não os dois.",
        )

    return PluginManifest(
        id=plugin_id,
        name=name,
        version=version,
        api_version=api_raw,
        entrypoint=entrypoint,
        description=description,
        authors=tuple(authors),
        min_app_version=min_app_version or None,
        dependencies=tuple(dependencies),
        license=license_text,
        homepage=homepage,
        permissions=permissions,
        ui=ui,
        options=tuple(options),
        api_minor=api_minor,
    )


def _permissions(raw: Any, source: str) -> Permissions:
    if raw is None:
        return Permissions()
    permissions = read_table(raw, "[permissions]", source, required=False)
    check_keys(permissions, _PERMISSION_KEYS, "[permissions]", source)
    network = read_bool(permissions, "network", source, default=False)
    subprocess = read_bool(permissions, "subprocess", source, default=False)
    filesystem = permissions.get("filesystem", "none")
    if filesystem not in ("none", "read", "write"):
        raise ManifestError(
            "manifest_invalid",
            f"{source}: 'filesystem' deve ser none, read ou write.",
        )
    return Permissions(
        network=network,
        filesystem=filesystem,
        subprocess=subprocess,
    )


def _ui(raw: Any, source: str, *, api: tuple[int, int]) -> UiSpec:
    if raw is None:
        return UiSpec()
    ui = read_table(raw, "[ui]", source, required=False)
    check_keys(ui, _UI_KEYS, "[ui]", source)
    multiple_files = read_bool(ui, "multiple_files", source, default=False)
    default_all_sheets = read_bool(ui, "default_all_sheets", source, default=False)
    first_sheet_only = read_bool(ui, "first_sheet_only", source, default=False)
    if "first_sheet_only" in ui and api < (2, 1):
        raise ManifestError(
            "manifest_invalid",
            f"{source}: 'first_sheet_only' exige api_version = \"2.1\".",
        )
    if first_sheet_only and default_all_sheets:
        raise ManifestError(
            "manifest_invalid",
            f"{source}: use first_sheet_only ou default_all_sheets, não os dois.",
        )
    note = optional_text(ui, "note", source, max_len=200)
    icon = _icon(ui, source, api=api)
    page = _page(ui, source, api=api)

    inputs_raw = ui.get("inputs", [])
    if not isinstance(inputs_raw, list):
        raise ManifestError("manifest_invalid", f"{source}: 'inputs' deve ser lista.")
    if len(inputs_raw) > MAX_INPUTS:
        raise ManifestError(
            "manifest_invalid",
            f"{source}: no máximo {MAX_INPUTS} entradas nomeadas.",
        )
    inputs: list[InputSpec] = []
    seen: set[str] = set()
    for index, item in enumerate(inputs_raw):
        entry = read_table(item, f"[[ui.inputs]][{index}]", source, required=True)
        check_keys(entry, _INPUT_KEYS, f"[[ui.inputs]][{index}]", source)
        key = read_key(entry, "key", source, f"[[ui.inputs]][{index}]")
        if key in seen:
            raise ManifestError(
                "duplicate_option",
                f"{source}: chave de entrada repetida: {key}.",
            )
        seen.add(key)
        label = required_text(entry, "label", source, max_len=40)
        inputs.append(
            InputSpec(
                key=key,
                label=label,
                required=read_bool(entry, "required", source, default=True),
            )
        )
    if inputs and multiple_files:
        raise ManifestError(
            "manifest_invalid",
            f"{source}: use [[ui.inputs]] ou multiple_files, não os dois.",
        )
    return UiSpec(
        multiple_files=multiple_files,
        default_all_sheets=default_all_sheets,
        first_sheet_only=first_sheet_only,
        note=note,
        inputs=tuple(inputs),
        icon=icon,
        page=page,
    )


def _page(ui: dict[str, Any], source: str, *, api: tuple[int, int]) -> str:
    """Lê ``[ui] page``: ``modulo:funcao`` em ``lib/``, a partir da API 3."""
    if "page" not in ui:
        return ""
    if api < (3, 0):
        raise ManifestError(
            "manifest_invalid",
            f"{source}: 'page' exige api_version = 3.",
        )
    page = optional_text(ui, "page", source, max_len=200)
    if not _ENTRYPOINT_RE.fullmatch(page):
        raise ManifestError(
            "manifest_invalid",
            f"{source}: 'page' deve ser modulo:funcao em lib/.",
        )
    return page


def _icon(ui: dict[str, Any], source: str, *, api: tuple[int, int]) -> str:
    """Lê ``[ui] icon``: nome Material em minúsculas, a partir da API 2.2."""
    if "icon" not in ui:
        return ""
    if api < (2, 2):
        raise ManifestError(
            "manifest_invalid",
            f"{source}: 'icon' exige api_version = \"2.2\".",
        )
    icon = optional_text(ui, "icon", source, max_len=40)
    if not _ICON_RE.fullmatch(icon):
        raise ManifestError(
            "manifest_invalid",
            f"{source}: 'icon' deve ser um nome de ícone Material em "
            'minúsculas, como "table_chart".',
        )
    return icon


def _dependency_list(plugin: dict[str, Any], source: str) -> list[str]:
    raw = plugin.get("dependencies", [])
    if not isinstance(raw, list):
        raise ManifestError(
            "manifest_invalid",
            f"{source}: 'dependencies' deve ser lista.",
        )
    if len(raw) > MAX_DEPENDENCIES:
        raise ManifestError(
            "manifest_invalid",
            f"{source}: no máximo {MAX_DEPENDENCIES} dependências.",
        )
    dependencies: list[str] = []
    seen: set[str] = set()
    for item in raw:
        if not isinstance(item, str) or not _DIST_RE.fullmatch(item):
            raise ManifestError(
                "manifest_invalid",
                f"{source}: dependência inválida: {item!r}.",
            )
        folded = item.casefold()
        if folded in seen:
            raise ManifestError(
                "manifest_invalid",
                f"{source}: dependência repetida: {item}.",
            )
        seen.add(folded)
        dependencies.append(item)
    return dependencies

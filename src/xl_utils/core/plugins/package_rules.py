"""Regras de entrada do pacote: limites, nomes seguros e conteúdo proibido."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from pathlib import PurePosixPath

from xl_utils.core.plugins.errors import PackageError
from xl_utils.core.plugins.manifest import PluginManifest, entrypoint_parts
from xl_utils.core.plugins.naming import is_windows_reserved

MAX_ARCHIVE_BYTES = 100 * 1024 * 1024
MAX_EXTRACTED_BYTES = 500 * 1024 * 1024
MAX_ENTRIES = 10_000
MAX_FILE_BYTES = 200 * 1024 * 1024
MAX_RATIO = 500
MAX_NAME_LENGTH = 180
MAX_PATH_LENGTH = 250
XZ_MEMORY_LIMIT = 256 * 1024 * 1024
READ_CHUNK = 64 * 1024
COPY_CHUNK = 1024 * 1024

_FORBIDDEN_SUFFIXES = frozenset(
    {
        ".bat",
        ".cmd",
        ".com",
        ".cpl",
        ".dll",
        ".dylib",
        ".exe",
        ".jar",
        ".js",
        ".jse",
        ".lnk",
        ".msi",
        ".pyd",
        ".pyw",
        ".pyz",
        ".ps1",
        ".reg",
        ".scr",
        ".sh",
        ".so",
        ".vbs",
        ".wsf",
    }
)
_INVALID_CHARS = frozenset('<>:"|?*')
_EXCLUDED_PARTS = frozenset(
    {
        "__pycache__",
        ".git",
        ".hg",
        ".pytest_cache",
        ".ruff_cache",
        ".svn",
        ".venv",
        "node_modules",
    }
)
_EXCLUDED_NAMES = frozenset({".DS_Store", "Thumbs.db"})


@dataclass(frozen=True, slots=True)
class PackageLimits:
    """Tetos configuráveis; os testes usam valores menores."""

    max_archive_bytes: int = MAX_ARCHIVE_BYTES
    max_extracted_bytes: int = MAX_EXTRACTED_BYTES
    max_entries: int = MAX_ENTRIES
    max_file_bytes: int = MAX_FILE_BYTES
    max_ratio: int = MAX_RATIO
    max_name_length: int = MAX_NAME_LENGTH
    max_path_length: int = MAX_PATH_LENGTH
    xz_memory_limit: int = XZ_MEMORY_LIMIT


DEFAULT_LIMITS = PackageLimits()


@dataclass(frozen=True, slots=True)
class Entry:
    """Uma entrada validada do tar."""

    name: str
    size: int
    is_dir: bool


def validate_name(name: str, limits: PackageLimits) -> str:
    if not name or name in (".", "./"):
        raise PackageError("entry_unsafe", "Nome de entrada vazio.")
    if "\x00" in name or any(ord(char) < 32 or ord(char) == 127 for char in name):
        raise PackageError("entry_unsafe", "Nome de entrada com controle.")
    if "\\" in name:
        raise PackageError("entry_unsafe", "Barra invertida recusada no pacote.")
    if name.startswith("/"):
        raise PackageError("entry_unsafe", f"Caminho absoluto recusado: {name}.")
    if re.match(r"^[A-Za-z]:", name):
        raise PackageError("entry_unsafe", f"Caminho com unidade recusado: {name}.")
    try:
        if not unicodedata.is_normalized("NFC", name):
            raise PackageError("entry_unsafe", f"Nome fora de NFC: {name}.")
        windows_length = len(name.encode("utf-16-le")) // 2
    except UnicodeEncodeError as error:
        raise PackageError("entry_unsafe", f"Nome Unicode inválido: {name}.") from error
    if windows_length > limits.max_name_length:
        raise PackageError(
            "entry_unsafe",
            f"Nome com {windows_length} caracteres passa do limite "
            f"de {limits.max_name_length}.",
        )

    pure = PurePosixPath(name)
    if pure.is_absolute() or not pure.parts:
        raise PackageError("entry_unsafe", f"Caminho inválido: {name}.")
    for part in pure.parts:
        if part in (".", "..") or not part:
            raise PackageError("entry_unsafe", f"Componente inválido: {name}.")
        if part != part.rstrip(" ."):
            raise PackageError(
                "entry_unsafe",
                f"Nome com ponto ou espaço no fim: {part!r}.",
            )
        if any(char in _INVALID_CHARS for char in part):
            raise PackageError("entry_unsafe", f"Caractere inválido em {part!r}.")
        if is_windows_reserved(part):
            raise PackageError("entry_unsafe", f"Nome reservado do Windows: {part}.")
    return "/".join(pure.parts)


def check_content(name: str, is_dir: bool) -> None:
    parts = PurePosixPath(name).parts
    if any(part.casefold() == "__pycache__" for part in parts):
        raise PackageError("forbidden_content", f"__pycache__ recusado: {name}.")
    if name == "plugin.toml":
        if is_dir:
            raise PackageError("manifest_invalid", "plugin.toml é arquivo.")
        return
    if name.rsplit("/", 1)[-1] == "plugin.toml":
        raise PackageError("manifest_nested", f"plugin.toml aninhado: {name}.")
    if name == "data" or name.startswith("data/"):
        raise PackageError("reserved_path", f"'data/' é criado pelo host: {name}.")
    if name.rsplit("/", 1)[-1] == "install.json":
        raise PackageError("reserved_path", f"install.json é do host: {name}.")
    if name == "lib" and not is_dir:
        raise PackageError("forbidden_content", "lib deve ser diretório.")
    suffix = PurePosixPath(name).suffix.casefold()
    if suffix == ".pyc":
        raise PackageError("forbidden_content", f".pyc recusado: {name}.")
    if suffix == ".py" and not name.startswith("lib/"):
        raise PackageError("forbidden_content", f".py fora de lib/: {name}.")
    if suffix in _FORBIDDEN_SUFFIXES:
        raise PackageError(
            "forbidden_content",
            f"Executável ou binário recusado: {name}.",
        )


def check_entrypoint(manifest: PluginManifest, entries: list[Entry]) -> None:
    """Exige em ``lib/`` o arquivo do ``entrypoint`` e o de ``[ui] page``."""
    files = {entry.name for entry in entries if not entry.is_dir}
    references = (
        ("entrypoint_missing", "Entrypoint", manifest.entrypoint),
        ("page_missing", "Página", manifest.ui.page),
    )
    for code, what, reference in references:
        if not reference:
            continue
        module, _function = entrypoint_parts(reference)
        relative = module.replace(".", "/")
        if not {f"lib/{relative}.py", f"lib/{relative}/__init__.py"} & files:
            raise PackageError(code, f"{what} sem arquivo em lib/: {reference}.")


def is_excluded(relative: str) -> bool:
    parts = PurePosixPath(relative).parts
    if any(part.casefold() in _EXCLUDED_PARTS for part in parts):
        return True
    return bool(parts) and parts[-1] in _EXCLUDED_NAMES

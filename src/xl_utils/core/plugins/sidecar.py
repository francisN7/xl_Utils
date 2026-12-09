"""Hash SHA-256 e sidecar ``.sha256`` do pacote de plugin."""

from __future__ import annotations

import hashlib
import hmac
import re
from pathlib import Path

from xl_utils.core.plugins.errors import PackageError
from xl_utils.core.plugins.package_rules import COPY_CHUNK


def sidecar_path(archive: Path) -> Path:
    """Devolve ``<pacote>.tar.xz.sha256``."""
    return archive.with_name(f"{archive.name}.sha256")


def sha256_file(path: Path) -> str:
    """Calcula o SHA-256 em streaming."""
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(COPY_CHUNK):
            digest.update(chunk)
    return digest.hexdigest()


def write_sidecar(
    archive: Path,
    *,
    digest: str | None = None,
    filename: str | None = None,
) -> Path:
    """Grava o sidecar no formato ``hash  nome`` e devolve o caminho."""
    target = sidecar_path(archive)
    value = digest or sha256_file(archive)
    name = filename or archive.name
    target.write_text(f"{value}  {name}\n", encoding="utf-8")
    return target


def verify_sidecar(archive: Path, sidecar: Path | None = None) -> str:
    """Confere o SHA-256 do pacote contra o sidecar e devolve o hash."""
    archive = Path(archive)
    if not archive.is_file():
        raise PackageError("archive_missing", f"Pacote não encontrado: {archive}.")
    target = Path(sidecar) if sidecar is not None else sidecar_path(archive)
    if not target.is_file():
        raise PackageError("digest_missing", f"Sidecar ausente: {target}.")
    try:
        text = target.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise PackageError(
            "digest_invalid",
            f"Sidecar inválido: {target}: {error}",
        ) from error

    expected = _read_digest(text, archive.name, target)
    actual = sha256_file(archive)
    if not hmac.compare_digest(expected, actual):
        raise PackageError(
            "digest_invalid",
            f"SHA-256 não confere para {archive.name}.",
        )
    return actual


def _read_digest(text: str, archive_name: str, sidecar: Path) -> str:
    found: str | None = None
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(None, 1)
        if len(parts) != 2:
            raise PackageError(
                "digest_invalid",
                f"Linha inválida em {sidecar.name}: {raw_line!r}.",
            )
        digest, filename = parts
        filename = filename.lstrip("*").replace("\\", "/").rsplit("/", 1)[-1]
        if filename.casefold() != archive_name.casefold():
            continue
        if found is not None:
            raise PackageError(
                "digest_invalid",
                f"Mais de um hash para {archive_name} em {sidecar.name}.",
            )
        if not re.fullmatch(r"[0-9A-Fa-f]{64}", digest):
            raise PackageError(
                "digest_invalid",
                f"Hash inválido para {archive_name} em {sidecar.name}.",
            )
        found = digest.lower()
    if found is None:
        raise PackageError(
            "digest_invalid",
            f"{sidecar.name} não tem hash para {archive_name}.",
        )
    return found

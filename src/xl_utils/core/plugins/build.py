"""Empacotamento de uma pasta de origem em ``.tar.xz`` com sidecar."""

from __future__ import annotations

import lzma
import os
import tarfile
from pathlib import Path

from xl_utils.core.plugins.archive import inspect_package
from xl_utils.core.plugins.errors import ManifestError, PackageError
from xl_utils.core.plugins.manifest import parse_manifest
from xl_utils.core.plugins.package_rules import (
    DEFAULT_LIMITS,
    PackageLimits,
    check_content,
    is_excluded,
    validate_name,
)
from xl_utils.core.plugins.sidecar import sidecar_path, write_sidecar


def build_package(
    source: Path,
    output: Path,
    *,
    limits: PackageLimits = DEFAULT_LIMITS,
) -> Path:
    """Empacota uma pasta em ``.tar.xz`` determinístico e grava o sidecar."""
    source = Path(source)
    output = Path(output)
    if not source.is_dir():
        raise PackageError("source_missing", f"Pasta de origem ausente: {source}.")
    if not output.name.lower().endswith(".tar.xz"):
        raise PackageError("archive_type", "A saída deve terminar em .tar.xz.")

    manifest_path = source / "plugin.toml"
    if manifest_path.is_symlink() or not manifest_path.is_file():
        raise ManifestError("manifest_missing", "Falta plugin.toml na raiz da pasta.")
    parse_manifest(manifest_path.read_bytes(), source="plugin.toml")

    try:
        output.parent.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        raise PackageError(
            "output_unwritable",
            f"Não foi possível criar a pasta do pacote: {error}",
        ) from error
    output_resolved = output.resolve()
    sidecar_resolved = sidecar_path(output).resolve()
    files: list[tuple[str, Path]] = []
    total = 0
    for path in _source_files(source):
        relative = path.relative_to(source).as_posix()
        # A exclusão vem antes da recusa de symlink: .venv/ tem links no Linux.
        if is_excluded(relative):
            continue
        if path.is_symlink():
            raise PackageError("entry_type", f"Symlink recusado: {path}.")
        resolved = path.resolve()
        if resolved in (output_resolved, sidecar_resolved):
            continue
        name = validate_name(relative, limits)
        check_content(name, is_dir=False)
        try:
            size = path.stat().st_size
        except OSError as error:
            raise PackageError(
                "source_unreadable",
                f"Não foi possível ler {name}: {error}",
            ) from error
        if size > limits.max_file_bytes:
            raise PackageError(
                "entry_too_large",
                f"{name} passa do limite de {limits.max_file_bytes} bytes.",
            )
        total += size
        if total > limits.max_extracted_bytes:
            raise PackageError(
                "extracted_too_large",
                "Conteúdo extraído passa do limite.",
            )
        files.append((name, path))
    if len(files) > limits.max_entries:
        raise PackageError("too_many_entries", "Entradas demais no pacote.")

    try:
        with tarfile.open(
            output,
            "w:xz",
            preset=9 | lzma.PRESET_EXTREME,  # pyright: ignore[reportArgumentType]  # tipado só 0-9
        ) as tar:
            for name, path in files:
                info = tar.gettarinfo(str(path), arcname=name)
                info.mtime = 0
                info.uid = 0
                info.gid = 0
                info.uname = ""
                info.gname = ""
                info.mode = 0o644
                info.pax_headers = {}
                with path.open("rb") as stream:
                    tar.addfile(info, stream)
        inspect_package(output, limits=limits)
        write_sidecar(output)
    except BaseException as error:
        # Pacote sem sidecar (ou pela metade) não fica para trás.
        output.unlink(missing_ok=True)
        sidecar_path(output).unlink(missing_ok=True)
        if isinstance(error, OSError):
            raise PackageError(
                "output_unwritable",
                f"Não foi possível gravar o pacote: {error}",
            ) from error
        raise
    return output


def _source_files(source: Path) -> list[Path]:
    """Arquivos da origem em ordem estável, sem entrar nas pastas excluídas.

    Pasta excluída (``.venv``, ``node_modules``...) nem é percorrida; outro
    link para pasta é recusado, porque o ``os.walk`` não o segue.
    """

    def fail(error: OSError) -> None:
        raise PackageError(
            "source_unreadable",
            f"Não foi possível ler a pasta de origem: {error}",
        ) from error

    found: list[Path] = []
    for root, dirs, names in os.walk(source, onerror=fail):
        base = Path(root)
        kept: list[str] = []
        for name in sorted(dirs):
            path = base / name
            if is_excluded(path.relative_to(source).as_posix()):
                continue
            if path.is_symlink():
                raise PackageError("entry_type", f"Symlink recusado: {path}.")
            kept.append(name)
        dirs[:] = kept
        found.extend(base / name for name in names)
    return sorted(found)

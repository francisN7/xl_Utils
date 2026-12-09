"""Leitura de ``.tar.xz`` em streaming: inspeção e extração segura."""

from __future__ import annotations

import io
import lzma
import tarfile
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import BinaryIO

from xl_utils.core.plugins.errors import ManifestError, PackageError
from xl_utils.core.plugins.manifest import (
    MAX_MANIFEST_BYTES,
    PluginManifest,
    parse_manifest,
)
from xl_utils.core.plugins.package_rules import (
    COPY_CHUNK,
    DEFAULT_LIMITS,
    READ_CHUNK,
    Entry,
    PackageLimits,
    check_content,
    check_entrypoint,
    validate_name,
)


@dataclass(frozen=True, slots=True)
class PackageInfo:
    """Resultado da inspeção de um pacote."""

    entries: tuple[Entry, ...]
    manifest: PluginManifest
    total_size: int
    archive_size: int

    @property
    def files(self) -> tuple[Entry, ...]:
        """Devolve só as entradas de arquivo regular."""
        return tuple(entry for entry in self.entries if not entry.is_dir)


def inspect_package(
    archive: Path,
    *,
    limits: PackageLimits = DEFAULT_LIMITS,
    app_version: str | None = None,
) -> PackageInfo:
    """Inspeciona o tar e valida manifesto, caminhos e limites."""
    archive = Path(archive)
    if not archive.is_file():
        raise PackageError("archive_missing", f"Pacote não encontrado: {archive}.")
    if not archive.name.lower().endswith(".tar.xz"):
        raise PackageError(
            "archive_type",
            f"Pacote deve terminar em .tar.xz: {archive.name}.",
        )
    archive_size = archive.stat().st_size
    if archive_size > limits.max_archive_bytes:
        raise PackageError(
            "archive_too_large",
            f"Pacote com {archive_size} bytes passa do limite "
            f"de {limits.max_archive_bytes}.",
        )

    entries: list[Entry] = []
    manifest_raw: bytes | None = None
    total = 0
    try:
        with archive.open("rb") as raw:
            reader = XzReader(
                raw,
                memlimit=limits.xz_memory_limit,
                max_bytes=limits.max_extracted_bytes + 64 * 1024 * 1024,
            )
            with tarfile.open(fileobj=reader, mode="r|") as tar:
                for member, entry in iter_members(tar, limits):
                    entries.append(entry)
                    if entry.name == "plugin.toml":
                        if entry.is_dir:
                            raise PackageError(
                                "manifest_invalid",
                                "plugin.toml não pode ser diretório.",
                            )
                        source = tar.extractfile(member)
                        if source is None:
                            raise PackageError(
                                "manifest_invalid",
                                "plugin.toml não pôde ser lido.",
                            )
                        data = source.read(MAX_MANIFEST_BYTES + 1)
                        if len(data) > MAX_MANIFEST_BYTES:
                            raise ManifestError(
                                "manifest_too_large",
                                f"plugin.toml passa de {MAX_MANIFEST_BYTES} bytes.",
                            )
                        manifest_raw = data
                    if not entry.is_dir:
                        total += entry.size
            reader.finish()
    except (tarfile.TarError, lzma.LZMAError, EOFError, OSError) as error:
        raise PackageError(
            "archive_corrupt",
            f"Pacote corrompido ou truncado: {error}",
        ) from error

    if manifest_raw is None:
        raise PackageError("manifest_missing", "Falta plugin.toml na raiz do pacote.")
    manifest = parse_manifest(
        manifest_raw,
        source="plugin.toml",
        app_version=app_version,
    )
    check_entrypoint(manifest, entries)
    if archive_size > 0 and total > archive_size * limits.max_ratio:
        raise PackageError(
            "ratio_exceeded",
            f"Conteúdo extraído ({total} bytes) passa da razão "
            f"{limits.max_ratio}:1 do pacote.",
        )
    return PackageInfo(
        entries=tuple(entries),
        manifest=manifest,
        total_size=total,
        archive_size=archive_size,
    )


def extract_package(
    archive: Path,
    destination: Path,
    info: PackageInfo,
    *,
    limits: PackageLimits = DEFAULT_LIMITS,
) -> None:
    """Extrai o pacote já inspecionado, sem symlink e sem sobrescrever."""
    archive = Path(archive)
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    expected = {entry.name: entry for entry in info.entries}
    written: set[str] = set()
    total = 0
    root = destination.resolve()
    try:
        with archive.open("rb") as raw:
            reader = XzReader(
                raw,
                memlimit=limits.xz_memory_limit,
                max_bytes=limits.max_extracted_bytes + 64 * 1024 * 1024,
            )
            with tarfile.open(fileobj=reader, mode="r|") as tar:
                for member, entry in iter_members(tar, limits):
                    if entry.name not in expected:
                        raise PackageError(
                            "archive_corrupt",
                            f"Entrada inesperada na extração: {entry.name}.",
                        )
                    target = destination.joinpath(*PurePosixPath(entry.name).parts)
                    if not target.resolve().is_relative_to(root):
                        raise PackageError(
                            "entry_unsafe",
                            f"Destino fora da pasta do plugin: {entry.name}.",
                        )
                    if entry.is_dir:
                        target.mkdir(parents=True, exist_ok=True)
                    else:
                        target.parent.mkdir(parents=True, exist_ok=True)
                        source = tar.extractfile(member)
                        if source is None:
                            raise PackageError(
                                "archive_corrupt",
                                f"Falha ao ler {entry.name}.",
                            )
                        remaining = entry.size
                        with target.open("xb") as output:
                            while remaining:
                                chunk = source.read(min(COPY_CHUNK, remaining))
                                if not chunk:
                                    raise PackageError(
                                        "archive_corrupt",
                                        f"Arquivo truncado: {entry.name}.",
                                    )
                                output.write(chunk)
                                remaining -= len(chunk)
                                total += len(chunk)
                                if total > limits.max_extracted_bytes:
                                    raise PackageError(
                                        "extracted_too_large",
                                        "Conteúdo extraído passa do limite.",
                                    )
                            if source.read(1):
                                raise PackageError(
                                    "archive_corrupt",
                                    f"Arquivo maior que o declarado: {entry.name}.",
                                )
                    written.add(entry.name)
            reader.finish()
    except (tarfile.TarError, lzma.LZMAError, EOFError, OSError) as error:
        raise PackageError(
            "archive_corrupt",
            f"Pacote corrompido ou truncado: {error}",
        ) from error

    if written != set(expected):
        raise PackageError(
            "archive_corrupt",
            "A extração não entregou todas as entradas inspecionadas.",
        )


def iter_members(
    tar: tarfile.TarFile,
    limits: PackageLimits,
) -> Iterator[tuple[tarfile.TarInfo, Entry]]:
    seen: dict[str, str] = {}
    total = 0
    for count, member in enumerate(tar, start=1):
        if count > limits.max_entries:
            raise PackageError(
                "too_many_entries",
                f"O pacote passa de {limits.max_entries} entradas.",
            )
        if member.type == tarfile.GNUTYPE_SPARSE or member.sparse is not None:
            raise PackageError("entry_type", f"Arquivo sparse recusado: {member.name}.")
        if member.isdir():
            is_dir = True
            size = 0
        elif member.isreg():
            is_dir = False
            size = member.size
        else:
            raise PackageError(
                "entry_type",
                f"Tipo de entrada recusado: {member.name}.",
            )
        name = validate_name(member.name, limits)
        if name == "plugin.toml" and is_dir:
            raise PackageError(
                "manifest_invalid",
                "plugin.toml não pode ser diretório.",
            )
        key = name.casefold()
        if key in seen:
            raise PackageError(
                "entry_duplicate",
                f"Entrada duplicada ou com caixa repetida: {name}.",
            )
        seen[key] = name
        check_content(name, is_dir)

        if not is_dir:
            if size < 0:
                raise PackageError("archive_corrupt", f"Tamanho inválido em {name}.")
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
        yield member, Entry(name=name, size=size, is_dir=is_dir)


class XzReader(io.RawIOBase):
    """Lê o xz em streaming, com limite de memória e de bytes."""

    def __init__(self, stream: BinaryIO, *, memlimit: int, max_bytes: int) -> None:
        super().__init__()
        self._stream = stream
        self._decompressor = lzma.LZMADecompressor(
            format=lzma.FORMAT_XZ,
            memlimit=memlimit,
        )
        self._buffer = b""
        self._eof = False
        self._total = 0
        self._max = max_bytes

    def readable(self) -> bool:
        """Este leitor só lê."""
        return True

    def read(self, size: int = -1) -> bytes:
        """Devolve até ``size`` bytes descomprimidos."""
        if size is None or size < 0:
            chunks: list[bytes] = []
            while chunk := self.read(COPY_CHUNK):
                chunks.append(chunk)
            return b"".join(chunks)
        if size == 0:
            return b""
        while len(self._buffer) < size and not self._eof:
            self._fill()
        data = self._buffer[:size]
        self._buffer = self._buffer[size:]
        self._total += len(data)
        if self._total > self._max:
            raise PackageError(
                "extracted_too_large",
                "Conteúdo descomprimido passa do limite de segurança.",
            )
        return data

    def finish(self) -> None:
        """Lê até o fim do xz e recusa pacote truncado ou com sobra.

        O tar para nos blocos de fim e não chega ao índice nem ao rodapé do
        xz; sem isso, um pacote sem o rodapé ou com lixo depois dele passaria.
        """
        while self.read(COPY_CHUNK):
            pass

    def _fill(self) -> None:
        if self._decompressor.eof:
            if self._decompressor.unused_data or self._stream.read(1):
                raise PackageError(
                    "archive_corrupt",
                    "Pacote corrompido: há dados depois do fim do xz.",
                )
            self._eof = True
            return
        if self._decompressor.needs_input:
            chunk = self._stream.read(READ_CHUNK)
            if not chunk:
                raise PackageError(
                    "archive_corrupt",
                    "Pacote truncado: o xz acaba antes do fim.",
                )
            output = self._decompressor.decompress(chunk, max_length=COPY_CHUNK)
        else:
            output = self._decompressor.decompress(b"", max_length=COPY_CHUNK)
        if output:
            self._buffer += output

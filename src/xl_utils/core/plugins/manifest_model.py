"""Modelo tipado do manifesto e limites de tamanho."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from xl_utils.core.plugins.api_version import api_label

MAX_MANIFEST_BYTES = 256 * 1024
MAX_OPTIONS = 20
MAX_INPUTS = 8
MAX_AUTHORS = 10
MAX_DEPENDENCIES = 20
MAX_TEXT_LENGTH = 500

FilesystemAccess = Literal["none", "read", "write"]
OptionKind = Literal["text", "int", "bool", "choice"]


@dataclass(frozen=True, slots=True)
class OptionSpec:
    """Uma opção declarada na página da ferramenta."""

    key: str
    label: str
    kind: OptionKind
    default: str | int | bool
    choices: tuple[str, ...] = ()
    help: str = ""
    min: int | None = None
    max: int | None = None


@dataclass(frozen=True, slots=True)
class InputSpec:
    """Um slot nomeado de arquivo, como AGENDA ou FINANCEIRO."""

    key: str
    label: str
    required: bool = True


@dataclass(frozen=True, slots=True)
class Permissions:
    """Permissões declarativas; o host não as aplica como sandbox."""

    network: bool = False
    filesystem: FilesystemAccess = "none"
    subprocess: bool = False


@dataclass(frozen=True, slots=True)
class UiSpec:
    """Como o host monta a página declarativa."""

    multiple_files: bool = False
    default_all_sheets: bool = False
    first_sheet_only: bool = False
    note: str = ""
    inputs: tuple[InputSpec, ...] = ()
    icon: str = ""
    # API 3: ``modulo:funcao`` que desenha o corpo da página (ADR 0044).
    page: str = ""


@dataclass(frozen=True, slots=True)
class PluginManifest:
    """Manifesto validado de um plugin."""

    id: str
    name: str
    version: str
    api_version: int
    entrypoint: str
    description: str
    authors: tuple[str, ...] = ()
    min_app_version: str | None = None
    dependencies: tuple[str, ...] = ()
    license: str = ""
    homepage: str = ""
    permissions: Permissions = field(default_factory=Permissions)
    ui: UiSpec = field(default_factory=UiSpec)
    options: tuple[OptionSpec, ...] = ()
    api_minor: int = 0

    @property
    def api_label(self) -> str:
        """Versão da API como o autor escreveu: ``2`` ou ``2.1``."""
        return api_label(self.api_version, self.api_minor)

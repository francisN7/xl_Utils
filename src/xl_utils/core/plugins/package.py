"""Fachada do pacote de plugin ``.tar.xz``: inspeção, extração, build e sidecar.

Entrada: caminho do pacote ou da pasta de origem.
Saída: ``PackageInfo``, arquivos extraídos ou pacote + sidecar.
Erros: ``PackageError`` (e ``ManifestError``) com código estável.
Nenhum código do plugin é importado. A lógica vive em ``sidecar``,
``package_rules``, ``archive`` e ``build``; aqui só a superfície pública.
"""

from __future__ import annotations

from xl_utils.core.plugins.archive import PackageInfo, extract_package, inspect_package
from xl_utils.core.plugins.build import build_package
from xl_utils.core.plugins.package_rules import (
    DEFAULT_LIMITS,
    Entry,
    PackageLimits,
)
from xl_utils.core.plugins.sidecar import (
    sha256_file,
    sidecar_path,
    verify_sidecar,
    write_sidecar,
)

__all__ = [
    "DEFAULT_LIMITS",
    "Entry",
    "PackageInfo",
    "PackageLimits",
    "build_package",
    "extract_package",
    "inspect_package",
    "sha256_file",
    "sidecar_path",
    "verify_sidecar",
    "write_sidecar",
]

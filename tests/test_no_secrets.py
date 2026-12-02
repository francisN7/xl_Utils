"""Varredura dos arquivos versionados atrás de credencial do Google (S25).

Os padrões casam só o formato real (client id com 32 caracteres, segredo
``GOCSPX-`` e API key ``AIza`` com 35): os valores fictícios dos testes ficam
de fora de propósito, e um valor real copiado por engano quebra a suíte.
"""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

PATTERNS = {
    "client_id": re.compile(
        rb"\b[0-9]{6,}-[a-z0-9]{32}\.apps\.googleusercontent\.com\b"
    ),
    "client_secret": re.compile(rb"GOCSPX-[A-Za-z0-9_-]{20,}"),
    "api_key": re.compile(rb"AIza[0-9A-Za-z_-]{35}(?![0-9A-Za-z_-])"),
}


def _tracked_files() -> list[Path]:
    if shutil.which("git") is None or not (ROOT / ".git").exists():
        pytest.skip("fora de um checkout git")
    result = subprocess.run(
        ["git", "ls-files", "-z"],
        cwd=ROOT,
        capture_output=True,
        check=True,
    )
    names = result.stdout.decode("utf-8").split("\0")
    return [ROOT / name for name in names if name]


def test_tracked_files_have_no_google_credentials() -> None:
    hits: list[str] = []
    for path in _tracked_files():
        if not path.is_file():
            continue
        data = path.read_bytes()
        for kind, pattern in PATTERNS.items():
            if pattern.search(data):
                # Só o tipo e o arquivo: o valor nunca vai para a saída.
                hits.append(f"{path.relative_to(ROOT)}: {kind}")
    assert not hits, "credencial com formato real no Git:\n" + "\n".join(hits)


@pytest.mark.parametrize(
    ("kind", "sample"),
    [
        ("client_id", b"123456789012-" + b"a" * 32 + b".apps.googleusercontent.com"),
        ("client_secret", b"GOCSPX-" + b"A" * 28),
        ("api_key", b"AIza" + b"B" * 35),
    ],
)
def test_patterns_catch_real_formats(kind: str, sample: bytes) -> None:
    assert PATTERNS[kind].search(b'"x": "' + sample + b'"')

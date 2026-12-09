"""Fluxo ponta a ponta do CLI de autoria."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from plugin_helpers import MAIN_PY, VALID_MANIFEST, valid_package, write_sidecar

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "scripts" / "plugin_cli.py"


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(CLI), *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


def test_cli_pack_check_install_list_uninstall(tmp_path: Path) -> None:
    source = tmp_path / "source"
    (source / "lib").mkdir(parents=True)
    (source / "plugin.toml").write_text(VALID_MANIFEST, encoding="utf-8")
    (source / "lib" / "main.py").write_text(MAIN_PY, encoding="utf-8")
    package = tmp_path / "plugin.tar.xz"

    packed = run_cli("pack", str(source), "-o", str(package))
    assert packed.returncode == 0, packed.stderr
    assert package.is_file()
    assert package.with_name(f"{package.name}.sha256").is_file()

    checked = run_cli("check", str(package))
    assert checked.returncode == 0, checked.stderr
    assert "autor.teste" in checked.stdout
    assert "SHA-256:" in checked.stdout

    root = tmp_path / "plugins"
    installed = run_cli("install", str(package), "--root", str(root))
    assert installed.returncode == 0, installed.stderr
    assert (root / "autor.teste" / "plugin.toml").is_file()

    listed = run_cli("list", "--root", str(root))
    assert listed.returncode == 0, listed.stderr
    assert "autor.teste" in listed.stdout

    removed = run_cli("uninstall", "autor.teste", "--root", str(root))
    assert removed.returncode == 0, removed.stderr
    assert not (root / "autor.teste").exists()


def test_cli_check_reports_missing_sidecar(tmp_path: Path) -> None:
    source = tmp_path / "source"
    (source / "lib").mkdir(parents=True)
    (source / "plugin.toml").write_text(VALID_MANIFEST, encoding="utf-8")
    (source / "lib" / "main.py").write_text(MAIN_PY, encoding="utf-8")
    package = tmp_path / "plugin.tar.xz"
    assert run_cli("pack", str(source), "-o", str(package)).returncode == 0
    package.with_name(f"{package.name}.sha256").unlink()

    checked = run_cli("check", str(package))
    assert checked.returncode == 1
    assert "digest_missing" in checked.stderr


def test_cli_check_verifies_the_sidecar_before_inspecting(tmp_path: Path) -> None:
    # Pacote quebrado e sem sidecar: o erro certo é o do sidecar, sem
    # descomprimir nada (mesma ordem da tela de Plugins e do install).
    package = tmp_path / "quebrado.tar.xz"
    package.write_bytes(b"isto nao e xz")

    checked = run_cli("check", str(package))
    assert checked.returncode == 1
    assert "digest_missing" in checked.stderr


def test_cli_pack_reports_an_unwritable_destination(tmp_path: Path) -> None:
    source = tmp_path / "source"
    (source / "lib").mkdir(parents=True)
    (source / "plugin.toml").write_text(VALID_MANIFEST, encoding="utf-8")
    (source / "lib" / "main.py").write_text(MAIN_PY, encoding="utf-8")
    blocker = tmp_path / "arquivo"
    blocker.write_text("não é pasta", encoding="utf-8")

    packed = run_cli("pack", str(source), "-o", str(blocker / "plugin.tar.xz"))
    assert packed.returncode == 1
    assert "Traceback" not in packed.stderr
    assert "ERRO [" in packed.stderr


def test_cli_check_refuses_api_1_with_the_reason(tmp_path: Path) -> None:
    package = valid_package(
        tmp_path / "plugin.tar.xz",
        manifest=VALID_MANIFEST.replace("api_version = 2", "api_version = 1"),
    )
    write_sidecar(package)

    checked = run_cli("check", str(package))

    assert checked.returncode == 1
    assert "unsupported_api" in checked.stderr
    assert "aposentada" in checked.stderr


def test_cli_check_shows_icon_and_warns_unknown(tmp_path: Path) -> None:
    for icon, expected in (
        ("table_chart", "Ícone: table_chart"),
        ("nao_existe", "AVISO"),
    ):
        manifest = VALID_MANIFEST.replace(
            "api_version = 2", 'api_version = "2.2"'
        ).replace(
            "default_all_sheets = true",
            f'default_all_sheets = true\nicon = "{icon}"',
        )
        package = valid_package(tmp_path / f"{icon}.tar.xz", manifest=manifest)
        write_sidecar(package)

        checked = run_cli("check", str(package))

        assert checked.returncode == 0, checked.stderr
        assert expected in checked.stdout


def test_importing_plugin_cli_does_not_load_flet() -> None:
    code = (
        "import sys, xl_utils.plugin_cli; sys.exit(1 if 'flet' in sys.modules else 0)"
    )
    done = subprocess.run(
        [sys.executable, "-c", code],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stderr

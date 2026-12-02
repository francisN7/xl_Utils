"""Credenciais embutidas só na cópia do build (``scripts/embed_credentials.py``)."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

from xl_utils.shared.drive_auth import client_path, load_client
from xl_utils.shared.drive_web_pick import load_picker_config, picker_path

ROOT = Path(__file__).resolve().parents[1]
_SPEC = importlib.util.spec_from_file_location(
    "embed_credentials", ROOT / "scripts" / "embed_credentials.py"
)
assert _SPEC and _SPEC.loader
embed_credentials = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(embed_credentials)

CLIENT_ID = "123-ficticio.apps.googleusercontent.com"
SECRET = "segredo-ficticio-do-teste"
API_KEY = "AIzaFicticia-0123456789abcdefghijklmno"
PROJECT = "424242"
ENV = {
    "GOOGLE_CLIENT_ID": CLIENT_ID,
    "GOOGLE_CLIENT_SECRET": SECRET,
    "GOOGLE_PICKER_API_KEY": API_KEY,
    "GOOGLE_PROJECT_NUMBER": PROJECT,
}
VALUES = (CLIENT_ID, SECRET, API_KEY, PROJECT)


@pytest.fixture
def configs(tmp_path: Path) -> Path:
    """Cópia dos modelos vazios, como fica no venv do build."""
    target = tmp_path / "xl_utils" / "configs"
    target.mkdir(parents=True)
    source = ROOT / "src" / "xl_utils" / "configs"
    for name in ("drive_client.json", "drive_picker.json"):
        (target / name).write_bytes((source / name).read_bytes())
    return target


def _local_files(*, picker: dict | None = None) -> None:
    client_file = client_path()
    client_file.parent.mkdir(parents=True, exist_ok=True)
    client_file.write_text(
        json.dumps({"installed": {"client_id": CLIENT_ID, "client_secret": SECRET}}),
        encoding="utf-8",
    )
    picker_data = picker or {"api_key": API_KEY, "project_number": PROJECT}
    picker_path().write_text(json.dumps(picker_data), encoding="utf-8")


def _run(capsys: pytest.CaptureFixture[str], *argv: str, env=None) -> tuple[int, str]:
    code = embed_credentials.main(list(argv), environ=env or {})
    captured = capsys.readouterr()
    return code, captured.out + captured.err


def _assert_no_values(text: str) -> None:
    for value in VALUES:
        assert value not in text


def test_embed_from_environment(configs: Path, capsys) -> None:
    code, output = _run(capsys, "embed", "--target", str(configs), env=ENV)

    assert code == 0
    assert "variáveis de ambiente" in output
    _assert_no_values(output)
    client = load_client(configs / "drive_client.json")
    assert (client.client_id, client.client_secret) == (CLIENT_ID, SECRET)
    picker = load_picker_config(configs / "drive_picker.json")
    assert picker is not None
    assert (picker.api_key, picker.project_number) == (API_KEY, PROJECT)


def test_embed_from_local_files(configs: Path, capsys) -> None:
    _local_files()

    code, output = _run(capsys, "embed", "--target", str(configs))

    assert code == 0
    assert "arquivos locais" in output
    assert load_client(configs / "drive_client.json").client_secret == SECRET


def test_partial_environment_fails_without_values(configs: Path, capsys) -> None:
    _local_files()  # nunca mistura: variável parcial não cai para o arquivo
    env = dict(ENV, GOOGLE_PICKER_API_KEY="")

    code, output = _run(capsys, "embed", "--target", str(configs), env=env)

    assert code == 1
    assert "GOOGLE_PICKER_API_KEY" in output
    assert "docs/guide/credenciais-google.md" in output
    _assert_no_values(output)
    # O modelo fica intocado.
    data = json.loads((configs / "drive_client.json").read_text(encoding="utf-8"))
    assert data["installed"]["client_id"] == ""


def test_missing_everything_points_to_guide(configs: Path, capsys) -> None:
    code, output = _run(capsys, "embed", "--target", str(configs))

    assert code == 1
    assert "o build não segue" in output
    assert "docs/guide/credenciais-google.md" in output
    assert str(client_path()) in output


def test_empty_picker_fails(configs: Path, capsys) -> None:
    _local_files(picker={"api_key": "", "project_number": ""})

    code, output = _run(capsys, "embed", "--target", str(configs))

    assert code == 1
    assert "drive_picker.json" in output


def test_invalid_value_restores_templates(configs: Path, capsys) -> None:
    env = dict(ENV, GOOGLE_PROJECT_NUMBER="nao-e-numero")

    code, output = _run(capsys, "embed", "--target", str(configs), env=env)

    assert code == 1
    _assert_no_values(output)
    assert "nao-e-numero" not in output
    for name in ("drive_client.json", "drive_picker.json"):
        text = (configs / name).read_text(encoding="utf-8")
        for value in VALUES:
            assert value not in text


def test_restore_matches_repository_templates(configs: Path, capsys) -> None:
    _run(capsys, "embed", "--target", str(configs), env=ENV)

    code, _ = _run(capsys, "restore", "--target", str(configs))

    assert code == 0
    source = ROOT / "src" / "xl_utils" / "configs"
    for name in ("drive_client.json", "drive_picker.json"):
        restored = json.loads((configs / name).read_text(encoding="utf-8"))
        original = json.loads((source / name).read_text(encoding="utf-8"))
        assert restored == original


def test_check_bundle(configs: Path, tmp_path: Path, capsys) -> None:
    bundle = tmp_path
    code, output = _run(capsys, "check", "--bundle", str(bundle))
    assert code == 1  # modelos vazios
    _assert_no_values(output)

    _run(capsys, "embed", "--target", str(configs), env=ENV)
    code, output = _run(capsys, "check", "--bundle", str(bundle))
    assert code == 0
    assert output.startswith("ok")
    _assert_no_values(output)


def test_check_without_configs(tmp_path: Path, capsys) -> None:
    code, output = _run(capsys, "check", "--bundle", str(tmp_path))

    assert code == 1
    assert "não está em" in output

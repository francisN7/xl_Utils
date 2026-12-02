"""Os modelos de ``configs/`` no Git nunca levam credencial real (S25).

O build preenche só a cópia do venv (``scripts/embed_credentials.py``); o
repositório público guarda os campos vazios.
"""

from __future__ import annotations

import json
from pathlib import Path

CONFIGS = Path(__file__).resolve().parents[1] / "src" / "xl_utils" / "configs"


def test_drive_client_template_has_no_credentials() -> None:
    data = json.loads((CONFIGS / "drive_client.json").read_text(encoding="utf-8"))
    entry = data["installed"]
    assert entry["client_id"] == ""
    assert entry["client_secret"] == ""
    assert "client_secret_dpapi" not in entry


def test_drive_picker_template_has_no_credentials() -> None:
    data = json.loads((CONFIGS / "drive_picker.json").read_text(encoding="utf-8"))
    assert data == {"api_key": "", "project_number": ""}

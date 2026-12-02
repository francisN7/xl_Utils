"""Picker JavaScript do Drive: config e página local, sem tocar na internet."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from xl_utils.shared.drive_auth import DriveConfigError
from xl_utils.shared.drive_web_pick import (
    PickerConfig,
    load_picker_config,
    picker_path,
)

API_KEY = "AIzaFicticia-0123456789abcdefghijklmno"


def _write(path: Path, **fields: object) -> Path:
    path.write_text(json.dumps(fields), encoding="utf-8")
    return path


def test_the_packaged_model_is_empty_and_means_desktop_picker() -> None:
    assert load_picker_config() is None


def test_the_local_file_beside_the_oauth_client_wins() -> None:
    picker_path().parent.mkdir(parents=True, exist_ok=True)
    _write(picker_path(), api_key=API_KEY, project_number="123456789012")

    config = load_picker_config()

    assert config == PickerConfig(api_key=API_KEY, project_number="123456789012")


def test_a_numeric_project_number_in_json_is_accepted(tmp_path: Path) -> None:
    path = _write(tmp_path / "p.json", api_key=API_KEY, project_number=123456789012)

    config = load_picker_config(path)

    assert config is not None
    assert config.project_number == "123456789012"


@pytest.mark.parametrize(
    "fields",
    [
        {"api_key": API_KEY, "project_number": ""},
        {"api_key": "", "project_number": "123"},
        {"api_key": "curta", "project_number": "123"},
        {"api_key": API_KEY, "project_number": "meu-projeto"},
    ],
)
def test_half_filled_or_malformed_config_is_a_clear_error(
    tmp_path: Path,
    fields: dict[str, str],
) -> None:
    path = _write(tmp_path / "p.json", **fields)

    with pytest.raises(DriveConfigError) as caught:
        load_picker_config(path)

    assert API_KEY not in str(caught.value)


def test_invalid_json_is_a_config_error(tmp_path: Path) -> None:
    path = tmp_path / "p.json"
    path.write_text("{", encoding="utf-8")

    with pytest.raises(DriveConfigError):
        load_picker_config(path)


def test_the_api_key_never_shows_in_repr() -> None:
    config = PickerConfig(api_key=API_KEY, project_number="1")

    assert API_KEY not in repr(config)

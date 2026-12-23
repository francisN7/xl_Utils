"""Validação pura do plugin.toml."""

import pytest
from plugin_helpers import VALID_MANIFEST

from xl_utils.core.plugins.api_version import compare_versions
from xl_utils.core.plugins.errors import ManifestError
from xl_utils.core.plugins.manifest import (
    MAX_MANIFEST_BYTES,
    entrypoint_parts,
    parse_manifest,
    validate_id,
)


def manifest_with(**replacements: str) -> str:
    text = VALID_MANIFEST
    for old, new in replacements.items():
        text = text.replace(old, new)
    return text


def test_valid_manifest_is_parsed() -> None:
    manifest = parse_manifest(VALID_MANIFEST, app_version="0.3.0")
    assert manifest.id == "autor.teste"
    assert manifest.name == "Plugin de Teste"
    assert manifest.version == "1.0.0"
    assert manifest.api_version == 2
    assert manifest.entrypoint == "main:run"
    assert manifest.permissions.filesystem == "read"
    assert manifest.ui.multiple_files is True
    assert manifest.options[0].kind == "choice"
    assert manifest.options[0].default == "a"


def test_named_inputs_are_parsed() -> None:
    text = VALID_MANIFEST.replace(
        "multiple_files = true\ndefault_all_sheets = true",
        "multiple_files = false\ndefault_all_sheets = true\n\n"
        '[[ui.inputs]]\nkey = "origem"\nlabel = "Origem"\nrequired = true',
    )
    manifest = parse_manifest(text)
    assert manifest.ui.inputs[0].key == "origem"
    assert manifest.ui.inputs[0].required is True


def test_missing_plugin_table_fails() -> None:
    with pytest.raises(ManifestError) as error:
        parse_manifest("[permissions]\nnetwork = false\n")
    assert error.value.code == "manifest_invalid"


def test_missing_required_field_fails() -> None:
    text = manifest_with(**{'description = "Plugin usado nos testes."': ""})
    with pytest.raises(ManifestError) as error:
        parse_manifest(text)
    assert error.value.code == "manifest_invalid"


def test_invalid_id_fails() -> None:
    with pytest.raises(ManifestError) as error:
        parse_manifest(manifest_with(**{"autor.teste": "Autor.Teste"}))
    assert error.value.code == "invalid_id"


def test_reserved_windows_id_fails() -> None:
    with pytest.raises(ManifestError) as error:
        parse_manifest(manifest_with(**{"autor.teste": "con.teste"}))
    assert error.value.code == "invalid_id"


def test_validate_id_accepts_and_rejects() -> None:
    assert validate_id("autor.ferramenta") == "autor.ferramenta"
    with pytest.raises(ManifestError):
        validate_id("..")


def test_invalid_version_fails() -> None:
    with pytest.raises(ManifestError) as error:
        parse_manifest(manifest_with(**{'version = "1.0.0"': 'version = "1.0"'}))
    assert error.value.code == "manifest_invalid"


def test_unsupported_api_fails() -> None:
    with pytest.raises(ManifestError) as error:
        parse_manifest(manifest_with(**{"api_version = 2": "api_version = 4"}))
    assert error.value.code == "unsupported_api"
    assert "aceito: [2, 3]" in str(error.value)


def test_retired_api_1_explains_the_migration() -> None:
    with pytest.raises(ManifestError) as error:
        parse_manifest(manifest_with(**{"api_version = 2": "api_version = 1"}))
    assert error.value.code == "unsupported_api"
    assert "aposentada" in str(error.value)
    assert "request.reader" in str(error.value)


def test_min_app_version_is_checked() -> None:
    text = manifest_with(
        **{
            'authors = ["Teste"]': 'authors = ["Teste"]\nmin_app_version = "0.4.0"',
        }
    )
    with pytest.raises(ManifestError) as error:
        parse_manifest(text, app_version="0.3.0")
    assert error.value.code == "app_too_old"


def test_invalid_entrypoint_fails() -> None:
    with pytest.raises(ManifestError) as error:
        parse_manifest(manifest_with(**{"main:run": "main"}))
    assert error.value.code == "manifest_invalid"


def test_unknown_key_fails() -> None:
    text = manifest_with(
        **{
            "[permissions]": "[plugin.extra]\nvalue = true\n\n[permissions]",
        }
    )
    with pytest.raises(ManifestError) as error:
        parse_manifest(text)
    assert error.value.code == "manifest_invalid"


def test_unknown_ui_key_fails() -> None:
    text = manifest_with(
        **{
            "multiple_files = true": "multiple_files = true\nextra = true",
        }
    )
    with pytest.raises(ManifestError) as error:
        parse_manifest(text)
    assert error.value.code == "manifest_invalid"


def test_duplicate_option_fails() -> None:
    text = (
        VALID_MANIFEST
        + """
[[options]]
key = "modo"
label = "Outro"
type = "text"
"""
    )
    with pytest.raises(ManifestError) as error:
        parse_manifest(text)
    assert error.value.code == "duplicate_option"


def test_choice_default_must_be_in_choices() -> None:
    text = manifest_with(**{'default = "a"': 'default = "z"'})
    with pytest.raises(ManifestError) as error:
        parse_manifest(text)
    assert error.value.code == "manifest_invalid"


def test_int_default_must_fit_bounds() -> None:
    text = (
        VALID_MANIFEST
        + """
[[options]]
key = "limite"
label = "Limite"
type = "int"
default = 20
min = 1
max = 10
"""
    )
    with pytest.raises(ManifestError) as error:
        parse_manifest(text)
    assert error.value.code == "manifest_invalid"


@pytest.mark.parametrize(
    "body",
    [
        'type = "text"\ndefault = "x"',
        'type = "bool"\ndefault = true',
        'type = "choice"\nchoices = ["a", "b"]\ndefault = "a"',
    ],
)
@pytest.mark.parametrize("bound", ["min = 1", "max = 10"])
def test_min_max_only_valid_for_int(body: str, bound: str) -> None:
    text = (
        VALID_MANIFEST
        + f"""
[[options]]
key = "limite"
label = "Limite"
{body}
{bound}
"""
    )
    with pytest.raises(ManifestError, match="min/max só valem para int"):
        parse_manifest(text)


def test_inputs_and_multiple_files_conflict() -> None:
    text = (
        VALID_MANIFEST
        + """
[[ui.inputs]]
key = "origem"
label = "Origem"
"""
    )
    with pytest.raises(ManifestError) as error:
        parse_manifest(text)
    assert error.value.code == "manifest_invalid"


def test_too_many_options_fails() -> None:
    text = VALID_MANIFEST
    for index in range(20):
        text += f"""
[[options]]
key = "opcao_{index}"
label = "Opção"
type = "text"
"""
    with pytest.raises(ManifestError) as error:
        parse_manifest(text)
    assert error.value.code == "manifest_invalid"


def test_broken_toml_fails() -> None:
    with pytest.raises(ManifestError) as error:
        parse_manifest("[plugin")
    assert error.value.code == "manifest_invalid"


def test_large_manifest_fails() -> None:
    with pytest.raises(ManifestError) as error:
        parse_manifest("x" * (MAX_MANIFEST_BYTES + 1))
    assert error.value.code == "manifest_too_large"


def test_invalid_dependency_fails() -> None:
    text = manifest_with(
        **{
            'authors = ["Teste"]': 'authors = ["Teste"]\ndependencies = ["pandas>=3"]',
        }
    )
    with pytest.raises(ManifestError) as error:
        parse_manifest(text)
    assert error.value.code == "manifest_invalid"


def test_invalid_filesystem_permission_fails() -> None:
    with pytest.raises(ManifestError) as error:
        parse_manifest(manifest_with(**{'filesystem = "read"': 'filesystem = "all"'}))
    assert error.value.code == "manifest_invalid"


def test_entrypoint_parts() -> None:
    assert entrypoint_parts("pkg.mod:run") == ("pkg.mod", "run")


def test_api_2_1_as_text_is_accepted() -> None:
    manifest = parse_manifest(
        manifest_with(**{"api_version = 2": 'api_version = "2.1"'})
    )
    assert (manifest.api_version, manifest.api_minor) == (2, 1)
    assert manifest.api_label == "2.1"


def test_integer_api_2_keeps_minor_zero() -> None:
    manifest = parse_manifest(VALID_MANIFEST)
    assert manifest.api_minor == 0
    assert manifest.api_label == "2"
    assert manifest.ui.first_sheet_only is False


@pytest.mark.parametrize(
    ("value", "code"),
    [
        ('"2.4"', "unsupported_api"),
        ('"3.1"', "unsupported_api"),
        ('"1.0"', "unsupported_api"),
        ("2.1", "manifest_invalid"),
        ('"2"', "manifest_invalid"),
        ('"2.1.0"', "manifest_invalid"),
    ],
)
def test_invalid_api_text_fails(value: str, code: str) -> None:
    with pytest.raises(ManifestError) as error:
        parse_manifest(manifest_with(**{"api_version = 2": f"api_version = {value}"}))
    assert error.value.code == code


@pytest.mark.parametrize("value", ["3", '"3.0"'])
def test_api_3_keeps_the_fields_of_api_2(value: str) -> None:
    manifest = parse_manifest(
        manifest_with(
            **{
                "api_version = 2": f"api_version = {value}",
                "default_all_sheets = true": (
                    'first_sheet_only = true\nicon = "table_chart"'
                ),
            }
        )
    )
    assert (manifest.api_version, manifest.api_minor) == (3, 0)
    assert manifest.api_label == "3"
    assert manifest.ui.first_sheet_only is True
    assert manifest.ui.icon == "table_chart"


def test_api_2_manifest_with_slots_and_options_still_reads() -> None:
    """Formato do Vínculo 1.2.0: 2.2, quatro entradas e quatro opções."""
    slots = "".join(
        f'[[ui.inputs]]\nkey = "{key}"\nlabel = "{key.upper()}"\nrequired = false\n'
        for key in ("agenda", "processos", "financeiro", "clientes")
    )
    options = "".join(
        f'[[options]]\nkey = "o{number}"\nlabel = "Opção {number}"\ntype = "bool"\n'
        for number in range(4)
    )
    manifest = parse_manifest(
        """[plugin]
id = "francisn7.vinculos"
name = "Verificar Vínculos"
version = "1.2.0"
api_version = "2.2"
entrypoint = "main:run"
description = "Confere vínculos."

[ui]
icon = "join_inner"

"""
        + slots
        + options
    )
    assert (manifest.api_version, manifest.api_minor) == (2, 2)
    assert len(manifest.ui.inputs) == len(manifest.options) == 4


def test_first_sheet_only_needs_api_2_1() -> None:
    text = manifest_with(
        **{"default_all_sheets = true": "first_sheet_only = true"},
    )
    with pytest.raises(ManifestError) as error:
        parse_manifest(text)
    assert error.value.code == "manifest_invalid"
    assert '"2.1"' in str(error.value)

    manifest = parse_manifest(
        text.replace("api_version = 2", 'api_version = "2.1"'),
    )
    assert manifest.ui.first_sheet_only is True
    assert manifest.ui.default_all_sheets is False


def test_first_sheet_only_conflicts_with_default_all_sheets() -> None:
    text = manifest_with(
        **{
            "api_version = 2": 'api_version = "2.1"',
            "default_all_sheets = true": (
                "default_all_sheets = true\nfirst_sheet_only = true"
            ),
        },
    )
    with pytest.raises(ManifestError) as error:
        parse_manifest(text)
    assert error.value.code == "manifest_invalid"
    assert "não os dois" in str(error.value)


def test_icon_needs_api_2_2() -> None:
    icon_line = 'default_all_sheets = true\nicon = "table_chart"'
    text = manifest_with(**{"default_all_sheets = true": icon_line})
    for older in ("api_version = 2", 'api_version = "2.1"'):
        with pytest.raises(ManifestError) as error:
            parse_manifest(text.replace("api_version = 2", older))
        assert error.value.code == "manifest_invalid"
        assert '"2.2"' in str(error.value)

    manifest = parse_manifest(
        text.replace("api_version = 2", 'api_version = "2.2"'),
    )
    assert manifest.ui.icon == "table_chart"
    assert manifest.api_label == "2.2"


def test_icon_defaults_to_empty() -> None:
    assert parse_manifest(VALID_MANIFEST).ui.icon == ""


@pytest.mark.parametrize("value", ['"TABLE_CHART"', '"table-chart"', '""', '"1x"', "3"])
def test_icon_with_bad_shape_fails(value: str) -> None:
    text = manifest_with(
        **{
            "api_version = 2": 'api_version = "2.2"',
            "default_all_sheets = true": f"default_all_sheets = true\nicon = {value}",
        },
    )
    with pytest.raises(ManifestError) as error:
        parse_manifest(text)
    assert error.value.code == "manifest_invalid"


@pytest.mark.parametrize(
    ("installed", "incoming", "expected"),
    [
        ("1.9.0", "1.10.0", "newer"),
        ("1.0.0", "1.0.0", "same"),
        ("2.0.0", "1.9.9", "older"),
    ],
)
def test_compare_versions_uses_numbers(
    installed: str, incoming: str, expected: str
) -> None:
    assert compare_versions(installed, incoming) == expected

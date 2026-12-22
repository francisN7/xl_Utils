"""``RunFailure``: texto pronto no painel e “Executar de novo” só nessa falha."""

from __future__ import annotations

from xl_utils.ui.components.tool_layout import ToolLayout
from xl_utils.ui.components.tool_run import RunFailure


def make_layout(error: Exception) -> ToolLayout:
    def handler(*_args: object) -> None:
        raise error

    return ToolLayout("Título", "Descrição", run_handler=handler)


def retry_visible(layout: ToolLayout) -> bool:
    return bool(layout.result.actions._retry_button.visible)


def test_run_failure_shows_its_text_and_retry() -> None:
    layout = make_layout(RunFailure("A tela falhou.", "A execução parou."))

    layout.runner._execute_sync()

    assert layout.result.kind == "error"
    assert layout.result.status == "A tela falhou."
    assert layout.result.detail == "A execução parou."
    assert retry_visible(layout)

    layout.result.set_idle()
    assert not retry_visible(layout)


def test_other_failure_has_no_retry() -> None:
    layout = make_layout(RuntimeError("x"))

    layout.runner._execute_sync()

    assert layout.result.kind == "error"
    assert not retry_visible(layout)

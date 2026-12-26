"""Ferramenta montada a partir do manifesto do plugin, sem Flet no plugin."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from pathlib import Path

import flet as ft

from xl_utils import __version__
from xl_utils.controllers.plugins import (
    PluginOutcome,
    execute_plugin,
    save_items_for,
)
from xl_utils.core.errors import InputError
from xl_utils.core.plugins.manifest import MAX_TEXT_LENGTH, OptionSpec
from xl_utils.core.plugins.page import OptionError, PageSpec, validate
from xl_utils.shared.log import RunLog
from xl_utils.shared.plugins.install import InstalledPlugin
from xl_utils.shared.plugins.loader import (
    PluginLoader,
    PluginLoadError,
    package_name,
)
from xl_utils.shared.progress import CancelToken, NullReporter, ProgressReporter
from xl_utils.ui import theme
from xl_utils.ui.components.option_fields import checkbox_row, labeled_field
from xl_utils.ui.components.plugin_page import PluginPage
from xl_utils.ui.components.plugin_questions import PluginQuestions, ScreenFailed
from xl_utils.ui.components.result_panel import ResultPanel
from xl_utils.ui.components.tool_layout import ToolLayout
from xl_utils.ui.components.tool_run import RunFailure
from xl_utils.ui.drive import DriveSession
from xl_utils.ui.state import ToolState

# Textos aprovados no ADR 0044.
OUTDATED_TITLE = "Este plugin precisa ser atualizado"
OUTDATED_DETAIL = (
    "Ele usa telas que saíram do xl_Utils 0.6.1. Instale uma versão nova do plugin."
)


def build_plugin_page(
    plugin: InstalledPlugin,
    *,
    loader: PluginLoader,
    drive: DriveSession | None = None,
    on_back: Callable[[], None] | None = None,
) -> ft.Control:
    """Monta a página declarativa e conecta o botão Executar ao plugin."""
    if plugin.manifest is None:
        return _broken(plugin, "O manifesto não foi lido; reabra a área de plugins.")
    spec = PageSpec.from_manifest(plugin.manifest)
    controls: dict[str, ft.Control] = {}
    labels = [slot.label for slot in spec.inputs]
    slots = {slot.label: slot.key for slot in spec.inputs}
    required = {slot.label for slot in spec.inputs if slot.required}

    def options(_state: ToolState, _overlay: object = None) -> ft.Control:
        return _options_panel(spec, controls)

    def ready(_state: ToolState, selected: Mapping[str, Path | None]) -> bool:
        return all(selected.get(label) is not None for label in required)

    # Página desenhada pelo plugin (API 3) no lugar das opções do manifesto.
    custom = PluginPage(plugin, loader) if plugin.manifest.ui.page else None
    values: dict[str, object] = {}

    def prepare() -> None:
        # Fora de ``state.options``, que vai para o diagnóstico.
        values.clear()
        values.update(custom.read() if custom else _collect(spec, controls))

    layout = ToolLayout(
        spec.title,
        spec.description,
        options=options if spec.options else None,
        note=spec.note,
        multiple_files=spec.multiple_files,
        default_all_sheets=spec.default_all_sheets,
        first_sheet_only=spec.first_sheet_only,
        inputs=labels or None,
        ready=ready if labels else None,
        run_handler=lambda state, result, progress, token: _run(
            plugin,
            loader,
            spec,
            dict(values),
            slots,
            state,
            result,
            progress,
            token,
            questions,
        ),
        drive=drive,
        body=custom.body if custom else None,
        on_inputs=custom.changed if custom else None,
        prepare=prepare,
    )
    if custom is not None:
        custom.bind(layout)
    questions = PluginQuestions(
        name=plugin.name,
        overlay=layout.question_overlay,
        page=lambda: layout._page(),
        files=lambda: _screen_files(layout.state),
        cancel_run=lambda: layout.runner._cancel_clicked(),
        package=package_name(plugin.id),
    )
    # A tela do plugin cobre o painel: o andamento também vai para ela.
    layout.result.on_progress = questions.apply_progress

    parts: list[ft.Control] = []
    if on_back is not None:
        parts.append(
            ft.Container(
                content=ft.TextButton(
                    "Voltar",
                    icon=ft.Icons.ARROW_BACK,
                    on_click=lambda _event: on_back(),
                ),
                padding=ft.Padding.only(left=16, top=8),
            )
        )
    parts.append(layout.control)
    page = ft.Column(controls=parts, spacing=0, expand=True)
    page.data = {"layout": layout, "questions": questions, "plugin_page": custom}
    return page


def questions_of(view: ft.Control | None) -> PluginQuestions | None:
    """As perguntas de uma página de plugin; página quebrada não tem."""
    data = None if view is None else view.data
    return data["questions"] if isinstance(data, dict) else None


def plugin_page_of(view: ft.Control | None) -> PluginPage | None:
    """O corpo desenhado pelo plugin, se a página tem um."""
    data = None if view is None else view.data
    return data.get("plugin_page") if isinstance(data, dict) else None


def tool_busy(view: ft.Control | None) -> bool:
    """A página está executando, salvando ou escolhendo arquivo."""
    data = None if view is None else view.data
    return isinstance(data, dict) and bool(data["layout"].busy.reason)


def abort_tool_page(view: ft.Control | None) -> None:
    """Cancela a execução da página e tira a pergunta (app fechando, remoção)."""
    data = None if view is None else view.data
    if isinstance(data, dict):
        data["layout"].runner.abort()
        data["questions"].dismiss()
        if data.get("plugin_page") is not None:
            data["plugin_page"].dispose()


def _screen_files(state: ToolState) -> list[Path]:
    """Arquivos escolhidos na tela, sem repetir, para o contexto do passo."""
    named = [path for path in state.inputs.values() if path is not None]
    return list(dict.fromkeys([*state.files, *named]))


def _options_panel(
    spec: PageSpec,
    controls: dict[str, ft.Control],
) -> ft.Control:
    fields: list[ft.Control] = []
    for option in spec.options:
        if option.kind == "bool":
            row, checkbox = checkbox_row(option.label, bool(option.default))
            controls[option.key] = checkbox
            fields.append(row)
        else:
            control = _control(option)
            controls[option.key] = control
            fields.append(labeled_field(option.label, control))
        hint = _hint(option)
        if hint:
            fields.append(
                ft.Text(hint, size=theme.FONT_XS, color=theme.palette.MUTED),
            )
    return ft.Column(controls=fields, spacing=8)


def _control(option: OptionSpec) -> ft.Control:
    if option.kind == "text":
        return ft.TextField(
            value=str(option.default),
            max_length=MAX_TEXT_LENGTH,
            dense=True,
            text_size=theme.FONT_SM,
        )
    if option.kind == "int":
        return ft.TextField(
            value=str(option.default),
            input_filter=_int_filter(option),
            keyboard_type=ft.KeyboardType.NUMBER,
            dense=True,
            text_size=theme.FONT_SM,
        )
    return ft.Dropdown(
        value=str(option.default),
        options=[
            ft.DropdownOption(key=choice, text=choice) for choice in option.choices
        ],
        dense=True,
        text_size=theme.FONT_SM,
    )


def _int_filter(option: OptionSpec) -> ft.InputFilter:
    """Aceita o sinal de menos só quando o ``min`` declarado é negativo."""
    if option.min is not None and option.min < 0:
        return ft.InputFilter(regex_string=r"^-?[0-9]*$")
    return ft.NumbersOnlyInputFilter()


def _hint(option: OptionSpec) -> str:
    if option.help:
        return option.help
    if option.kind == "int" and (option.min is not None or option.max is not None):
        low = "—" if option.min is None else str(option.min)
        high = "—" if option.max is None else str(option.max)
        return f"De {low} a {high}."
    return ""


def _run(
    plugin: InstalledPlugin,
    loader: PluginLoader,
    spec: PageSpec,
    options: Mapping[str, object],
    slots: Mapping[str, str],
    state: ToolState,
    result: ResultPanel,
    progress: ProgressReporter | NullReporter,
    token: CancelToken,
    questions: PluginQuestions,
) -> None:
    inputs = {
        slots[label]: path for label, path in state.inputs.items() if label in slots
    }
    sheets = {path: tuple(names) for path, names in state.selected_sheets.items()}
    questions.start_run()
    # Sem página (testes sem tela) não há onde perguntar: ``ask`` falha na hora
    # em vez de travar o próprio loop.
    screens = hasattr(questions.current_page(), "run_task")
    try:
        outcome = execute_plugin(
            plugin,
            loader=loader,
            files=tuple(state.files),
            inputs=inputs,
            sheets=sheets,
            options=options,
            log=state.log or RunLog(),
            progress=progress,
            token=token,
            app_version=__version__,
            present=questions.present if screens else None,
            on_rows=questions.set_rows,
        )
    except PluginLoadError as error:
        if error.code != "api_removed":
            raise
        raise RunFailure(OUTDATED_TITLE, OUTDATED_DETAIL) from None
    except ScreenFailed as error:
        raise RunFailure(
            f"A tela do plugin {plugin.name} falhou.",
            f"A execução parou ({error.kind}). Nenhum arquivo foi gravado.",
        ) from None
    finally:
        questions.dismiss_from_thread()
    _show(plugin, spec, state, result, outcome, token)


def _collect(
    spec: PageSpec,
    controls: Mapping[str, ft.Control],
) -> dict[str, str | int | bool]:
    values: dict[str, object] = {}
    for option in spec.options:
        control = controls.get(option.key)
        values[option.key] = getattr(control, "value", None)
    try:
        return validate(spec, values)
    except OptionError as error:
        raise InputError(str(error)) from error


def _show(
    plugin: InstalledPlugin,
    spec: PageSpec,
    state: ToolState,
    result: ResultPanel,
    outcome: PluginOutcome,
    token: CancelToken,
) -> None:
    items = save_items_for(
        plugin,
        spec.title,
        outcome,
        files=state.files,
        inputs=state.inputs,
    )
    if token.cancelled:
        result.set_cancelled(
            outcome.frames or None,
            "Execução cancelada",
            outcome.message,
        )
        return
    if not outcome.frames:
        result.set_info(
            spec.title,
            outcome.message or "O plugin não devolveu tabelas.",
        )
        return
    state.result = dict(outcome.frames)
    state.save_items = items
    state.message = outcome.message
    detail = outcome.message or f"{len(outcome.frames)} tabela(s) pronta(s)"
    result.set_ready(outcome.frames, f"{spec.title} concluído", detail)


def _broken(plugin: InstalledPlugin, detail: str) -> ft.Control:
    return ft.Container(
        content=ft.Column(
            controls=[
                # Título longe da faixa do menu do topo, como nas demais páginas.
                theme.menu_band(
                    ft.Container(
                        content=ft.Text(
                            plugin.name,
                            size=theme.FONT_TITLE,
                            weight=ft.FontWeight.BOLD,
                        ),
                        padding=ft.Padding.only(right=theme.TOP_MENU_RESERVE),
                    )
                ),
                ft.Text(detail, size=theme.FONT_SM, color=theme.palette.RED),
            ],
            spacing=8,
        ),
        padding=24,
        expand=True,
    )


__all__ = [
    "abort_tool_page",
    "build_plugin_page",
    "plugin_page_of",
    "questions_of",
    "tool_busy",
]

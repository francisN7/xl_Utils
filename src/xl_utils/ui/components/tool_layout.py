"""Anatomia comum das páginas: cabeçalho, entrada/opções, resultado e barra.

O ``ToolLayout`` só monta a tela; entradas, execução, gravação local e Drive
ficam nos controladores de ``tool_*.py``, que falam entre si pelo layout.
"""

import contextlib
from collections.abc import Callable, Sequence
from typing import Protocol

import flet as ft

from xl_utils.core.mime import SUPPORTED_SUFFIXES
from xl_utils.ui import theme
from xl_utils.ui.components.overlay_host import OverlayHost
from xl_utils.ui.components.result_panel import ResultPanel
from xl_utils.ui.components.sheet_selector import SheetSelector
from xl_utils.ui.components.tool_busy import ToolBusy
from xl_utils.ui.components.tool_drive_save import DriveSaveFlow
from xl_utils.ui.components.tool_inputs import Hint, InputController, ReadyCheck
from xl_utils.ui.components.tool_run import RunController, RunHandler
from xl_utils.ui.components.tool_save import SaveController
from xl_utils.ui.drive import DriveSession
from xl_utils.ui.state import ToolState


class OptionsPanel(Protocol):
    """Controle de opções que se reconstrói quando a entrada muda."""

    @property
    def control(self) -> ft.Control: ...

    def refresh(self) -> None: ...


OptionsFactory = Callable[[ToolState, OverlayHost], ft.Control | OptionsPanel]


class ToolLayout:
    """Layout compartilhado por todas as páginas de ferramenta."""

    def __init__(
        self,
        title: str,
        description: str,
        *,
        options: OptionsFactory | ft.Control | None = None,
        note: str = "",
        multiple_files: bool = False,
        default_all_sheets: bool = False,
        first_sheet_only: bool = False,
        inputs: Sequence[str] | None = None,
        ready: ReadyCheck | None = None,
        hint: Hint | None = None,
        run_handler: RunHandler | None = None,
        drive: DriveSession | None = None,
        accepted: frozenset[str] = SUPPORTED_SUFFIXES,
    ) -> None:
        self.state = ToolState()
        self._title = title
        self.busy = ToolBusy(self)
        self.runner = RunController(self, run_handler)
        self.saver = SaveController(self)
        self.drive_flow = DriveSaveFlow(self, drive)
        self.inputs = InputController(
            self,
            multiple_files=multiple_files,
            default_all_sheets=default_all_sheets,
            first_sheet_only=first_sheet_only,
            inputs=inputs,
            ready=ready,
            hint=hint,
            drive=drive,
            accepted=accepted,
        )
        self.file_input = self.inputs.file_input
        self.result = ResultPanel(
            on_save=self.saver._save_clicked,
            on_save_output=self.saver._save_output_clicked,
            on_save_drive=self.drive_flow._save_drive_clicked,
            on_retry=self.runner._run,
        )
        if drive is not None:
            drive.subscribe(self.drive_flow._drive_changed)
        self.sheet_selector = SheetSelector(
            self.state,
            on_change=self.inputs._selection_changed,
            labels=self.inputs.slot_labels,
        )

        self._summary = ft.Text(
            "",
            size=theme.FONT_SM,
            color=theme.palette.MUTED,
            expand=True,
            max_lines=1,
            overflow=ft.TextOverflow.ELLIPSIS,
        )
        self.inputs.update_summary()

        self._run_button = ft.FilledButton(
            "Executar",
            icon=ft.Icons.PLAY_ARROW,
            disabled=True,
            on_click=self.runner._run,
        )
        self._cancel_button = ft.OutlinedButton(
            "Cancelar",
            icon=ft.Icons.CANCEL,
            visible=False,
            on_click=self.runner._cancel_clicked,
        )

        header = theme.menu_band(
            ft.Container(
                content=ft.Row(
                    controls=[
                        ft.Column(
                            controls=[
                                ft.Text(
                                    title,
                                    size=theme.FONT_TITLE,
                                    weight=ft.FontWeight.BOLD,
                                ),
                                ft.Text(
                                    description,
                                    size=theme.FONT_SM,
                                    color=theme.palette.MUTED,
                                ),
                            ],
                            spacing=2,
                            expand=True,
                        ),
                        ft.Container(
                            content=ft.Text(
                                "Pronto",
                                size=theme.FONT_XS,
                                weight=ft.FontWeight.BOLD,
                                color=theme.palette.GREEN,
                            ),
                            bgcolor=theme.palette.SUCCESS_BG,
                            border=ft.Border.all(1, theme.palette.SUCCESS_BORDER),
                            border_radius=999,
                            padding=ft.Padding.symmetric(
                                vertical=5,
                                horizontal=10,
                            ),
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                padding=ft.Padding.only(bottom=16, right=theme.TOP_MENU_RESERVE),
            )
        )

        if self.inputs.labels:
            entrada_controls: list[ft.Control] = [
                ft.Column(
                    controls=[
                        ft.Text(
                            label,
                            size=theme.FONT_XS,
                            weight=ft.FontWeight.BOLD,
                            color=theme.palette.CHIP_TEXT,
                        ),
                        self.inputs.labeled_control(label).control,
                    ],
                    spacing=6,
                )
                for label in self.inputs.labels
            ]
        else:
            entrada_controls = [self.file_input.control]
        if not self.inputs.first_sheet_only:
            entrada_controls += [
                ft.Divider(height=1, color=theme.palette.BORDER),
                self.sheet_selector.control,
            ]
        if note:
            entrada_controls.append(
                ft.Text(
                    note,
                    size=theme.FONT_XS,
                    color=theme.palette.MUTED,
                )
            )
        entrada = ft.Column(
            controls=entrada_controls,
            spacing=10,
        )

        self._overlay = OverlayHost()
        # Host próprio da prévia: o das opções já guarda o quadro do Mesclar.
        self._preview_overlay = OverlayHost()
        # Passo da pergunta de um plugin (ADR 0043), por cima de tudo.
        self.question_overlay = OverlayHost()
        self.result.set_overlay(self._preview_overlay)
        options_control, self._options_refresh = _build_options(
            options,
            self.state,
            self._overlay,
        )
        left_controls: list[ft.Control] = [_card("1. Entrada", entrada)]
        if options_control is not None:
            left_controls.append(_card("2. Opções", options_control))
        left = ft.Column(
            controls=left_controls,
            spacing=16,
            expand=1,
            scroll=ft.ScrollMode.HIDDEN,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )
        result_step = "3" if options_control is not None else "2"
        right = ft.Column(
            controls=[
                _card(
                    f"{result_step}. Resultado",
                    self.result.control,
                )
            ],
            spacing=16,
            expand=1,
            scroll=ft.ScrollMode.HIDDEN,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )

        body = ft.Row(
            controls=[left, right],
            spacing=16,
            expand=True,
            vertical_alignment=ft.CrossAxisAlignment.STRETCH,
        )

        action_bar = ft.Container(
            content=ft.Column(
                controls=[
                    ft.Divider(height=1, color=theme.palette.BORDER),
                    ft.Row(
                        controls=[self._summary, self._cancel_button, self._run_button],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                ],
                spacing=10,
            ),
            padding=ft.Padding.only(top=16),
        )

        page = ft.Container(
            content=ft.Column(
                controls=[header, body, action_bar],
                spacing=0,
                expand=True,
            ),
            padding=24,
            expand=True,
        )
        self.control = ft.Stack(
            controls=[
                page,
                self._overlay.control,
                self._preview_overlay.control,
                self.question_overlay.control,
            ],
            fit=ft.StackFit.EXPAND,
            expand=True,
        )

    def _page(self) -> ft.Page | None:
        try:
            return self.control.page
        except RuntimeError:
            return None

    def refresh(self) -> None:
        """Reavalia o resumo e o botão depois de mudar uma opção."""
        self.inputs.update_summary()
        self._run_button.disabled = (
            bool(self.busy.reason)
            or self.inputs.sheet_loading
            or not self.inputs.ready()
        )
        self._refresh()

    def _refresh(self) -> None:
        with contextlib.suppress(RuntimeError):
            self.control.update()


def _card(
    title: str,
    content: ft.Control,
    *,
    expand: int | None = None,
) -> ft.Container:
    return ft.Container(
        content=ft.Column(
            controls=[
                ft.Text(
                    title,
                    size=theme.FONT_SM,
                    weight=ft.FontWeight.BOLD,
                    color=theme.palette.CHIP_TEXT,
                ),
                content,
            ],
            spacing=10,
            expand=True,
        ),
        padding=16,
        bgcolor=theme.palette.SURFACE,
        border=ft.Border.all(1, theme.palette.BORDER),
        border_radius=12,
        clip_behavior=ft.ClipBehavior.HARD_EDGE,
        expand=expand,
    )


def _build_options(
    options: OptionsFactory | ft.Control | None,
    state: ToolState,
    overlay: OverlayHost,
) -> tuple[ft.Control | None, Callable[[], None] | None]:
    if options is None:
        return None, None
    if isinstance(options, ft.Control):
        return options, None

    panel = options(state, overlay)
    if isinstance(panel, ft.Control):
        return panel, None
    return panel.control, panel.refresh

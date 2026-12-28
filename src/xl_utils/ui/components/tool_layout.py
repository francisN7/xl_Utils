"""Anatomia comum das páginas: cabeçalho, entrada/opções, resultado e barra.

O ``ToolLayout`` só monta a tela; entradas, execução, gravação local e Drive
ficam nos controladores de ``tool_*.py``, que falam entre si pelo layout.
"""

import contextlib
from collections.abc import Callable, Sequence
from typing import Protocol

import flet as ft

from xl_utils.core.mime import SUPPORTED_SUFFIXES
from xl_utils.ui import responsive, theme
from xl_utils.ui.components.overlay_host import OverlayHost
from xl_utils.ui.components.result_panel import ResultPanel
from xl_utils.ui.components.sheet_selector import SheetSelector
from xl_utils.ui.components.tool_badge import ToolBadge, badge_state
from xl_utils.ui.components.tool_busy import ToolBusy
from xl_utils.ui.components.tool_cards import SPLIT_BREAKPOINT, card, split
from xl_utils.ui.components.tool_drive_save import DriveSaveFlow
from xl_utils.ui.components.tool_inputs import Hint, InputController, ReadyCheck
from xl_utils.ui.components.tool_run import RunController, RunHandler
from xl_utils.ui.components.tool_save import SaveController
from xl_utils.ui.drive import DriveSession
from xl_utils.ui.motion import wants_less_motion
from xl_utils.ui.state import ToolState


class OptionsPanel(Protocol):
    """Controle de opções que se reconstrói quando a entrada muda."""

    @property
    def control(self) -> ft.Control: ...

    def refresh(self) -> None: ...


# Margem em volta da ferramenta; a largura útil da página do plugin a desconta.
PAGE_PADDING = 24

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
        body: ft.Control | None = None,
        on_inputs: Callable[[], None] | None = None,
        prepare: Callable[[], None] | None = None,
    ) -> None:
        """``body`` substitui as duas colunas (página do plugin, ADR 0044).

        Quem o passa mostra ``attachments`` e ``result.control`` onde quiser e
        recebe ``on_inputs`` quando anexo ou aba muda. ``prepare`` lê as opções
        no loop, antes de cada execução.
        """
        self.state = ToolState()
        self.prepare = prepare
        # Ferramenta que não pode executar (página de plugin com erro).
        self.blocked = False
        # Chamada a cada mudança de estado, antes de redesenhar (só no loop).
        self.on_sync: Callable[[], None] | None = None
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
        self.badge = ToolBadge()
        self._motion_asked = False
        self.result = ResultPanel(
            on_save=self.saver._save_clicked,
            on_save_output=self.saver._save_output_clicked,
            on_save_drive=self.drive_flow._save_drive_clicked,
            on_retry=self.runner._run,
        )
        self.result.on_update = self._badge_changed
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
                                    color=theme.palette.SECONDARY_TEXT,
                                ),
                            ],
                            spacing=2,
                            expand=True,
                        ),
                        self.badge.control,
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
        self.attachments = entrada = ft.Column(
            controls=entrada_controls,
            spacing=10,
        )

        self._overlay = OverlayHost()
        # Host próprio da prévia: o das opções já guarda o quadro do Mesclar.
        self._preview_overlay = OverlayHost()
        # Passo da pergunta de um plugin (ADR 0043), por cima de tudo.
        self.question_overlay = OverlayHost()
        self.result.set_overlay(self._preview_overlay)
        self._options_refresh = on_inputs
        if body is None:
            body = self._columns(options, entrada)

        action_bar = ft.Container(
            content=ft.Column(
                controls=[
                    ft.Divider(height=1, color=theme.palette.BORDER),
                    responsive.register(
                        ft.Row(
                            controls=[
                                self._summary,
                                self._cancel_button,
                                self._run_button,
                            ],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        ),
                        SPLIT_BREAKPOINT,
                        _stack_action_bar,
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
            padding=PAGE_PADDING,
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

    def _columns(
        self,
        options: OptionsFactory | ft.Control | None,
        entrada: ft.Control,
    ) -> ft.Control:
        """Entrada e opções à esquerda, resultado à direita."""
        options_control, self._options_refresh = _build_options(
            options,
            self.state,
            self._overlay,
        )
        left: list[ft.Control] = [card("1. Entrada", entrada)]
        if options_control is not None:
            left.append(card("2. Opções", options_control))
        step = "3" if options_control is not None else "2"
        return split(left, card(f"{step}. Resultado", self.result.control))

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
        self._sync_badge()
        with contextlib.suppress(RuntimeError):
            self.control.update()

    def _sync_badge(self) -> bool:
        """Acerta a etiqueta com o painel; ``True`` se ela mudou. Só no loop."""
        if self.on_sync is not None:
            self.on_sync()
        changed = self.badge.show(
            badge_state(
                blocked=self.blocked,
                kind=self.result.kind,
                reason=self.busy.reason,
                cancelling=self.runner.cancelling,
                save_failed=self.result.save_failed,
                ready=self.inputs.ready(),
                loading=self.inputs.sheet_loading,
                unknown_format=any(
                    not check.identified for check in self.inputs.formats.values()
                ),
                previous=self.badge.state,
            )
        )
        if changed:
            self._ask_motion()
        return changed

    def _badge_changed(self) -> None:
        """Redesenha só a etiqueta quando o painel muda sozinho."""
        if self._sync_badge():
            with contextlib.suppress(RuntimeError):
                self.badge.control.update()

    def _ask_motion(self) -> None:
        """Na primeira vez que o anel girar, pergunta se o sistema quer menos."""
        if self._motion_asked or not self.badge.spinning:
            return
        page = self._page()
        if not isinstance(page, ft.Page):
            return
        self._motion_asked = True
        page.run_task(self._read_motion)

    async def _read_motion(self) -> None:
        if await wants_less_motion():
            self.badge.keep_still()
            with contextlib.suppress(RuntimeError):
                self.badge.control.update()


def _stack_action_bar(row: ft.Row, narrow: bool) -> None:
    """Na janela estreita, resumo numa linha e cada botão na largura toda."""
    summary, *buttons = row.controls
    assert isinstance(summary, ft.Text)
    row.wrap = narrow
    summary.expand = None if narrow else True
    summary.max_lines = None if narrow else 1
    # Com reticências o Flutter para na primeira linha, mesmo sem ``max_lines``.
    summary.overflow = ft.TextOverflow.CLIP if narrow else ft.TextOverflow.ELLIPSIS
    for control in (summary, *buttons):
        assert isinstance(control, ft.Text | ft.FilledButton | ft.OutlinedButton)
        control.width = responsive.FULL_WIDTH if narrow else None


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

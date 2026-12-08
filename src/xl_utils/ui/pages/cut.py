"""Ligação da página com a ferramenta de recorte de planilhas."""

import contextlib
from collections.abc import Callable
from pathlib import Path

import flet as ft

from xl_utils.controllers.cut import run_cut, sheet_columns
from xl_utils.core.errors import InputError
from xl_utils.core.tools.sort import SORT_KIND_LABELS, SortKey, SortKind
from xl_utils.shared.progress import CancelToken, NullReporter, ProgressReporter
from xl_utils.ui import theme
from xl_utils.ui.components.result_panel import ResultPanel
from xl_utils.ui.components.tool_layout import OverlayHost
from xl_utils.ui.pages.batch import (
    append_outcomes,
    pending_files,
    prefixed_frames,
    report_cancelled,
)
from xl_utils.ui.state import ToolState

DEFAULT_ROWS = "1000"
DEFAULT_PARTS = "2"
MODE_ROWS = "rows"
MODE_PARTS = "parts"
ASCENDING = "asc"
DESCENDING = "desc"
NO_COLUMN = "__nenhuma__"

type SheetKey = tuple[Path, str]


class CutOptions:
    """Modo de recorte e, opcional, a ordenação por aba antes de recortar."""

    def __init__(self, state: ToolState) -> None:
        self._state = state
        self._columns: dict[SheetKey, list[str]] = {}
        self._columns_source: tuple[object, ...] = ()
        self._plans: dict[SheetKey, list[SortKey]] = {}
        self._sheet_keys: list[SheetKey] = []
        self._current: SheetKey | None = None

        self._mode = ft.Dropdown(
            label="Modo de recorte",
            value=MODE_ROWS,
            dense=True,
            text_size=theme.FONT_SM,
            label_style=ft.TextStyle(size=theme.FONT_XS),
            options=[
                ft.DropdownOption(key=MODE_ROWS, text="Linhas por arquivo"),
                ft.DropdownOption(key=MODE_PARTS, text="Arquivos por aba"),
            ],
            on_select=self._mode_changed,
        )
        self._rows_field = _number_field("Linhas por arquivo", DEFAULT_ROWS)
        self._parts_field = _number_field(
            "Arquivos por aba",
            DEFAULT_PARTS,
            visible=False,
        )
        self._mode_hint = ft.Text(
            "O resto final fica no último arquivo.",
            size=theme.FONT_XS,
            color=theme.MUTED,
        )

        self._enabled = ft.Checkbox(
            label="Ordenar antes de recortar",
            value=False,
            on_change=self._enabled_changed,
        )
        self._sort_hint = ft.Text("", size=theme.FONT_XS, color=theme.MUTED)
        self._sheet = _dropdown("Aba", on_select=self._sheet_changed)
        self._rows = [_PriorityRow(number, self._row_changed) for number in (1, 2, 3)]
        self._copy = ft.TextButton(
            "Copiar para as outras abas",
            icon=ft.Icons.COPY_ALL,
            on_click=self._copy_clicked,
        )
        self._sort_block = ft.Column(
            controls=[
                self._sort_hint,
                self._sheet,
                *(row.control for row in self._rows),
                self._copy,
            ],
            spacing=8,
            visible=False,
        )

        state.options["cut_mode"] = self._mode
        state.options["rows_per_file"] = self._rows_field
        state.options["files_per_sheet"] = self._parts_field
        state.options["sort_enabled"] = self._enabled
        state.options["sort_plan"] = self._plans

        self.control = ft.Column(
            controls=[
                self._mode,
                self._rows_field,
                self._parts_field,
                self._mode_hint,
                ft.Divider(height=1),
                self._enabled,
                self._sort_block,
            ],
            spacing=8,
        )
        self.refresh()

    def refresh(self) -> None:
        """Relê as colunas das abas marcadas e reaplica a ordem de cada uma."""
        message = self._load_columns()
        for key in list(self._plans):
            columns = self._columns.get(key)
            if columns is None:
                del self._plans[key]
                continue
            self._plans[key] = [k for k in self._plans[key] if k.column in columns]
        self._sheet_keys = list(self._columns)
        if self._current not in self._columns:
            self._current = self._sheet_keys[0] if self._sheet_keys else None
        many_files = len({path for path, _sheet in self._sheet_keys}) > 1
        self._sheet.options = [
            ft.DropdownOption(
                key=str(index),
                text=f"{path.name} · {sheet}" if many_files else sheet,
            )
            for index, (path, sheet) in enumerate(self._sheet_keys)
        ]
        self._sheet.value = (
            str(self._sheet_keys.index(self._current))
            if self._current is not None
            else None
        )
        self._sort_hint.value = message
        self._sort_hint.visible = bool(message)
        has_sheets = bool(self._sheet_keys)
        self._sheet.visible = has_sheets
        self._copy.visible = len(self._sheet_keys) > 1
        for row in self._rows:
            row.control.visible = has_sheets
        self._show_current()
        self._update()

    def _load_columns(self) -> str:
        state = self._state
        if not state.files:
            self._set_columns((), {})
            return "Selecione os arquivos para escolher as colunas."
        if not state.sheet_names:
            return "Lendo as abas..."
        sources = [
            (path, set(state.selected_sheets.get(path, set()))) for path in state.files
        ]
        if not any(selected for _path, selected in sources):
            self._set_columns((), {})
            return "Marque ao menos uma aba."
        signature = tuple((path, tuple(sorted(selected))) for path, selected in sources)
        if signature == self._columns_source:
            return ""
        try:
            columns = sheet_columns(
                [(path, selected) for path, selected in sources if selected]
            )
        except Exception as error:  # noqa: BLE001 - erro exibido no cartão de opções
            self._set_columns((), {})
            return f"Não foi possível ler as colunas: {error}"
        self._set_columns(signature, columns)
        return ""

    def _set_columns(
        self,
        signature: tuple[object, ...],
        columns: dict[SheetKey, list[str]],
    ) -> None:
        self._columns_source = signature
        self._columns = columns

    def _show_current(self) -> None:
        columns = self._columns.get(self._current, []) if self._current else []
        keys = self._plans.get(self._current, []) if self._current else []
        for index, row in enumerate(self._rows):
            row.show(columns, keys[index] if index < len(keys) else None)

    def _store_current(self) -> None:
        if self._current is None:
            return
        keys: list[SortKey] = []
        for row in self._rows:
            key = row.key()
            if key is not None and all(key.column != k.column for k in keys):
                keys.append(key)
        if keys:
            self._plans[self._current] = keys
        else:
            self._plans.pop(self._current, None)

    def _mode_changed(self, _event=None) -> None:
        uses_parts = self._mode.value == MODE_PARTS
        self._rows_field.visible = not uses_parts
        self._parts_field.visible = uses_parts
        self._mode_hint.value = (
            "Divide cada aba em N arquivos; a quantidade vale por aba."
            if uses_parts
            else "O resto final fica no último arquivo."
        )
        self._update()

    def _enabled_changed(self, _event=None) -> None:
        self._sort_block.visible = bool(self._enabled.value)
        self._update()

    def _sheet_changed(self, _event=None) -> None:
        self._store_current()
        try:
            self._current = self._sheet_keys[int(self._sheet.value or "")]
        except ValueError, IndexError:
            return
        self._show_current()
        self._update()

    def _row_changed(self) -> None:
        self._store_current()

    def _copy_clicked(self, _event=None) -> None:
        """Aplica a ordem da aba atual às outras, pelo nome da coluna."""
        self._store_current()
        if self._current is None:
            return
        source = self._plans.get(self._current, [])
        copied = 0
        skipped: list[str] = []
        for key in self._sheet_keys:
            if key == self._current:
                continue
            columns = self._columns.get(key, [])
            keys = [item for item in source if item.column in columns]
            if len(keys) < len(source):
                skipped.append(key[1])
            if keys:
                self._plans[key] = keys
                copied += 1
            else:
                self._plans.pop(key, None)
        message = f"Ordem copiada para {copied} aba(s)."
        if skipped:
            message += f" Sem alguma coluna: {', '.join(skipped)}."
        self._sort_hint.value = message
        self._sort_hint.visible = True
        self._update()

    def _update(self) -> None:
        with contextlib.suppress(RuntimeError):
            self.control.update()


class _PriorityRow:
    """Coluna, tipo e sentido de uma prioridade de ordenação."""

    def __init__(self, number: int, on_change: Callable[[], None]) -> None:
        self._on_change = on_change
        self.column = _dropdown(
            f"{number}ª coluna",
            on_select=lambda _event: self._changed(),
        )
        self.kind = _dropdown(
            "Tipo",
            value=SortKind.TEXT.value,
            options=[
                ft.DropdownOption(key=kind.value, text=label)
                for kind, label in SORT_KIND_LABELS.items()
            ],
            on_select=lambda _event: self._changed(),
        )
        self.direction = _dropdown(
            "Sentido",
            value=ASCENDING,
            options=[
                ft.DropdownOption(key=ASCENDING, text="Crescente"),
                ft.DropdownOption(key=DESCENDING, text="Decrescente"),
            ],
            on_select=lambda _event: self._changed(),
        )
        self.control = ft.Column(
            controls=[
                self.column,
                ft.Row(controls=[self.kind, self.direction], spacing=8, wrap=True),
            ],
            spacing=6,
        )

    def show(self, columns: list[str], key: SortKey | None) -> None:
        """Mostra as colunas da aba atual e a prioridade guardada dela."""
        self.column.options = [
            ft.DropdownOption(key=NO_COLUMN, text="(nenhuma)"),
            *(ft.DropdownOption(key=name, text=name) for name in columns),
        ]
        self.column.value = key.column if key is not None else NO_COLUMN
        self.kind.value = (key.kind if key is not None else SortKind.TEXT).value
        self.direction.value = (
            DESCENDING if key is not None and key.descending else ASCENDING
        )

    def key(self) -> SortKey | None:
        """Prioridade escolhida, ou ``None`` com "(nenhuma)"."""
        column = self.column.value
        if not column or column == NO_COLUMN:
            return None
        try:
            kind = SortKind(self.kind.value)
        except ValueError:
            kind = SortKind.TEXT
        return SortKey(column, kind, self.direction.value == DESCENDING)

    def _changed(self) -> None:
        self._on_change()


def options(state: ToolState, _overlay: OverlayHost | None = None) -> CutOptions:
    """Monta o seletor de modo, o campo numérico e a ordenação por aba."""
    return CutOptions(state)


def run(
    state: ToolState,
    result: ResultPanel,
    progress: ProgressReporter | NullReporter,
    token: CancelToken,
) -> None:
    """Recorta cada arquivo selecionado e mostra os arquivos gerados."""
    if not state.files:
        result.set_info(
            "Selecione um arquivo",
            "Escolha uma planilha para recortar em partes.",
        )
        return

    pending = pending_files(state, result)
    if pending is None:
        return

    mode, value = _split_settings(state)
    plan = _sort_plan(state)
    outcomes = []
    cancelled = False
    for source, selected in pending:
        if token.cancelled:
            cancelled = True
            break
        progress.file_started(source.name)
        if mode == MODE_PARTS:
            outcome = run_cut(
                source,
                parts=value,
                selected=selected,
                sort_plan=_plan_for(plan, source),
                progress=progress,
            )
        else:
            outcome = run_cut(
                source,
                value,
                selected=selected,
                sort_plan=_plan_for(plan, source),
                progress=progress,
            )
        outcomes.append(outcome)
        progress.file_done(source.name)
    append_outcomes(state, outcomes)

    items = [item for outcome in outcomes for item in outcome.items]
    frames = prefixed_frames(outcomes, lambda outcome: outcome.preview)
    if cancelled:
        report_cancelled(state, result, frames, len(outcomes), len(pending))
        return
    state.save_items = items
    total_outputs = len(items)
    total_rows = sum(outcome.rows for outcome in outcomes)
    if not total_outputs:
        result.set_info(
            "Nenhuma aba encontrada",
            "As planilhas não têm abas para recortar.",
        )
        return

    state.result = frames
    state.message = (
        f"{len(outcomes)} arquivo(s), {total_outputs} arquivo(s) gerado(s), "
        f"{total_rows} linha(s)"
    )
    title = "Planilhas recortadas" if len(outcomes) > 1 else "Planilha recortada"
    detail = f"{state.message} · {_rule_text(mode, value)}"
    empty = sum(outcome.empty for outcome in outcomes)
    unconverted = sum(outcome.unconverted for outcome in outcomes)
    if empty or unconverted:
        detail += f" · {empty} vazio(s) e {unconverted} não convertido(s) no fim"
    result.set_ready(frames, title, detail)


def _dropdown(
    label: str,
    *,
    value: str | None = None,
    options: list[ft.DropdownOption] | None = None,
    on_select: Callable | None = None,
) -> ft.Dropdown:
    return ft.Dropdown(
        label=label,
        value=value,
        dense=True,
        text_size=theme.FONT_SM,
        label_style=ft.TextStyle(size=theme.FONT_XS),
        options=options or [],
        on_select=on_select,
    )


def _sort_plan(state: ToolState) -> dict[SheetKey, list[SortKey]]:
    """Ordem de cada aba, só com o liga marcado."""
    enabled = state.options.get("sort_enabled")
    if not isinstance(enabled, ft.Checkbox) or not enabled.value:
        return {}
    plan = state.options.get("sort_plan")
    return dict(plan) if isinstance(plan, dict) else {}


def _plan_for(
    plan: dict[SheetKey, list[SortKey]],
    source: Path,
) -> dict[str, list[SortKey]] | None:
    sheets = {sheet: keys for (path, sheet), keys in plan.items() if path == source}
    return sheets or None


def _number_field(label: str, value: str, *, visible: bool = True) -> ft.TextField:
    return ft.TextField(
        label=label,
        value=value,
        dense=True,
        text_size=theme.FONT_SM,
        label_style=ft.TextStyle(size=theme.FONT_XS),
        visible=visible,
    )


def _split_settings(state: ToolState) -> tuple[str, int]:
    mode = _mode(state)
    if mode == MODE_PARTS:
        value = _int_option(state, "files_per_sheet", DEFAULT_PARTS, "arquivos por aba")
        problem = "A quantidade de arquivos por aba deve ser maior que zero."
    else:
        value = _int_option(state, "rows_per_file", DEFAULT_ROWS, "linhas por arquivo")
        problem = "O número de linhas por arquivo deve ser maior que zero."
    if value <= 0:
        raise InputError(problem)
    return mode, value


def _mode(state: ToolState) -> str:
    control = state.options.get("cut_mode")
    raw = control.value if isinstance(control, ft.Dropdown) else MODE_ROWS
    return MODE_PARTS if raw == MODE_PARTS else MODE_ROWS


def _int_option(state: ToolState, key: str, default: str, label: str) -> int:
    control = state.options.get(key)
    raw = control.value if isinstance(control, ft.TextField) else default
    try:
        return int(raw.strip())
    except AttributeError, ValueError:
        raise InputError(f"Informe um número inteiro de {label}.") from None


def _rule_text(mode: str, value: int) -> str:
    if mode == MODE_PARTS:
        return f"{value} arquivo(s) por aba"
    return f"{value} linha(s) por arquivo"

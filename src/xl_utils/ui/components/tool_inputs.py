"""Entradas de uma ferramenta: arquivos, formato real e leitura das abas."""

import asyncio
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import TYPE_CHECKING

from xl_utils.core.io import list_sheets
from xl_utils.core.mime import FormatCheck, check_format
from xl_utils.ui.components.file_input import FileInput
from xl_utils.ui.components.sheet_selector import LOADING_TEXT, loading_text
from xl_utils.ui.drive import DriveSession
from xl_utils.ui.state import ToolState

if TYPE_CHECKING:
    from xl_utils.ui.components.tool_layout import ToolLayout

ReadyCheck = Callable[[ToolState, Mapping[str, Path | None]], bool]

Hint = Callable[[ToolState, Mapping[str, Path | None]], str | None]

IDLE_EMPTY = "Selecione um arquivo para começar."
IDLE_READY = "Pronto para executar."
IDLE_FORMAT = "Formato não identificado: troque o arquivo."
LOADING_DETAIL = "Aguarde a lista de abas terminar de carregar."


class InputController:
    """Entradas (simples ou rotuladas), formatos detectados e abas lidas."""

    def __init__(
        self,
        host: ToolLayout,
        *,
        multiple_files: bool,
        default_all_sheets: bool,
        first_sheet_only: bool,
        inputs: Sequence[str] | None,
        ready: ReadyCheck | None,
        hint: Hint | None,
        drive: DriveSession | None,
        accepted: frozenset[str],
    ) -> None:
        self._host = host
        # Só o que a ferramenta lê; o resto fica "não identificado".
        self._accepted = accepted
        self._ready_check = ready
        self._hint = hint
        self._default_all_sheets = default_all_sheets
        # Plugin que lê só a primeira aba: seleção fixa e chips ocultos.
        self.first_sheet_only = first_sheet_only
        self.labels = tuple(inputs or ())
        self._input_files: dict[str, Path | None] = {
            label: None for label in self.labels
        }
        self._file_inputs: dict[str, FileInput] = {}
        if self.labels:
            for label in self.labels:
                self._file_inputs[label] = FileInput(
                    lambda files, name=label: self._labeled_changed(name, files),
                    multiple=False,
                    drive=drive,
                    accepted=accepted,
                )
            self.file_input = next(iter(self._file_inputs.values()))
        else:
            self.file_input = FileInput(
                self._files_changed,
                multiple=multiple_files,
                drive=drive,
                accepted=accepted,
            )
        self.formats: dict[Path, FormatCheck] = {}
        self.sheet_loading = False
        self._sheet_progress = (0, 0)

    def labeled_control(self, label: str) -> FileInput:
        return self._file_inputs[label]

    def _files_changed(self, files: list[Path]) -> None:
        self._host.state.select_files(files)
        self._inputs_changed()

    def _labeled_changed(self, label: str, files: list[Path]) -> None:
        """Guarda a planilha de uma entrada rotulada e atualiza o botão."""
        state = self._host.state
        self._input_files[label] = files[-1] if files else None
        selected = [path for path in self._input_files.values() if path is not None]
        state.select_files(selected)
        state.inputs = {
            name: path for name, path in self._input_files.items() if path is not None
        }
        self._inputs_changed()

    def _inputs_changed(self) -> None:
        """Rotina única depois de trocar arquivo, simples ou rotulado."""
        host = self._host
        self.check_formats()
        host.sheet_selector.set_failures([])
        host.sheet_selector.refresh()
        self.update_summary()
        host._run_button.disabled = not self.ready()
        host.result.set_idle(self.idle_message())
        self.refresh_options()
        host.drive_flow._update_drive_mode()
        host._refresh()
        self._start_sheet_load()

    def slot_labels(self) -> dict[Path, str]:
        """Rótulo de cada arquivo de entrada nomeada, para os grupos de chips."""
        labels: dict[Path, str] = {}
        for label, path in self._input_files.items():
            if path is not None:
                labels[path] = f"{labels[path]} + {label}" if path in labels else label
        return labels

    def ready(self) -> bool:
        """Diz se as entradas exigidas pelo fluxo atual estão prontas."""
        if self._host.blocked:
            return False
        if not self._host.state.files:
            return False
        if not self.labels:
            return True
        if self._ready_check is not None:
            return self._ready_check(self._host.state, self._input_files)
        return all(self._input_files.get(label) is not None for label in self.labels)

    def idle_message(self) -> str:
        """Texto do painel parado: o próximo passo, conforme as entradas."""
        if any(not check.identified for check in self.formats.values()):
            return IDLE_FORMAT
        return IDLE_READY if self.ready() else IDLE_EMPTY

    def update_summary(self) -> None:
        state = self._host.state
        summary = self._host._summary
        if self._hint is not None:
            text = self._hint(state, self._input_files)
            if text:
                summary.value = text
                return
        if self.labels:
            parts = [
                f"{label}: {path.name}" if path is not None else f"{label}: —"
                for label, path in self._input_files.items()
            ]
            summary.value = " · ".join(parts)
        elif state.files:
            summary.value = (
                f"{len(state.files)} arquivo(s), {state.selected_count} aba(s)."
            )
        else:
            summary.value = "Nenhum arquivo selecionado."

    def file_input_controls(self) -> list[FileInput]:
        return (
            list(self._file_inputs.values()) if self._file_inputs else [self.file_input]
        )

    def check_formats(self) -> list[FormatCheck]:
        """Detecta o formato real de cada arquivo e o mostra na entrada."""
        checks = [check_format(path, self._accepted) for path in self._host.state.files]
        self.formats = {check.path: check for check in checks}
        for control in self.file_input_controls():
            control.set_formats(checks)
        return checks

    def _start_sheet_load(self) -> None:
        host = self._host
        if not host.state.files:
            self.sheet_loading = False
            host.sheet_selector.set_loading(False)
            host._refresh()
            return
        self.sheet_loading = True
        self._sheet_progress = (0, 0)
        host.sheet_selector.set_loading(True)
        host._run_button.disabled = True
        try:
            page = host.control.page
        except RuntimeError:
            page = None
        if page is None:
            names, failures = self._read_sheet_names(list(host.state.files))
            self._apply_sheet_names(names, failures)
            return
        # Leva o Executar desabilitado ao cliente já: sem isso o botão segue
        # habilitado na tela até o fim da leitura e o clique cai no aviso.
        host._refresh()
        page.run_task(self._load_sheet_names)

    async def _load_sheet_names(self) -> None:
        """Lê as abas um arquivo por vez, mostrando o andamento.

        O progresso é atualizado aqui, no loop da página, entre um arquivo e
        outro: a thread só lê. Se os arquivos mudarem no meio, a leitura nova
        é dona do aviso e esta sai sem tocar em nada, mesmo que a lista volte
        a ser igual: cada troca cria outra lista em ``state.files``.
        """
        state = self._host.state
        source = state.files
        files = list(source)
        names: dict[Path, list[str]] = {}
        failures: list[str] = []
        for index, path in enumerate(files, start=1):
            if state.files is not source or source != files:
                return
            self._show_sheet_progress(index, len(files))
            found, failed = await asyncio.to_thread(self._read_sheet_names, [path])
            names.update(found)
            failures.extend(failed)
        if state.files is not source or source != files:
            return
        self._apply_sheet_names(names, failures)

    def _show_sheet_progress(self, current: int, total: int) -> None:
        self._sheet_progress = (current, total)
        self._host.sheet_selector.set_progress(current, total)
        if self._showing_loading_notice():
            self._host.result.set_info(self.loading_status(), LOADING_DETAIL)

    def loading_status(self) -> str:
        return loading_text(*self._sheet_progress)

    def _showing_loading_notice(self) -> bool:
        """Diz se o painel mostra o aviso "Lendo as abas" de um clique precoce."""
        result = self._host.result
        return result.kind == "info" and str(result.status).startswith(
            LOADING_TEXT.removesuffix("...")
        )

    def _read_sheet_names(
        self,
        files: list[Path],
    ) -> tuple[dict[Path, list[str]], list[str]]:
        names: dict[Path, list[str]] = {}
        failures: list[str] = []
        for path in files:
            try:
                names[path] = list_sheets(path, self._accepted)
            except Exception as error:  # erro exibido no seletor
                failures.append(f"{path.name}: {error}")
        return names, failures

    def _apply_sheet_names(
        self,
        names: dict[Path, list[str]],
        failures: list[str],
    ) -> None:
        host = self._host
        host.state.set_sheet_names(
            names,
            all_sheets=self._default_all_sheets,
            first_only=self.first_sheet_only,
        )
        host.sheet_selector.set_failures(failures)
        self.sheet_loading = False
        self._sheet_progress = (0, 0)
        host.sheet_selector.set_loading(False)
        host._run_button.disabled = not self.ready()
        if self._showing_loading_notice():
            host.result.set_idle(self.idle_message())
        self._selection_changed(host.state.selected_sheets)

    def _selection_changed(self, _selection: dict[Path, set[str]]) -> None:
        if not self._host.state.files:
            return
        self.update_summary()
        self.refresh_options()
        self._host._refresh()

    def refresh_options(self) -> None:
        if self._host._options_refresh is not None:
            self._host._options_refresh()

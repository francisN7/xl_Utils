"""Anatomia comum das páginas: cabeçalho, entrada/opções, resultado e barra."""

import asyncio
import contextlib
import traceback
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Protocol

import flet as ft

from xl_utils.core.errors import InputError, WorkbookReadError
from xl_utils.core.io import list_sheets
from xl_utils.core.mime import (
    PDF_ACCEPTED,
    PDF_SUFFIX,
    SUPPORTED_SUFFIXES,
    FormatCheck,
    check_format,
    resolve_suffix,
)
from xl_utils.core.save import SaveError, SaveItem, save_chosen, save_to_output
from xl_utils.shared import drive_auth, drive_cache
from xl_utils.shared.accounts import Account
from xl_utils.shared.drive import FolderPermissionError
from xl_utils.shared.drive_store import FolderGrant
from xl_utils.shared.log import RunLog, build_diagnostics
from xl_utils.shared.progress import (
    CancelToken,
    NullReporter,
    ProgressEvent,
    ProgressReporter,
)
from xl_utils.ui import theme
from xl_utils.ui.components.file_input import FileInput
from xl_utils.ui.components.result_panel import ResultPanel
from xl_utils.ui.components.sheet_selector import (
    LOADING_TEXT,
    SheetSelector,
    loading_text,
)
from xl_utils.ui.drive import (
    DriveSaved,
    DriveSession,
    FolderPickAborted,
    PartialDriveSave,
)
from xl_utils.ui.state import ToolState

RunHandler = Callable[
    [ToolState, ResultPanel, ProgressReporter | NullReporter, CancelToken],
    None,
]

ReadyCheck = Callable[[ToolState, Mapping[str, Path | None]], bool]

Hint = Callable[[ToolState, Mapping[str, Path | None]], str | None]

IDLE_EMPTY = "Selecione um arquivo para começar."
IDLE_READY = "Pronto para executar."
IDLE_FORMAT = "Formato não identificado: troque o arquivo."
NO_RESULT = "A ferramenta terminou sem resultado"
LOADING_DETAIL = "Aguarde a lista de abas terminar de carregar."

SAVED_CHOSEN = "no destino escolhido"
SAVED_OUTPUT = "em output/"


PDF_SHEET = "PDF"
"""Pseudo-aba de um PDF no seletor: o texto de todas as páginas."""


class OverlayHost:
    """Área que cobre o conteúdo da página e hospeda um painel temporário."""

    def __init__(self) -> None:
        self._slot = ft.Container(expand=True)
        self.control = ft.Container(
            content=self._slot,
            visible=False,
            bgcolor=theme.BACKGROUND,
            expand=True,
            on_click=lambda _event: None,
        )

    def mount(self, content: ft.Control) -> None:
        """Deixa o painel na árvore para acompanhar a troca de tema."""
        self._slot.content = content

    def show(self) -> None:
        """Exibe o painel sobre o restante da página."""
        self.control.visible = True
        self._refresh()

    def hide(self) -> None:
        """Devolve a página ao estado normal."""
        self.control.visible = False
        self._refresh()

    def refresh(self) -> None:
        """Reenvia o painel ao cliente (o conteúdo mudou com ele visível)."""
        self._refresh()

    def _refresh(self) -> None:
        with contextlib.suppress(RuntimeError):
            self.control.update()


class OptionsPanel(Protocol):
    """Controle de opções que se reconstrói quando a entrada muda."""

    control: ft.Control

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
        accepts_pdf: bool = False,
    ) -> None:
        self.state = ToolState()
        # Só o Extrair CNJs lê PDF; nas outras o PDF fica "não identificado".
        self._accepted = PDF_ACCEPTED if accepts_pdf else SUPPORTED_SUFFIXES
        self._title = title
        self._run_handler = run_handler
        self._ready_check = ready
        self._hint = hint
        self._drive = drive
        self._default_all_sheets = default_all_sheets
        # Plugin que lê só a primeira aba: seleção fixa e chips ocultos.
        self._first_sheet_only = first_sheet_only
        self._input_labels = tuple(inputs or ())
        self._input_files: dict[str, Path | None] = {
            label: None for label in self._input_labels
        }
        self._file_inputs: dict[str, FileInput] = {}
        if self._input_labels:
            for label in self._input_labels:
                self._file_inputs[label] = FileInput(
                    lambda files, name=label: self._labeled_changed(name, files),
                    multiple=False,
                    drive=drive,
                    accepts_pdf=accepts_pdf,
                )
            self.file_input = next(iter(self._file_inputs.values()))
        else:
            self.file_input = FileInput(
                self._files_changed,
                multiple=multiple_files,
                drive=drive,
                accepts_pdf=accepts_pdf,
            )
        self.result = ResultPanel(
            on_save=self._save_clicked,
            on_save_output=self._save_output_clicked,
            on_save_drive=self._save_drive_clicked,
        )
        if drive is not None:
            drive.subscribe(self._drive_changed)
        self._formats: dict[Path, FormatCheck] = {}
        self._sheet_loading = False
        self._sheet_progress = (0, 0)
        self._busy = ""
        self._token: CancelToken | None = None
        self._save_picker = ft.FilePicker()
        self._save_picker_attached = False
        self.sheet_selector = SheetSelector(
            self.state,
            on_change=self._selection_changed,
            labels=self._slot_labels,
        )

        initial_summary = (
            " · ".join(f"{label}: —" for label in self._input_labels)
            if self._input_labels
            else "Nenhum arquivo selecionado."
        )
        self._summary = ft.Text(
            initial_summary,
            size=theme.FONT_SM,
            color=theme.MUTED,
            expand=True,
            max_lines=1,
            overflow=ft.TextOverflow.ELLIPSIS,
        )
        if self._hint is not None:
            self._update_summary()

        self._run_button = ft.FilledButton(
            "Executar",
            icon=ft.Icons.PLAY_ARROW,
            disabled=True,
            on_click=self._run,
        )
        self._cancel_button = ft.OutlinedButton(
            "Cancelar",
            icon=ft.Icons.CANCEL,
            visible=False,
            on_click=self._cancel_clicked,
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
                                    color=theme.MUTED,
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
                                color=theme.GREEN,
                            ),
                            bgcolor=theme.SUCCESS_BG,
                            border=ft.Border.all(1, theme.SUCCESS_BORDER),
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

        if self._input_labels:
            entrada_controls: list[ft.Control] = [
                ft.Column(
                    controls=[
                        ft.Text(
                            label,
                            size=theme.FONT_XS,
                            weight=ft.FontWeight.BOLD,
                            color=theme.CHIP_TEXT,
                        ),
                        self._file_inputs[label].control,
                    ],
                    spacing=6,
                )
                for label in self._input_labels
            ]
        else:
            entrada_controls = [self.file_input.control]
        if not self._first_sheet_only:
            entrada_controls += [
                ft.Divider(height=1, color=theme.BORDER),
                self.sheet_selector.control,
            ]
        if note:
            entrada_controls.append(
                ft.Text(
                    note,
                    size=theme.FONT_XS,
                    color=theme.MUTED,
                )
            )
        entrada = ft.Column(
            controls=entrada_controls,
            spacing=10,
        )

        self._overlay = OverlayHost()
        # Host próprio da prévia: o das opções já guarda o quadro do Mesclar.
        self._preview_overlay = OverlayHost()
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
                    ft.Divider(height=1, color=theme.BORDER),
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
            controls=[page, self._overlay.control, self._preview_overlay.control],
            fit=ft.StackFit.EXPAND,
            expand=True,
        )

    def _files_changed(self, files: list[Path]) -> None:
        self.state.select_files(files)
        self._inputs_changed()

    def _labeled_changed(self, label: str, files: list[Path]) -> None:
        """Guarda a planilha de uma entrada rotulada e atualiza o botão."""
        self._input_files[label] = files[-1] if files else None
        selected = [path for path in self._input_files.values() if path is not None]
        self.state.select_files(selected)
        self.state.inputs = {
            name: path for name, path in self._input_files.items() if path is not None
        }
        self._inputs_changed()

    def _inputs_changed(self) -> None:
        """Rotina única depois de trocar arquivo, simples ou rotulado."""
        self._check_formats()
        self.sheet_selector.set_failures([])
        self.sheet_selector.refresh()
        self._update_summary()
        self._run_button.disabled = not self._ready()
        self.result.set_idle(self._idle_message())
        self._refresh_options()
        self._update_drive_mode()
        self._refresh()
        self._start_sheet_load()

    def _slot_labels(self) -> dict[Path, str]:
        """Rótulo de cada arquivo de entrada nomeada, para os grupos de chips."""
        labels: dict[Path, str] = {}
        for label, path in self._input_files.items():
            if path is not None:
                labels[path] = f"{labels[path]} + {label}" if path in labels else label
        return labels

    def _ready(self) -> bool:
        """Diz se as entradas exigidas pelo fluxo atual estão prontas."""
        if not self._input_labels:
            return bool(self.state.files)
        if self._ready_check is not None:
            return self._ready_check(self.state, self._input_files)
        return all(
            self._input_files.get(label) is not None for label in self._input_labels
        )

    def _idle_message(self) -> str:
        """Texto do painel parado: o próximo passo, conforme as entradas."""
        if any(not check.identified for check in self._formats.values()):
            return IDLE_FORMAT
        return IDLE_READY if self._ready() else IDLE_EMPTY

    def _update_summary(self) -> None:
        if self._hint is not None:
            text = self._hint(self.state, self._input_files)
            if text:
                self._summary.value = text
                return
        if self._input_labels:
            parts = [
                f"{label}: {path.name}" if path is not None else f"{label}: —"
                for label, path in self._input_files.items()
            ]
            self._summary.value = " · ".join(parts)
        elif self.state.files:
            self._summary.value = (
                f"{len(self.state.files)} arquivo(s), "
                f"{self.state.selected_count} aba(s)."
            )
        else:
            self._summary.value = "Nenhum arquivo selecionado."

    def _file_input_controls(self) -> list[FileInput]:
        return (
            list(self._file_inputs.values()) if self._file_inputs else [self.file_input]
        )

    def _check_formats(self) -> list[FormatCheck]:
        """Detecta o formato real de cada arquivo e o mostra na entrada."""
        checks = [check_format(path, self._accepted) for path in self.state.files]
        self._formats = {check.path: check for check in checks}
        for control in self._file_input_controls():
            control.set_formats(checks)
        return checks

    def _start_sheet_load(self) -> None:
        if not self.state.files:
            self._sheet_loading = False
            self.sheet_selector.set_loading(False)
            return
        self._sheet_loading = True
        self._sheet_progress = (0, 0)
        self.sheet_selector.set_loading(True)
        self._run_button.disabled = True
        try:
            page = self.control.page
        except RuntimeError:
            page = None
        if page is None:
            names, failures = self._read_sheet_names(list(self.state.files))
            self._apply_sheet_names(names, failures)
            return
        # Leva o Executar desabilitado ao cliente já: sem isso o botão segue
        # habilitado na tela até o fim da leitura e o clique cai no aviso.
        self._refresh()
        page.run_task(self._load_sheet_names)

    async def _load_sheet_names(self) -> None:
        """Lê as abas um arquivo por vez, mostrando o andamento.

        O progresso é atualizado aqui, no loop da página, entre um arquivo e
        outro: a thread só lê. Se os arquivos mudarem no meio, a leitura nova
        é dona do aviso e esta sai sem tocar em nada.
        """
        files = list(self.state.files)
        names: dict[Path, list[str]] = {}
        failures: list[str] = []
        for index, path in enumerate(files, start=1):
            if list(self.state.files) != files:
                return
            self._show_sheet_progress(index, len(files))
            found, failed = await asyncio.to_thread(self._read_sheet_names, [path])
            names.update(found)
            failures.extend(failed)
        if list(self.state.files) != files:
            return
        self._apply_sheet_names(names, failures)

    def _show_sheet_progress(self, current: int, total: int) -> None:
        self._sheet_progress = (current, total)
        self.sheet_selector.set_progress(current, total)
        if self._showing_loading_notice():
            self.result.set_info(self._loading_status(), LOADING_DETAIL)

    def _loading_status(self) -> str:
        return loading_text(*self._sheet_progress)

    def _showing_loading_notice(self) -> bool:
        """Diz se o painel mostra o aviso "Lendo as abas" de um clique precoce."""
        return self.result.kind == "info" and str(self.result.status).startswith(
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
                if (
                    PDF_SUFFIX in self._accepted
                    and resolve_suffix(path, self._accepted) == PDF_SUFFIX
                ):
                    # PDF não tem abas: um chip só, ignorado pelo controller.
                    names[path] = [PDF_SHEET]
                    continue
                names[path] = list_sheets(path)
            except Exception as error:  # noqa: BLE001 - erro exibido no seletor
                failures.append(f"{path.name}: {error}")
        return names, failures

    def _apply_sheet_names(
        self,
        names: dict[Path, list[str]],
        failures: list[str],
    ) -> None:
        self.state.set_sheet_names(
            names,
            all_sheets=self._default_all_sheets,
            first_only=self._first_sheet_only,
        )
        self.sheet_selector.set_failures(failures)
        self._sheet_loading = False
        self._sheet_progress = (0, 0)
        self.sheet_selector.set_loading(False)
        self._run_button.disabled = not self._ready()
        if self._showing_loading_notice():
            self.result.set_idle(self._idle_message())
        self._selection_changed(self.state.selected_sheets)

    def _selection_changed(self, selection: dict[Path, set[str]]) -> None:
        if not self.state.files:
            return
        self._update_summary()
        self._refresh_options()
        self._refresh()

    def _refresh_options(self) -> None:
        if self._options_refresh is not None:
            self._options_refresh()

    @property
    def _running(self) -> bool:
        return self._busy == "run"

    def _run(self, _event=None) -> None:
        if self._busy:
            return
        if self._sheet_loading:
            self.result.set_info(self._loading_status(), LOADING_DETAIL)
            return
        checks = self._check_formats()
        blocked = [check for check in checks if not check.identified]
        if blocked:
            self._block_formats(blocked)
            return
        if self._run_handler is None:
            self.result.set_info(
                "Ferramenta em migração",
                "A lógica será conectada na sessão desta ferramenta.",
            )
            return
        self._start_run(checks)

    def _start_run(self, checks: list[FormatCheck]) -> None:
        """Começa a execução, seja logo após o formato, seja após confirmar."""
        self._update_summary()
        self._begin(checks)
        page = self._page()
        if page is None or not hasattr(page, "run_task"):
            self._execute_sync()
        else:
            page.run_task(self._execute_async)

    def _begin(self, checks: list[FormatCheck]) -> None:
        """Prepara o estado e o painel antes de entregar o trabalho à thread."""
        self._token = CancelToken()
        self.state.running = True
        self.state.message = ""
        self.state.error = None
        self.state.error_detail = None
        self.state.save_items.clear()
        log = RunLog()
        for check in checks:
            if check.diverges:
                log.warning(
                    f"{check.path.name}: conteúdo {check.detected} · "
                    f"nome {check.declared}; lido como {check.effective}"
                )
            else:
                log.info(f"{check.path.name}: lido como {check.effective}")
        log.info(f"Lendo {len(self.state.files)} arquivo(s)...")
        self.state.log = log
        self.result.set_log(log)
        self.result.set_running(f"Executando {len(self.state.files)} arquivo(s)...")
        self.result.start_progress(len(self.state.files))
        self._set_busy("run")

    def _cancel_clicked(self, _event=None) -> None:
        """Pede a parada cooperativa; o item em curso termina antes.

        Na escolha de pasta, o mesmo botão desiste da pasta (ADR 0018): o
        resultado volta a “pronto para salvar”, sem gravar na raiz.
        """
        if self._busy == "pick" and self._drive is not None:
            self._drive.cancel_pick()
            return
        if self._busy != "run" or self._token is None:
            return
        self._token.cancel()
        self._cancel_button.disabled = True
        self._summary.value = "Cancelando após o item atual..."
        self.result.set_cancelling()
        self._refresh()

    def _execute_sync(self) -> None:
        """Executa no próprio loop quando não há página (testes headless)."""
        reporter = ProgressReporter(self.result.apply_progress)
        try:
            self._execute(reporter)
        finally:
            self._show_final_log()
            self._finish()

    async def _execute_async(self) -> None:
        """Roda o handler em uma thread e consome os eventos no loop da página."""
        loop = asyncio.get_running_loop()
        events: asyncio.Queue[ProgressEvent] = asyncio.Queue()

        def emit(event: ProgressEvent) -> None:
            with contextlib.suppress(RuntimeError):
                loop.call_soon_threadsafe(events.put_nowait, event)

        def warn(message: str) -> None:
            if self.state.log is not None:
                self.state.log.warning(message)

        reporter = ProgressReporter(emit, on_error=warn)
        self.result.set_dispatcher(loop.call_soon_threadsafe)

        async def execute_and_finish() -> None:
            try:
                await asyncio.to_thread(self._execute, reporter)
            finally:
                reporter.finish()
                events.put_nowait(
                    ProgressEvent(
                        kind="finish",
                        total=reporter.total,
                        completed=reporter.completed,
                    )
                )

        worker = asyncio.create_task(execute_and_finish())
        try:
            while True:
                event = await events.get()
                self.result.apply_progress(event)
                if event.kind == "finish":
                    break
                # Deixa o loop processar a atualização enviada pelo painel antes
                # de consumir o próximo evento; sem isso, lotes rápidos acumulam
                # todos os eventos e a tela só muda no fim.
                await asyncio.sleep(0)
            await worker
        finally:
            self.result.set_dispatcher(None)
            # Log final só no loop e depois do ``finish``: na thread ele
            # corria com os eventos ao vivo ainda na fila (linhas repetidas).
            self._show_final_log()
            self._finish()

    def _execute(self, progress: ProgressReporter | NullReporter) -> None:
        """Chama o handler e registra o resultado da execução."""
        progress.start(len(self.state.files))
        log = self.state.log or RunLog()
        token = self._token or CancelToken()
        failure: BaseException | None = None
        try:
            self._run_handler(self.state, self.result, progress, token)
        except WorkbookReadError as error:
            failure = error
            self._fail(error, "Não foi possível ler a planilha")
        except InputError as error:
            failure = error
            self._fail(error, "Confira a seleção")
        except Exception as error:  # noqa: BLE001 - mostra qualquer falha na UI
            failure = error
            self._fail(error, "Falha inesperada", include_type=True)
        else:
            if self.result.kind == "running":
                self.result.set_error(
                    NO_RESULT,
                    "A execução acabou sem mostrar resultado nem erro.",
                )
                log.error(NO_RESULT)
            elif self.result.kind == "success":
                log.success(f"Concluído: {self.result.status}")
            elif self.result.kind == "ready":
                log.success("Pronto para salvar")
            elif self.result.kind == "info":
                log.warning(self.result.status)
        finally:
            self.state.log = log
            self.result.set_diagnostics(self._diagnostics(failure))

    def _show_final_log(self) -> None:
        if self.state.log is not None:
            self.result.set_log(self.state.log)

    def _finish(self) -> None:
        """Devolve o controle à janela depois da execução."""
        self.state.running = False
        self._update_summary()
        self._set_busy("")

    def _set_busy(self, reason: str) -> None:
        """Estado ocupado único: ``run``, ``save``, ``pick`` ou ``""`` (livre).

        Ocupado bloqueia Executar, a troca de arquivo e de abas. Executar e
        escolher pasta trocam Executar por Cancelar; gravar não se cancela.
        """
        self._busy = reason
        busy = bool(reason)
        cancellable = reason in ("run", "pick")
        self._run_button.visible = not cancellable
        self._run_button.disabled = busy or self._sheet_loading or not self._ready()
        self._cancel_button.visible = cancellable
        self._cancel_button.disabled = not cancellable
        for control in self._file_input_controls():
            control.set_busy(busy)
        self.sheet_selector.set_busy(busy)
        self._refresh()

    def _block_formats(self, failures: list[FormatCheck]) -> None:
        """Para a execução antes da leitura se nenhum formato for identificado."""
        detail = "; ".join(f"{check.path.name}: {check.reason}" for check in failures)
        log = RunLog().error(f"Formato não identificado: {detail}")
        self.state.running = False
        self.state.message = ""
        self.state.error = detail
        self.state.error_detail = None
        self.state.log = log
        self.result.set_error("Não foi possível identificar o formato", detail)
        self.result.set_log(log)
        self.result.set_diagnostics(self._diagnostics(None))

    def _fail(
        self,
        error: BaseException,
        title: str,
        *,
        include_type: bool = False,
    ) -> None:
        """Mostra o título amigável e mantém a mensagem original e o trace."""
        self.state.error = str(error)
        self.state.error_detail = traceback.format_exc()
        detail = f"{type(error).__name__}: {error}" if include_type else str(error)
        self.result.set_error(title, detail or type(error).__name__)
        if self.state.log is not None:
            self.state.log.error(f"{type(error).__name__}: {error}")

    def _save_clicked(self, _event=None) -> None:
        """Abre o seletor nativo: arquivo para uma saída, pasta para várias."""
        items = list(self.state.save_items)
        if not items:
            return
        page = self._attach_save_picker()
        if page is None:
            self._save_failed(
                SaveError("A janela ainda não está pronta para abrir o seletor.")
            )
            return
        page.run_task(self._pick_and_save, items)

    async def _pick_and_save(self, items: list[SaveItem]) -> None:
        if self._busy:
            return
        self._set_busy("save")
        try:
            await self._pick_and_write(items)
        finally:
            self._set_busy("")

    async def _pick_and_write(self, items: list[SaveItem]) -> None:
        try:
            if len(items) == 1:
                destination = await self._save_picker.save_file(
                    dialog_title="Salvar planilha",
                    file_name=items[0].suggested_name,
                    file_type=ft.FilePickerFileType.CUSTOM,
                    allowed_extensions=["xlsx"],
                )
            else:
                destination = await self._save_picker.get_directory_path(
                    dialog_title="Selecione a pasta de destino",
                )
        except Exception as error:  # noqa: BLE001 - mantém a prévia utilizável
            self._save_failed(SaveError(f"Não foi possível abrir o seletor: {error}"))
            return
        if not destination:
            return
        chosen = Path(destination)
        await self._write(lambda: save_chosen(items, chosen), SAVED_CHOSEN)

    def _save_output_clicked(self, _event=None) -> None:
        """Grava na pasta ``output/`` da origem sem abrir diálogo."""
        items = list(self.state.save_items)
        if not items:
            return
        if any(drive_cache.is_cached(path) for path in self.state.files):
            self._save_failed(
                SaveError(
                    "Esta planilha veio do Drive. Use “Salvar” e escolha o "
                    "destino — ela não tem pasta local de origem."
                )
            )
            return
        page = self._page()
        if page is None:
            self._save_failed(SaveError("A janela ainda não está pronta para gravar."))
            return
        page.run_task(self._write, lambda: save_to_output(items), SAVED_OUTPUT)

    def _drive_changed(self) -> None:
        """Reavalia o botão do Drive quando contas entram ou saem."""
        self._update_drive_mode()
        self._refresh()

    def _update_drive_mode(self) -> None:
        """Mostra “Salvar no Drive” só quando a entrada veio do Drive.

        O botão grava na conta de origem; sem ela, fica desabilitado e o
        tooltip diz por quê.
        """
        has_origin = any(drive_cache.is_cached(path) for path in self.state.files)
        account = None
        hint = None
        if has_origin and self._drive is not None:
            origins = drive_cache.origins(self.state.files)
            account = self._drive.account_for(origins)
            hint = (
                f"Grava no Drive de {account.email}"
                if account is not None
                else _missing_origin_account(origins)
            )
        self.result.set_drive_mode(has_origin, account is not None, hint)

    def _save_drive_clicked(self, _event=None) -> None:
        """Leva o resultado para a pasta do Drive, pedindo a pasta se preciso."""
        items = list(self.state.save_items)
        if not items or self._drive is None:
            return
        page = self._page()
        if page is None:
            self._save_failed(
                SaveError("A janela ainda não está pronta para gravar no Drive.")
            )
            return
        origins = drive_cache.origins(self.state.files)
        account = self._drive.account_for(origins)
        if account is None:
            self._save_failed(SaveError(_missing_origin_account(origins)))
            return
        folders = drive_cache.parents(self.state.files)
        if not folders:
            page.run_task(self._drive_upload, account, items, None, True)
            return
        if len(folders) > 1:
            self._ask_drive_folder(page, account, items, "")
            return
        grant = self._drive.folder_grant(account, folders[0])
        if grant is None:
            self._ask_drive_folder(page, account, items, folders[0])
            return
        page.run_task(self._drive_upload, account, items, grant, False)

    def _ask_drive_folder(
        self,
        page: ft.Page,
        account: Account,
        items: list[SaveItem],
        folder_id: str,
    ) -> None:
        """Explica a concessão de pasta e oferece a raiz como saída."""
        know_folder = bool(folder_id)
        title = (
            "Autorizar a pasta no Drive" if know_folder else "Escolher a pasta no Drive"
        )
        content = (
            "O Google só permite gravar na pasta do arquivo original depois "
            "que você a escolhe uma vez no seletor do Drive. Escolha a pasta "
            "de origem para liberar a gravação."
            if know_folder
            else "As planilhas vieram de pastas diferentes. Escolha uma pasta "
            "de destino no Drive; a escolha fica lembrada para as próximas "
            "gravações."
        )
        content = f"{content} Use a conta {account.email}."

        def to_root(_event=None) -> None:
            page.pop_dialog()
            note = (
                "A pasta de origem não foi autorizada; o resultado foi para a "
                "raiz do Meu Drive."
                if know_folder
                else "A pasta não foi escolhida; o resultado foi para a raiz "
                "do Meu Drive."
            )
            page.run_task(self._drive_upload, account, items, None, True, note)

        def choose(_event=None) -> None:
            page.pop_dialog()
            page.run_task(self._drive_pick_folder, account, items)

        page.show_dialog(
            ft.AlertDialog(
                modal=True,
                title=ft.Text(title),
                content=ft.Text(content),
                actions=[
                    ft.TextButton("Salvar na raiz", on_click=to_root),
                    ft.FilledButton(
                        "Autorizar pasta" if know_folder else "Escolher pasta",
                        on_click=choose,
                    ),
                ],
                actions_alignment=ft.MainAxisAlignment.END,
            )
        )

    async def _drive_pick_folder(
        self,
        account: Account,
        items: list[SaveItem],
    ) -> None:
        """Abre o seletor de pasta e tenta gravar de novo com a concessão."""
        if self._drive is None or self._busy:
            return
        self.result.set_saving("Escolha a pasta no navegador que abriu...")
        self._set_busy("pick")
        try:
            grant = await self._drive.authorize_folder(account)
        except FolderPickAborted:
            self._pick_aborted()
            return
        except drive_auth.DriveError as error:
            self._save_failed(error)
            return
        except Exception as error:  # noqa: BLE001 - falha de autorização
            self._save_failed(SaveError(f"Falha ao autorizar a pasta: {error}"))
            return
        finally:
            self._set_busy("")
        if grant is None:
            await self._drive_upload(
                account,
                items,
                None,
                True,
                "A pasta não foi autorizada; o resultado foi para a raiz do Meu Drive.",
            )
            return
        await self._drive_upload(account, items, grant, True)

    def _pick_aborted(self) -> None:
        """Cancelar da barra na escolha de pasta: nada gravado, volta a salvar."""
        log = self.state.log or RunLog()
        log.warning("Escolha da pasta no Drive cancelada; nada foi gravado.")
        self.state.log = log
        self.result.back_to_ready()
        self.result.set_log(log)
        self._refresh()

    async def _drive_upload(
        self,
        account: Account,
        items: list[SaveItem],
        folder: FolderGrant | None,
        retry: bool,
        note: str = "",
    ) -> None:
        """Grava os itens no Drive, fora da UI thread."""
        if self._drive is None or self._busy:
            return
        self.result.set_saving("Salvando no Drive...")
        self._set_busy("save")
        try:
            saved = await self._drive.save_to_drive(account, items, folder)
        except FolderPermissionError as error:
            if retry:
                self._save_failed(error)
                return
            if folder is not None:
                self._drive.forget_folder(account, folder.folder_id)
            page = self._page()
            if page is None:
                self._save_failed(error)
                return
            self._ask_drive_folder(
                page,
                account,
                items,
                folder.folder_id if folder else "",
            )
            return
        except PartialDriveSave as error:
            self._drive_partial(error)
            return
        except (drive_auth.DriveError, SaveError) as error:
            self._save_failed(error)
            return
        except Exception as error:  # noqa: BLE001 - falha de gravação
            self._save_failed(SaveError(f"Falha ao salvar no Drive: {error}"))
            return
        finally:
            self._set_busy("")
        self._drive_saved(saved, account, note)

    def _drive_partial(self, error: PartialDriveSave) -> None:
        """Gravação parada no meio: diz o que já está no Drive antes do erro."""
        log = self.state.log or RunLog()
        for item in error.saved:
            log.success(f"Salvo no Drive: {item.name}")
        self.state.log = log
        self._save_failed(error)
        names = ", ".join(item.name for item in error.saved)
        self.result.set_save_error(
            "Salvo em parte no Drive",
            f"Já no Drive: {names}. {error} Salvar de novo grava todos outra vez.",
        )

    def _drive_saved(
        self,
        saved: Sequence[DriveSaved],
        account: Account,
        note: str = "",
    ) -> None:
        """Atualiza o painel e o log depois de gravar no Drive."""
        if not saved:
            self._save_failed(
                SaveError("O Google não confirmou nenhum arquivo gravado.")
            )
            return
        log = self.state.log or RunLog()
        for item in saved:
            log.success(f"Salvo no Drive: {item.name}")
        if note:
            log.warning(note)
        self.state.log = log
        self.result.set_drive_success(
            saved,
            self.state.result or {},
            account.email,
            note,
        )
        self.result.set_log(log)
        self.result.set_diagnostics(self._diagnostics(None))
        self._refresh()

    async def _write(
        self,
        work: Callable[[], list[Path] | None],
        place: str,
    ) -> None:
        """Grava fora da UI thread; ``place`` diz onde, para o detalhe do painel."""
        nested = self._busy == "save"
        if self._busy and not nested:
            return
        self.result.set_saving()
        self._set_busy("save")
        try:
            paths = await asyncio.to_thread(work)
        except SaveError as error:
            self._save_failed(error)
            return
        except Exception as error:  # noqa: BLE001 - falha de escrita tipada aqui
            self._save_failed(SaveError(f"Falha ao salvar: {error}"))
            return
        finally:
            if not nested:
                self._set_busy("")
        if paths:
            self._saved(paths, place)

    def _saved(self, paths: list[Path], place: str) -> None:
        log = self.state.log or RunLog()
        for path in paths:
            log.success(f"Salvo: {path}")
        self.state.log = log
        detail = (
            f"{len(paths)} arquivo(s) gravado(s) {place}."
            if len(paths) > 1
            else f"Arquivo gravado {place}."
        )
        self.result.set_success(
            paths[0],
            self.state.result or {},
            "Salvo com sucesso",
            detail,
        )
        self.result.set_log(log)
        self.result.set_diagnostics(self._diagnostics(None))
        self._refresh()

    def _save_failed(self, error: BaseException) -> None:
        """Mantém a prévia e as ações de salvar quando a escrita falha."""
        self.state.error = str(error)
        trace = traceback.format_exc()
        self.state.error_detail = (
            trace if trace and not trace.startswith("NoneType") else None
        )
        log = self.state.log or RunLog()
        log.error(f"{type(error).__name__}: {error}")
        self.state.log = log
        self.result.set_save_error("Não foi possível salvar", str(error))
        self.result.set_log(log)
        self.result.set_diagnostics(self._diagnostics(error))
        self._refresh()

    def _attach_save_picker(self) -> ft.Page | None:
        page = self._page()
        if page is None:
            return None
        if not self._save_picker_attached:
            page.services.append(self._save_picker)
            self._save_picker_attached = True
        return page

    def _page(self) -> ft.Page | None:
        try:
            return self.control.page
        except RuntimeError:
            return None

    def _diagnostics(self, error: BaseException | None) -> str:
        return build_diagnostics(
            tool=self._title,
            files=self.state.files,
            sheets=self.state.selected_sheets,
            formats=self._formats,
            options=self.state.diagnostic_options(),
            message=self.state.message,
            error=error,
            traceback_text=self.state.error_detail,
        )

    def refresh(self) -> None:
        """Reavalia o resumo e o botão depois de mudar uma opção."""
        self._update_summary()
        self._run_button.disabled = (
            bool(self._busy) or self._sheet_loading or not self._ready()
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
                    color=theme.CHIP_TEXT,
                ),
                content,
            ],
            spacing=10,
            expand=True,
        ),
        padding=16,
        bgcolor=theme.SURFACE,
        border=ft.Border.all(1, theme.BORDER),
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


def _missing_origin_account(origins: Sequence[drive_cache.DriveOrigin]) -> str:
    """Explica por que não dá para salvar: a conta que abriu o arquivo saiu."""
    email = next((item.account for item in origins if item.account), "")
    if email:
        return f"Entre de novo com {email} para salvar no Drive."
    return "Abra o arquivo de novo pelo Drive para salvar lá."

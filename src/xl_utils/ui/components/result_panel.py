"""Cartão de resultado: status, ações de salvar, caminho de saída, log e prévia."""

import contextlib
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import TYPE_CHECKING, Final, Literal

import flet as ft
import pandas as pd

from xl_utils.shared.log import LogEvent, RunLog
from xl_utils.shared.progress import ProgressEvent
from xl_utils.ui import theme
from xl_utils.ui.components.overlay_host import OverlayHost
from xl_utils.ui.components.preview_table import Dispatcher, PreviewTable
from xl_utils.ui.components.result_actions import SaveActions
from xl_utils.ui.components.result_log import LogSection
from xl_utils.ui.components.result_stats import Stat, StatsRow
from xl_utils.ui.components.result_status import StatusHeader

if TYPE_CHECKING:
    from xl_utils.shared.drive_service import DriveSaved

# “Salvando” usa ``running`` e falha de gravação usa ``ready``: quem lê o
# estado (fim da execução, aviso de abas) trata os dois como os originais.
PanelKind = Literal["idle", "info", "running", "ready", "success", "cancelled", "error"]
Frames = dict[str, pd.DataFrame] | None


class _Keep:
    """Marca “não mexer na prévia” no ``_apply_state``."""


KEEP: Final = _Keep()


class ResultPanel:
    """Estado visual do resultado de uma ferramenta."""

    def __init__(
        self,
        *,
        on_save: Callable[[], None] | None = None,
        on_save_output: Callable[[], None] | None = None,
        on_save_drive: Callable[[], None] | None = None,
        on_retry: Callable[[], None] | None = None,
    ) -> None:
        self._kind: PanelKind = "idle"
        self._ready_text = ("Pronto para salvar", "")
        self._ready_stats: Sequence[Stat] = ()
        self._dispatch: Dispatcher | None = None
        # Quem cobre o painel (tela de plugin) recebe o mesmo andamento.
        self.on_progress: Callable[[ProgressEvent], None] | None = None
        # Chamado no loop antes de cada redesenho (etiqueta do cabeçalho).
        self.on_update: Callable[[], None] | None = None
        self.save_failed = False
        self.preview = PreviewTable()
        self.log = LogSection(
            page=lambda: self._page(),
            refresh=lambda: self._refresh(),
        )

        self.header = StatusHeader()
        self.stats = StatsRow()
        self.actions = SaveActions(
            on_retry=on_retry,
            on_save=on_save,
            on_save_output=on_save_output,
            on_save_drive=on_save_drive,
        )
        self.control = ft.Column(
            controls=[
                self.header.status_row,
                self.header.progress,
                self.stats.control,
                self.actions.path,
                self.actions.save_row,
                self.actions.links_row,
                self.log.control,
                ft.Divider(height=1, color=theme.palette.BORDER),
                self.preview.control,
            ],
            spacing=10,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )

    @property
    def kind(self) -> PanelKind:
        """Devolve o estado: idle, info, running, ready, success, cancelled ou error."""
        return self._kind

    @property
    def status(self) -> str:
        """Devolve a linha de status exibida agora."""
        return self.header.status

    @property
    def detail(self) -> str:
        """Devolve a linha de detalhe exibida abaixo do status."""
        return self.header.detail

    @property
    def diagnostics(self) -> str:
        """Devolve o texto guardado para “Copiar diagnóstico”."""
        return self.log.diagnostics

    def set_dispatcher(self, dispatch: Dispatcher | None) -> None:
        """Agenda as atualizações no loop da página, fora da thread de trabalho."""
        self._dispatch = dispatch
        self.preview.set_dispatcher(dispatch)

    def set_overlay(self, overlay: OverlayHost) -> None:
        """Liga a tela cheia da prévia à área que cobre a página."""
        self.preview.set_overlay(overlay)

    def start_progress(self, total: int) -> None:
        """Mostra a barra indeterminada antes do primeiro arquivo."""
        self.header.start_progress(total)
        self._refresh()

    def apply_progress(self, event: ProgressEvent) -> None:
        """Atualiza barra, texto e log sempre no loop da página."""
        if self.on_progress is not None:
            self.on_progress(event)
        running = self._kind == "running"
        if event.kind == "log":
            self.log.append(event.text)
        elif event.kind == "stage":
            self.header.show_stage(event.text, running)
            self.log.append(LogEvent("info", event.text).to_line())
        else:
            self.header.apply_progress(event, running)
        self._update_now()

    def _apply_state(
        self,
        kind: PanelKind,
        icon: ft.IconData,
        color: str,
        message: str,
        detail: str = "",
        *,
        save: bool = False,
        frames: Frames | _Keep = KEEP,
        keep_progress: bool = False,
        stats: Sequence[Stat] = (),
    ) -> None:
        """Caminho único dos ``set_*``: troca o estado e limpa a execução anterior.

        Caminho, “Abrir pasta” e link do Drive sempre começam escondidos; cada
        ``set_*`` mostra depois só o que é seu. ``save`` mostra as ações de
        salvar, ``frames`` troca a prévia (``KEEP`` a mantém) e
        ``keep_progress`` deixa a barra visível (só durante a execução).
        """
        self._kind = kind
        self.save_failed = False
        self.header.show(icon, color, message, detail)
        self.actions.clear(save=save)
        self.stats.show(stats)
        if not keep_progress:
            self.header.hide_progress()
        if not isinstance(frames, _Keep):
            self.preview.set_frames(frames)

    def set_idle(self, message: str = "Selecione um arquivo para começar.") -> None:
        self._apply_state(
            "idle", ft.Icons.INFO_OUTLINE, theme.palette.MUTED, message, frames=None
        )
        self.log.set_diagnostics("")
        self.set_log([])
        self._refresh()

    def set_info(self, message: str, detail: str = "") -> None:
        self._apply_state(
            "info", ft.Icons.INFO_OUTLINE, theme.palette.CYAN, message, detail
        )
        self._refresh()

    def set_running(self, message: str = "Executando...") -> None:
        self._apply_state(
            "running",
            ft.Icons.HOURGLASS_EMPTY,
            theme.palette.YELLOW,
            message,
            keep_progress=True,
        )
        self._refresh()

    def set_cancelling(self) -> None:
        """Avisa que a parada só acontece quando o item atual terminar."""
        self.header.set_detail("Cancelando após o item atual...")
        self._refresh()

    def set_ready(
        self,
        frames: dict[str, pd.DataFrame],
        message: str,
        detail: str = "",
        *,
        stats: Sequence[Stat] = (),
    ) -> None:
        """Mostra a prévia e as ações de salvar, antes de existir arquivo.

        ``stats`` são números em destaque, mostrados só enquanto dá para salvar.
        """
        self._ready_text = (message, detail)
        self._ready_stats = stats
        self._show_ready(frames)
        self._refresh()

    def back_to_ready(self) -> None:
        """Volta a “pronto para salvar” sem refazer a prévia (pasta cancelada)."""
        self._show_ready()
        self._refresh()

    def _show_ready(self, frames: Frames | _Keep = KEEP) -> None:
        message, detail = self._ready_text
        self._apply_state(
            "ready",
            ft.Icons.SAVE,
            theme.palette.PURPLE,
            message,
            detail,
            save=True,
            frames=frames,
            stats=self._ready_stats,
        )

    def set_drive_mode(
        self,
        enabled: bool,
        available: bool = True,
        hint: str | None = None,
    ) -> None:
        """Troca “Salvar em output/” por “Salvar no Drive” para origens do Drive.

        ``available`` diz se a conta de origem está conectada; sem ela o botão
        do Drive fica visível, mas desabilitado, em vez de voltar ao atalho de
        ``output/``. ``hint`` vira o tooltip (conta de destino ou o motivo).
        """
        self.actions.set_drive_mode(enabled, available, hint)
        self._refresh()

    def set_saving(self, message: str = "Salvando...") -> None:
        self._apply_state(
            "running", ft.Icons.HOURGLASS_EMPTY, theme.palette.YELLOW, message
        )
        self._refresh()

    def set_success(
        self,
        output_path: Path,
        frames: dict[str, pd.DataFrame],
        message: str,
        detail: str = "",
    ) -> None:
        self._apply_state(
            "success",
            ft.Icons.CHECK_CIRCLE,
            theme.palette.GREEN,
            message,
            detail,
            frames=frames,
        )
        self.actions.show_local(Path(output_path))
        self._refresh()

    def set_drive_success(
        self,
        saved: Sequence[DriveSaved],
        frames: dict[str, pd.DataFrame],
        account: str = "",
        note: str = "",
    ) -> None:
        """Mostra os arquivos recém-gravados no Drive, com link para abrir."""
        folder = saved[0].folder_name if saved else "Meu Drive"
        if len(saved) == 1:
            status = "Salvo no Drive"
            parts = [folder, saved[0].name]
            path = f"{folder}/{saved[0].name}"
            link = saved[0].web_link
        else:
            status = f"{len(saved)} arquivos salvos no Drive"
            parts = [folder, f"{len(saved)} arquivos"]
            path = folder
            link = ""
        if account:
            parts.append(account)
        if note:
            parts.append(note)
        self._apply_state(
            "success",
            ft.Icons.CLOUD_DONE,
            theme.palette.GREEN,
            status,
            " · ".join(parts),
            frames=frames,
        )
        self.actions.show_drive(path, link)
        self._refresh()

    def set_save_error(self, message: str, detail: str = "") -> None:
        """Relata falha de escrita mantendo a prévia e as ações de salvar."""
        self._apply_state(
            "ready",
            ft.Icons.ERROR_OUTLINE,
            theme.palette.RED,
            message,
            detail,
            save=True,
            stats=self._ready_stats,
        )
        self.save_failed = True
        self._refresh()

    def set_cancelled(
        self,
        frames: dict[str, pd.DataFrame] | None = None,
        message: str = "Execução cancelada",
        detail: str = "",
    ) -> None:
        """Mostra o que já foi calculado, sem liberar a gravação incompleta."""
        self._apply_state(
            "cancelled",
            ft.Icons.CANCEL,
            theme.palette.YELLOW,
            message,
            detail,
            frames=frames,
        )
        self._refresh()

    def set_error(
        self,
        message: str,
        detail: str = "",
        *,
        keep_preview: bool = False,
        retry: bool = False,
    ) -> None:
        self._apply_state(
            "error",
            ft.Icons.ERROR_OUTLINE,
            theme.palette.RED,
            message,
            detail,
            frames=KEEP if keep_preview else None,
        )
        if retry:
            self.actions.show_retry()
        self._refresh()

    @property
    def log_text(self) -> str:
        """Devolve o log inteiro, inclusive as linhas fora da tela."""
        return self.log.text

    def set_log(self, log: RunLog | Sequence[str]) -> None:
        self.log.set_lines(log)
        self._refresh()

    def set_diagnostics(self, text: str) -> None:
        """Guarda o texto usado por “Copiar diagnóstico”."""
        self.log.set_diagnostics(text)

    def append_log(self, line: str) -> None:
        self.log.append(line)
        self._refresh()

    def _page(self) -> ft.Page | None:
        try:
            return self.control.page
        except RuntimeError:
            return None

    def _refresh(self) -> None:
        if self._dispatch is not None:
            self._dispatch(self._update_now)
            return
        self._update_now()

    def _update_now(self) -> None:
        if self.on_update is not None:
            self.on_update()
        with contextlib.suppress(RuntimeError):
            self.control.update()

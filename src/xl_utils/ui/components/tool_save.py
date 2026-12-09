"""Gravação local do resultado: seletor nativo ou a pasta output/ da origem."""

import asyncio
import traceback
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING

import flet as ft

from xl_utils.core.save import SaveError, SaveItem, save_chosen, save_to_output
from xl_utils.shared import drive_cache
from xl_utils.shared.log import RunLog

if TYPE_CHECKING:
    from xl_utils.ui.components.tool_layout import ToolLayout

SAVED_CHOSEN = "no destino escolhido"
SAVED_OUTPUT = "em output/"


class SaveController:
    """Salvar e Salvar em output/: grava fora da UI thread, só após a escolha."""

    def __init__(self, host: ToolLayout) -> None:
        self._host = host
        self._save_picker = ft.FilePicker()
        self._save_picker_attached = False

    def _save_clicked(self, _event=None) -> None:
        """Abre o seletor nativo: arquivo para uma saída, pasta para várias."""
        items = list(self._host.state.save_items)
        if not items:
            return
        page = self._attach_save_picker()
        if page is None:
            self.save_failed(
                SaveError("A janela ainda não está pronta para abrir o seletor.")
            )
            return
        page.run_task(self._pick_and_save, items)

    async def _pick_and_save(self, items: list[SaveItem]) -> None:
        if self._host.busy.reason:
            return
        self._host.busy.set("save")
        try:
            await self._pick_and_write(items)
        finally:
            self._host.busy.set("")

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
            self.save_failed(SaveError(f"Não foi possível abrir o seletor: {error}"))
            return
        if not destination:
            return
        chosen = Path(destination)
        await self._write(lambda: save_chosen(items, chosen), SAVED_CHOSEN)

    def _save_output_clicked(self, _event=None) -> None:
        """Grava na pasta ``output/`` da origem sem abrir diálogo."""
        items = list(self._host.state.save_items)
        if not items:
            return
        if any(drive_cache.is_cached(path) for path in self._host.state.files):
            self.save_failed(
                SaveError(
                    "Esta planilha veio do Drive. Use “Salvar” e escolha o "
                    "destino — ela não tem pasta local de origem."
                )
            )
            return
        page = self._host._page()
        if page is None:
            self.save_failed(SaveError("A janela ainda não está pronta para gravar."))
            return
        page.run_task(self._write, lambda: save_to_output(items), SAVED_OUTPUT)

    async def _write(
        self,
        work: Callable[[], list[Path] | None],
        place: str,
    ) -> None:
        """Grava fora da UI thread; ``place`` diz onde, para o detalhe do painel."""
        nested = self._host.busy.reason == "save"
        if self._host.busy.reason and not nested:
            return
        self._host.result.set_saving()
        self._host.busy.set("save")
        try:
            paths = await asyncio.to_thread(work)
        except SaveError as error:
            self.save_failed(error)
            return
        except Exception as error:  # noqa: BLE001 - falha de escrita tipada aqui
            self.save_failed(SaveError(f"Falha ao salvar: {error}"))
            return
        finally:
            if not nested:
                self._host.busy.set("")
        if paths:
            self._saved(paths, place)

    def _saved(self, paths: list[Path], place: str) -> None:
        log = self._host.state.log or RunLog()
        for path in paths:
            log.success(f"Salvo: {path}")
        detail = (
            f"{len(paths)} arquivo(s) gravado(s) {place}."
            if len(paths) > 1
            else f"Arquivo gravado {place}."
        )
        self._host.result.set_success(
            paths[0],
            self._host.state.result or {},
            "Salvo com sucesso",
            detail,
        )
        self._host.busy.record(log)
        self._host._refresh()

    def save_failed(self, error: BaseException) -> None:
        """Mantém a prévia e as ações de salvar quando a escrita falha."""
        self._host.state.error = str(error)
        trace = traceback.format_exc()
        self._host.state.error_detail = (
            trace if trace and not trace.startswith("NoneType") else None
        )
        log = self._host.state.log or RunLog()
        log.error(f"{type(error).__name__}: {error}")
        self._host.result.set_save_error("Não foi possível salvar", str(error))
        self._host.busy.record(log, error=error)
        self._host._refresh()

    def _attach_save_picker(self) -> ft.Page | None:
        page = self._host._page()
        if page is None:
            return None
        if not self._save_picker_attached:
            page.services.append(self._save_picker)
            self._save_picker_attached = True
        return page

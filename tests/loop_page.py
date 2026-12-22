"""Página de mentira com um loop real noutra thread, para telas de plugin."""

from __future__ import annotations

import asyncio
import threading
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager

import flet as ft


class LoopPage:
    width = 1200.0

    def __init__(self, loop: asyncio.AbstractEventLoop) -> None:
        self.loop = loop
        self.dialogs: list[ft.AlertDialog] = []

    def run_task(self, handler: Callable, *args: object) -> None:
        asyncio.run_coroutine_threadsafe(handler(*args), self.loop)

    def show_dialog(self, dialog: ft.AlertDialog) -> None:
        self.dialogs.append(dialog)

    def pop_dialog(self) -> None:
        self.dialogs.pop()


@contextmanager
def loop_page() -> Iterator[LoopPage]:
    loop = asyncio.new_event_loop()
    thread = threading.Thread(target=loop.run_forever, daemon=True)
    thread.start()
    try:
        yield LoopPage(loop)
    finally:
        loop.call_soon_threadsafe(loop.stop)
        thread.join(2)
        loop.close()


def on_loop(page: LoopPage, action: Callable[[], object]) -> None:
    async def run() -> None:
        action()

    asyncio.run_coroutine_threadsafe(run(), page.loop).result(2)


def wait_for(ready: Callable[[], object]) -> None:
    limit = time.monotonic() + 2
    while not ready():
        assert time.monotonic() < limit, "a tela não chegou"
        time.sleep(0.005)

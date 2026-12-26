"""Exceção em controle de plugin, com uma ``Session`` de verdade do Flet.

O ``_trigger_event`` é interno do Flet: estes testes são o alarme de uma
atualização que o mude.
"""

from __future__ import annotations

import asyncio
import functools
import logging
from collections.abc import Callable, Coroutine

import flet as ft
import msgpack
import pytest
from flet.controls.base_control import BaseControl
from flet.messaging.connection import Connection
from flet.messaging.protocol import configure_encode_object_for_msgpack
from flet.messaging.session import Session
from flet.pubsub.pubsub_hub import PubSubHub

from xl_utils.shared.plugins.loader import package_name
from xl_utils.ui import plugin_events

SECRET = "CELULA-SENTINELA"
PACKAGE = package_name("teste")


def _pack(value: object) -> None:
    """Serializa como o servidor: sem isto nada é montado."""
    msgpack.packb(value, default=configure_encode_object_for_msgpack(BaseControl))


class FakeConnection(Connection):
    def __init__(self) -> None:
        super().__init__()
        self.actions: list[str] = []
        self.loop = asyncio.get_running_loop()
        self.pubsubhub = PubSubHub(self.loop)

    def send_message(self, message: object) -> None:
        action = message.action  # pyright: ignore[reportAttributeAccessIssue]
        _pack([action, message.body])  # pyright: ignore[reportAttributeAccessIssue]
        self.actions.append(str(action))


class App:
    """Uma aba: sessão, página e uma raiz marcada como do plugin."""

    def __init__(self) -> None:
        self.connection = FakeConnection()
        self.session = Session(self.connection)
        _pack(self.session.get_page_patch())
        self.page = self.session.page
        self.caught: list[str] = []
        self.root = ft.Column()
        plugin_events.mark(self.root, self.caught.append)
        self.page.add(ft.Column([self.root]))

    def add(self, control: ft.Control) -> None:
        self.root.controls.append(control)
        self.root.update()

    async def fire(
        self, control: ft.Control, event: str = "click", data: object = None
    ) -> None:
        await self.session.dispatch_event(control._i, event, data)

    @property
    def crashed(self) -> bool:
        return any("CRASH" in action for action in self.connection.actions)


def run(scenario: Callable[[], Coroutine[object, object, None]]) -> None:
    plugin_events.install()
    plugin_events.install()
    asyncio.run(scenario())


def boom(_event: object = None) -> None:
    raise KeyError(SECRET)


async def boom_async(_event: object) -> None:
    raise KeyError(SECRET)


def boom_generator(_event: object):
    yield
    raise KeyError(SECRET)


def invalid_value(event: ft.Event[ft.Button]) -> None:
    event.control.opacity = 7


def from_plugin(handler: Callable) -> Callable:
    """O mesmo manipulador, como se o plugin o tivesse escrito."""

    def copy(event: object) -> None:
        handler(event)

    copy.__module__ = f"{PACKAGE}.tela"
    return copy


@pytest.mark.parametrize(
    "control",
    [
        lambda: ft.Button("x", on_click=boom),
        lambda: ft.Button("x", on_click=boom_async),
        lambda: ft.Button("x", on_click=boom_generator),
        lambda: ft.Button("x", on_click=invalid_value),
        lambda: ft.TextField(on_change=boom),
        lambda: ft.PopupMenuItem("x", on_click=boom),
    ],
    ids=["clique", "async", "gerador", "valor_invalido", "change", "menu"],
)
def test_failure_is_contained(
    control: Callable[[], ft.Control], caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)

    async def scenario() -> None:
        app = App()
        target = control()
        if isinstance(target, ft.PopupMenuItem):
            app.add(ft.PopupMenuButton(items=[target]))
        else:
            app.add(ft.Row([ft.Container(target)]))  # criado após a marca
        event = "change" if isinstance(target, ft.TextField) else "click"

        await app.fire(target, event, "a" if event == "change" else None)

        assert len(app.caught) == 1 and not app.crashed

    run(scenario)
    assert SECRET not in caplog.text


def test_app_failure_still_reaches_flet() -> None:
    async def scenario() -> None:
        app = App()
        outside = ft.Button("x", on_click=boom)
        app.page.add(outside)
        inside = ft.Button("y", on_click=boom)
        plugin_events.mark(inside, None)  # controle do app dentro da raiz
        app.add(inside)

        for target in (outside, inside):
            app.connection.actions.clear()
            await app.fire(target)
            assert app.crashed
        assert not app.caught

    run(scenario)


@pytest.mark.parametrize("event", ["click", "dismiss"])
def test_plugin_dialog_is_closed_and_reported(
    event: str, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)

    async def scenario() -> None:
        app = App()
        seen: list[str] = []
        plugin_events.register(app.page, PACKAGE, seen.append)
        button = ft.TextButton("ok", on_click=functools.partial(from_plugin(boom)))
        dialog = ft.AlertDialog(title=ft.Text("a"), actions=[button])
        if event == "dismiss":
            dialog.on_dismiss = from_plugin(boom)
        app.page.show_dialog(dialog)

        await app.fire(button if event == "click" else dialog, event)

        assert seen == ["KeyError"] and not app.crashed
        if event == "click":
            assert not dialog.open

    run(scenario)
    assert SECRET not in caplog.text


def test_each_tab_is_reported_alone() -> None:
    async def scenario() -> None:
        first, second = App(), App()
        seen: list[int] = []
        plugin_events.register(first.page, PACKAGE, lambda _kind: seen.append(1))
        undo = plugin_events.register(
            second.page, PACKAGE, lambda _kind: seen.append(2)
        )
        buttons = []
        for app in (first, second):
            buttons.append(ft.Button("x", on_click=from_plugin(boom)))
            app.page.add(buttons[-1])

        await second.fire(buttons[1])
        undo()
        await second.fire(buttons[1])  # sem aviso: engole e segue

        assert seen == [2] and not second.crashed

    run(scenario)


def test_failing_report_does_not_take_the_session_down(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG)

    async def scenario() -> None:
        app = App()

        def report(_kind: str) -> None:
            raise RuntimeError(SECRET)

        plugin_events.mark(app.root, report)
        button = ft.Button("x", on_click=boom)
        app.add(button)

        await app.fire(button)

        assert not app.crashed

    run(scenario)
    assert SECRET not in caplog.text

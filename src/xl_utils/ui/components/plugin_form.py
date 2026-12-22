"""Formulário pedido por um plugin: campos declarados → ``FormAnswer``."""

import contextlib
import re
from collections.abc import Callable
from typing import cast

import flet as ft

from xl_utils.core.plugins.screens import FormAnswer, FormField, FormScreen
from xl_utils.ui import theme
from xl_utils.ui.components.option_fields import checkbox_row, labeled_field

# Até este número de opções a escolha única usa botões de rádio.
RADIO_LIMIT = 4
_INTEGER = re.compile(r"-?\d+")


class PluginForm:
    """Guarda o valor de cada campo; ``on_change`` avisa a cada edição."""

    def __init__(
        self, screen: FormScreen, on_change: Callable[[], None] | None = None
    ) -> None:
        self._fields = screen.fields
        self._on_change = on_change
        self.edited = False
        self.values: dict[str, object] = {}
        # Controle de entrada de cada campo (na múltipla, botão por opção).
        self.inputs: dict[str, ft.Control] = {}
        self.toggles: dict[str, dict[str, ft.OutlinedButton]] = {}
        self.control = ft.Column(
            controls=[self._build(item) for item in self._fields],
            spacing=16,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )

    @property
    def missing(self) -> list[str]:
        """Rótulos dos campos que ainda não têm resposta."""
        return [item.label for item in self._fields if self._value(item) in (None, ())]

    def answer(self) -> FormAnswer:
        """Resposta pronta; só chame com ``missing`` vazio."""
        return FormAnswer({item.key: self._value(item) for item in self._fields})

    def set_value(self, key: str, value: object) -> None:
        """Registra uma edição do usuário."""
        self.values[key] = value
        self.edited = True
        if self._on_change is not None:
            self._on_change()

    def select_all(self, key: str, selected: bool) -> None:
        """“Marcar todas” e “Desmarcar” de um campo de escolha múltipla."""
        names = tuple(self.toggles[key]) if selected else ()
        for name, button in self.toggles[key].items():
            _paint(button, name in names)
        self.set_value(key, names)

    def toggle(self, key: str, choice: str) -> None:
        """Marca ou desmarca uma opção, mantendo a ordem das opções."""
        chosen = set(cast(tuple[str, ...], self.values[key]))
        chosen ^= {choice}
        _paint(self.toggles[key][choice], choice in chosen)
        self.set_value(key, tuple(c for c in self.toggles[key] if c in chosen))

    def _value(self, item: FormField) -> object:
        value = self.values[item.key]
        if item.kind != "int":
            return value
        text = str(value).strip()
        return int(text) if _INTEGER.fullmatch(text) else None

    def _build(self, item: FormField) -> ft.Control:
        if item.kind == "bool":
            field = self._checkbox(item)
        elif item.kind == "choice" and item.multiple:
            field = labeled_field(item.label, self._multiple(item))
        elif item.kind == "choice":
            field = labeled_field(item.label, self._single(item))
        else:
            field = labeled_field(item.label, self._text(item))
        if not item.help:
            return field
        note = ft.Text(item.help, size=theme.FONT_XS, color=theme.palette.MUTED)
        return ft.Column(
            controls=[field, note],
            spacing=4,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )

    def _checkbox(self, item: FormField) -> ft.Control:
        row, checkbox = checkbox_row(item.label, bool(item.default))
        self.values[item.key] = bool(item.default)
        checkbox.on_change = lambda _event: self.set_value(
            item.key, bool(checkbox.value)
        )
        self.inputs[item.key] = checkbox
        return row

    def _text(self, item: FormField) -> ft.Control:
        value = "" if item.default is None else str(item.default)
        self.values[item.key] = value
        control = ft.TextField(value=value, dense=True, text_size=theme.FONT_SM)
        if item.kind == "int":
            # Aceita negativo, ao contrário do filtro de números das opções.
            control.input_filter = ft.InputFilter(regex_string=r"^-?[0-9]*$")
            control.keyboard_type = ft.KeyboardType.NUMBER
        control.on_change = lambda _event: self.set_value(item.key, control.value or "")
        self.inputs[item.key] = control
        return control

    def _single(self, item: FormField) -> ft.Control:
        choices = list(dict.fromkeys(item.choices))
        value = item.default if isinstance(item.default, str) else None
        self.values[item.key] = value
        if len(choices) > RADIO_LIMIT:
            menu = ft.Dropdown(
                value=value,
                options=[ft.DropdownOption(key=c, text=c) for c in choices],
                dense=True,
                text_size=theme.FONT_SM,
            )
            menu.on_select = lambda _event: self.set_value(item.key, menu.value)
            self.inputs[item.key] = menu
            return menu
        group = ft.RadioGroup(
            content=ft.Column(spacing=2),
            value=value,
        )
        group.on_change = lambda _event: self.set_value(item.key, group.value)

        def pick(choice: str) -> None:
            group.value = choice
            with contextlib.suppress(RuntimeError):
                group.update()
            self.set_value(item.key, choice)

        cast(ft.Column, group.content).controls = [
            ft.Row(
                controls=[
                    ft.Radio(value=choice),
                    ft.Container(
                        content=ft.Text(choice, size=theme.FONT_SM),
                        expand=True,
                        on_click=lambda _event, c=choice: pick(c),
                    ),
                ],
                spacing=4,
            )
            for choice in choices
        ]
        self.inputs[item.key] = group
        return group

    def _multiple(self, item: FormField) -> ft.Control:
        default = item.default if isinstance(item.default, tuple) else ()
        choices = list(dict.fromkeys(item.choices))
        self.values[item.key] = tuple(c for c in choices if c in default)
        buttons: dict[str, ft.OutlinedButton] = {}
        for choice in choices:
            button = ft.OutlinedButton(
                choice,
                on_click=lambda _event, c=choice: self.toggle(item.key, c),
            )
            _paint(button, choice in default)
            buttons[choice] = button
        self.toggles[item.key] = buttons
        grid = ft.Row(controls=list(buttons.values()), spacing=8, wrap=True)
        self.inputs[item.key] = grid
        return ft.Column(
            controls=[
                grid,
                ft.Row(
                    controls=[
                        ft.TextButton(
                            "Marcar todas",
                            on_click=lambda _event: self.select_all(item.key, True),
                        ),
                        ft.TextButton(
                            "Desmarcar",
                            on_click=lambda _event: self.select_all(item.key, False),
                        ),
                    ],
                    spacing=4,
                ),
            ],
            spacing=6,
        )


def _paint(button: ft.OutlinedButton, selected: bool) -> None:
    """Marcada: ✓ e fundo de seleção (a cor nunca informa sozinha)."""
    button.icon = ft.Icons.CHECK if selected else None
    button.style = ft.ButtonStyle(
        bgcolor=theme.palette.SELECTED_BG if selected else None,
        color=theme.palette.TEXT,
    )


__all__ = ["RADIO_LIMIT", "PluginForm"]

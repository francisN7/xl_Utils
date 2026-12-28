"""Painel de perfil do canto superior direito: contas do Google Drive."""

from __future__ import annotations

import contextlib
from collections.abc import Callable
from typing import cast

import flet as ft

from xl_utils.shared.accounts import Account
from xl_utils.shared.profiles import Profile
from xl_utils.ui import theme
from xl_utils.ui.components.account_label import avatar, display_name, email_text
from xl_utils.ui.components.account_settings import AccountSettings
from xl_utils.ui.components.client_import import ClientImport
from xl_utils.ui.drive import DriveSession

PANEL_WIDTH = 280
# Nome no topo: curto para caber na faixa ``theme.TOP_MENU_RESERVE``.
TRIGGER_NAME_LIMIT = 16
# Engrenagem do cabeçalho: botão redondo, com o ícone no centro (ADR 0031).
GEAR_SIZE = 36
GEAR_ICON_SIZE = 18


class TopMenu:
    """Avatar e nome da conta selecionada; o clique abre o painel de perfis.

    O painel mostra a conta selecionada (com a engrenagem que abre foto e
    apelido), as outras numa lista retrátil e, fixos embaixo, “Adicionar
    conta” e “Sair”. O ``PopupMenuItem`` do Flet não tem
    submenu; por isso o painel é um ``SubmenuButton`` dentro de um ``MenuBar``
    transparente (ADR 0029).
    """

    def __init__(
        self,
        session: DriveSession,
        *,
        importer: ClientImport | None = None,
    ) -> None:
        self._session = session
        self._importer = importer
        self._settings = AccountSettings(session)
        self._submenu = ft.SubmenuButton(alignment_offset=ft.Offset(0, 6))
        self._bar = ft.MenuBar(controls=[self._submenu])
        self._build()
        session.subscribe(self._refresh)

    @property
    def control(self) -> ft.Control:
        """Devolve o gatilho para o cabeçalho da janela montar à direita."""
        return self._bar

    @property
    def trigger(self) -> ft.Control:
        """Conteúdo do botão do topo (avatar e nome, ou “Entrar com Google”)."""
        # content é o Control montado em _build; o Flet o tipa como StrOrControl
        return cast(ft.Control, self._submenu.content)

    @property
    def settings(self) -> AccountSettings:
        """Diálogo de foto e apelido aberto pela engrenagem."""
        return self._settings

    @property
    def panel(self) -> list[ft.Control]:
        """Controles do painel aberto, na ordem em que aparecem."""
        return list(self._submenu.controls)

    def refresh(self) -> None:
        """Remonta com os tokens atuais do tema e o estado da sessão."""
        self._refresh()

    def _build(self) -> None:
        self._bar.style = ft.MenuStyle(
            bgcolor=ft.Colors.TRANSPARENT,
            shadow_color=ft.Colors.TRANSPARENT,
            elevation=0,
            padding=0,
        )
        # Fundo da própria página: some no topo e tapa o que rola por baixo (S52).
        self._submenu.style = ft.ButtonStyle(
            bgcolor=theme.palette.BACKGROUND,
            padding=ft.Padding.symmetric(horizontal=8, vertical=4),
            shape=ft.RoundedRectangleBorder(radius=20),
            overlay_color=theme.palette.SELECTED_BG,
        )
        self._submenu.menu_style = ft.MenuStyle(
            bgcolor=theme.palette.SURFACE,
            padding=ft.Padding.symmetric(vertical=6),
            shape=ft.RoundedRectangleBorder(radius=12),
            side=ft.BorderSide(1, theme.palette.BORDER),
        )
        self._submenu.content = self._trigger()
        self._submenu.controls = self._panel()

    def _trigger(self) -> ft.Control:
        session = self._session
        if session.busy:
            return ft.Text(
                _busy_text(session),
                size=theme.FONT_SM,
                color=theme.palette.YELLOW,
            )
        account = session.active_account
        if account is None:
            return ft.Row(
                controls=[
                    ft.Icon(
                        ft.Icons.ACCOUNT_CIRCLE,
                        color=theme.palette.SUBTLE_TEXT,
                        size=22,
                    ),
                    ft.Text(
                        "Entrar com Google",
                        size=theme.FONT_SM,
                        color=theme.palette.TEXT,
                    ),
                ],
                spacing=8,
                tight=True,
            )
        profile = session.profile_for(account.email)
        return ft.Row(
            controls=[
                avatar(account, photo=profile.photo),
                ft.Text(
                    display_name(
                        account,
                        TRIGGER_NAME_LIMIT,
                        nickname=profile.nickname,
                    ),
                    size=theme.FONT_SM,
                    color=theme.palette.TEXT,
                    max_lines=1,
                    overflow=ft.TextOverflow.ELLIPSIS,
                ),
                ft.Icon(
                    ft.Icons.ARROW_DROP_DOWN, color=theme.palette.SUBTLE_TEXT, size=20
                ),
            ],
            spacing=8,
            tight=True,
        )

    def _panel(self) -> list[ft.Control]:
        session = self._session
        controls: list[ft.Control] = []

        if session.busy:
            controls.append(
                _note(_busy_text(session), theme.palette.YELLOW),
            )
            return controls

        if session.error:
            controls.append(_note(session.error, theme.palette.ERROR_TEXT))

        account = session.active_account
        if account is None:
            controls.append(
                self._action("Entrar com Google", ft.Icons.ACCOUNT_CIRCLE, self._login)
            )
            return controls

        controls.append(
            _header(account, session.profile_for(account.email), self._open_settings)
        )
        others = [item for item in session.accounts if item.email != account.email]
        if others:
            controls.append(
                ft.ExpansionTile(
                    title=ft.Text("Outras contas", size=theme.FONT_SM),
                    controls=[self._other(item) for item in others],
                    expanded=False,
                    dense=True,
                    text_color=theme.palette.TEXT,
                    collapsed_text_color=theme.palette.SUBTLE_TEXT,
                    icon_color=theme.palette.TEXT,
                    collapsed_icon_color=theme.palette.SUBTLE_TEXT,
                    tile_padding=ft.Padding.symmetric(horizontal=12),
                    shape=ft.RoundedRectangleBorder(radius=0),
                    collapsed_shape=ft.RoundedRectangleBorder(radius=0),
                    width=PANEL_WIDTH,
                )
            )
        controls.append(ft.Divider(height=1, color=theme.palette.BORDER))
        controls.append(
            self._action("Adicionar conta", ft.Icons.PERSON_ADD, self._login)
        )
        controls.append(self._action("Sair", ft.Icons.LOGOUT, self._logout))
        return controls

    def _other(self, account: Account) -> ft.MenuItemButton:
        return ft.MenuItemButton(
            content=email_text(account.email),
            leading=avatar(
                account,
                radius=12,
                photo=self._session.profile_for(account.email).photo,
            ),
            on_click=lambda _event, email=account.email: self._switch(email),
            width=PANEL_WIDTH,
        )

    def _action(self, label: str, icon: ft.IconData, handler) -> ft.MenuItemButton:
        return ft.MenuItemButton(
            content=ft.Text(label, size=theme.FONT_SM, color=theme.palette.TEXT),
            leading=ft.Icon(icon, color=theme.palette.SUBTLE_TEXT, size=18),
            on_click=handler,
            width=PANEL_WIDTH,
        )

    def _page(self) -> ft.Page | None:
        try:
            page = self._bar.page
        except RuntimeError:
            return None
        if page is None or not hasattr(page, "run_task"):
            return None
        return page

    def _login(self, _event: object = None) -> None:
        page = self._page()
        if page is None:
            return
        if not self._session.configured and self._importer is not None:
            page.run_task(self._login_with_client, page)
            return
        page.run_task(self._session.connect)

    async def _login_with_client(self, page: ft.Page) -> None:
        """Pede o cliente uma única vez e, se importado, abre o navegador."""
        if self._importer is None:
            return
        if await self._importer.pick(page):
            await self._session.connect()

    def _open_settings(self, _event: object = None) -> None:
        """Abre foto e apelido da conta selecionada; o painel já fechou."""
        page = self._page()
        account = self._session.active_account
        if page is None or account is None or self._session.busy:
            return
        self._settings.open(page, account)

    def _switch(self, email: str) -> None:
        self._session.switch(email)

    def _logout(self, _event: object = None) -> None:
        self._session.logout()

    def _refresh(self) -> None:
        self._build()
        with contextlib.suppress(RuntimeError):
            self._bar.update()


def _header(
    account: Account,
    profile: Profile,
    on_settings: Callable[..., None],
) -> ft.Control:
    """Conta selecionada: avatar grande, nome, e-mail e a engrenagem.

    A engrenagem é um ``MenuItemButton``: ao clicar ele fecha o painel antes de
    o diálogo abrir (o ``SubmenuButton`` não tem ``close()``).
    """
    return ft.Container(
        content=ft.Row(
            controls=[
                avatar(account, radius=20, photo=profile.photo),
                ft.Column(
                    controls=[
                        ft.Text(
                            display_name(account, nickname=profile.nickname),
                            size=theme.FONT_MD,
                            weight=ft.FontWeight.W_600,
                            color=theme.palette.TEXT,
                            max_lines=1,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                        _muted(email_text(account.email, size=theme.FONT_XS)),
                    ],
                    spacing=2,
                    tight=True,
                    expand=True,
                ),
                ft.MenuItemButton(
                    content=ft.Icon(
                        ft.Icons.SETTINGS_OUTLINED,
                        color=theme.palette.SUBTLE_TEXT,
                        size=GEAR_ICON_SIZE,
                    ),
                    # Sem largura e altura iguais, o mínimo do Flutter alarga o
                    # botão e o círculo de hover sai do centro do ícone.
                    width=GEAR_SIZE,
                    height=GEAR_SIZE,
                    tooltip="Configurar conta",
                    semantic_label="Configurar conta",
                    on_click=on_settings,
                    style=ft.ButtonStyle(
                        padding=ft.Padding.all((GEAR_SIZE - GEAR_ICON_SIZE) / 2),
                        shape=ft.CircleBorder(),
                        overlay_color=theme.palette.SELECTED_BG,
                    ),
                ),
            ],
            spacing=12,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        padding=ft.Padding(left=14, top=10, right=6, bottom=10),
        width=PANEL_WIDTH,
    )


def _muted(text: ft.Text) -> ft.Text:
    text.color = theme.palette.MUTED
    return text


def _note(message: str, color: str) -> ft.Control:
    return ft.Container(
        content=ft.Text(message, size=theme.FONT_XS, color=color),
        padding=ft.Padding.symmetric(horizontal=14, vertical=8),
        width=PANEL_WIDTH,
    )


def _busy_text(session: DriveSession) -> str:
    """O que a sessão está fazendo; sem motivo, o login (estado de origem)."""
    return getattr(session, "busy_reason", "") or "Conectando ao Google…"

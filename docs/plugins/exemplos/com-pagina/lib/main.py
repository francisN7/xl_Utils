"""Exemplo de página própria: modelo dividido, navegação e opção pelo anexo."""

import flet as ft
import pandas as pd

from xl_utils.shared.plugins.api import (
    PageContext,
    PageView,
    PluginRequest,
    PluginResult,
)

HELP = (
    "Os anexos, o resultado e o botão Executar são do app. Esta página decide "
    "onde eles aparecem e quais opções existem."
)


def page(ctx: PageContext) -> PageView:
    """Anexos e opções à esquerda, resultado à direita; a ajuda é outra tela."""
    support = ft.Checkbox(label="Contar também o apoio", disabled=True)
    hint = ft.Text(
        "Anexe a planilha de apoio para marcar.", size=12, color=ctx.palette["MUTED"]
    )
    # Navegar é trocar o ``visible`` dos próprios blocos: anexos e resultado
    # continuam no mesmo lugar e não perdem o que já têm.
    options = ft.Column(spacing=16)
    about = ft.Column(spacing=16, visible=False)

    def show_about(visible: bool) -> None:
        about.visible = visible
        options.visible = not visible
        options.update()
        about.update()

    options.controls = [
        ctx.card("1. Entrada", ctx.attachments),
        ctx.card("2. Opções", ft.Column([support, hint], spacing=6)),
        ft.OutlinedButton("Como funciona", on_click=lambda _e: show_about(True)),
    ]
    about.controls = [
        ctx.card("Como funciona", ft.Text(HELP, size=13)),
        ft.OutlinedButton("Voltar às opções", on_click=lambda _e: show_about(False)),
    ]

    def changed() -> None:
        attached = "apoio" in ctx.inputs
        support.disabled = not attached
        support.value = bool(support.value) and attached
        hint.visible = not attached

    def read() -> dict[str, object]:
        return {"incluir_apoio": bool(support.value)}

    changed()
    body = ctx.split([options, about], ctx.card("3. Resultado", ctx.result))
    return PageView(body, read, changed)


def run(request: PluginRequest) -> PluginResult:
    """Uma linha por aba: arquivo, aba e quantidade de linhas."""
    keys = ["origem", *(["apoio"] if request.options.get("incluir_apoio") else [])]
    paths = [request.inputs[key] for key in keys if key in request.inputs]
    rows: list[dict[str, object]] = []
    request.progress.start(len(paths))
    for path in paths:
        if request.cancel.cancelled:
            break
        request.progress.file_started(path.name)
        for name, frame in request.reader.read(path).items():
            rows.append({"arquivo": path.name, "aba": name, "linhas": len(frame)})
        request.progress.file_done(path.name)
    request.progress.finish()
    if not rows:
        return PluginResult(message="Nenhuma aba selecionada.")
    return PluginResult(
        frames={"resumo": pd.DataFrame(rows)},
        message=f"{len(rows)} aba(s) contada(s)",
    )

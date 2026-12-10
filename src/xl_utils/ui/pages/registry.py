"""Registro das páginas mostradas na navegação: hub e rodapé da sidebar."""

from collections.abc import Callable
from dataclasses import dataclass

import flet as ft

from xl_utils.core.mime import OCR_ACCEPTED, PDF_ACCEPTED, SUPPORTED_SUFFIXES
from xl_utils.ui.components.tool_layout import (
    OptionsFactory,
    RunHandler,
    ToolLayout,
)
from xl_utils.ui.drive import DriveSession
from xl_utils.ui.pages.all_str import run as run_all_str
from xl_utils.ui.pages.cnj import run as run_cnj
from xl_utils.ui.pages.cut import options as cut_options
from xl_utils.ui.pages.cut import run as run_cut
from xl_utils.ui.pages.merge import options as merge_options
from xl_utils.ui.pages.merge import run as run_merge
from xl_utils.ui.pages.pdf_xlsx import run as run_pdf_xlsx
from xl_utils.ui.pages.plugins import build as build_plugins


@dataclass(frozen=True, slots=True)
class ToolPage:
    """Metadados e fábrica de uma página de ferramenta."""

    id: str
    label: str
    icon: ft.IconData
    description: str
    build: Callable[[DriveSession | None], ft.Control]


def _tool(
    tool_id: str,
    label: str,
    icon: ft.IconData,
    description: str,
    options: OptionsFactory | None = None,
    *,
    note: str = "",
    multiple_files: bool = False,
    default_all_sheets: bool = False,
    run_handler: RunHandler | None = None,
    accepted: frozenset[str] = SUPPORTED_SUFFIXES,
) -> ToolPage:
    def build(drive: DriveSession | None = None) -> ft.Control:
        return ToolLayout(
            label,
            description,
            options=options,
            note=note,
            multiple_files=multiple_files,
            default_all_sheets=default_all_sheets,
            run_handler=run_handler,
            drive=drive,
            accepted=accepted,
        ).control

    return ToolPage(
        id=tool_id,
        label=label,
        icon=icon,
        description=description,
        build=build,
    )


TOOLS: tuple[ToolPage, ...] = (
    _tool(
        "pdf_xlsx",
        "Converter PDF para XLSX",
        ft.Icons.DOCUMENT_SCANNER,
        "Transforma PDF, foto ou documento escaneado em planilha editável.",
        note="PDF com texto, escaneado ou misto e imagens. Páginas emendadas sem "
        "repetir o cabeçalho; o resto vai para a aba TEXTO.",
        multiple_files=True,
        default_all_sheets=True,
        run_handler=run_pdf_xlsx,
        accepted=OCR_ACCEPTED,
    ),
    _tool(
        "cnj",
        "Extrair CNJs",
        ft.Icons.SEARCH,
        "Encontra e padroniza numerações CNJ em planilhas ou PDFs com texto.",
        note="Padroniza para o formato CNJ e remove duplicados automaticamente. "
        "PDF: só com texto selecionável (sem OCR), com a página de cada CNJ.",
        multiple_files=True,
        default_all_sheets=True,
        run_handler=run_cnj,
        accepted=PDF_ACCEPTED,
    ),
    _tool(
        "merge",
        "Mesclar Planilhas",
        ft.Icons.MERGE_TYPE,
        "Concatena as abas selecionadas em uma planilha, com a origem de cada linha.",
        merge_options,
        multiple_files=True,
        run_handler=run_merge,
    ),
    _tool(
        "cut",
        "Recortar Planilha",
        ft.Icons.CONTENT_CUT,
        "Divide planilhas em vários arquivos por quantidade de linhas.",
        cut_options,
        multiple_files=True,
        default_all_sheets=True,
        run_handler=run_cut,
    ),
    _tool(
        "all_str",
        "Tratamento de Texto",
        ft.Icons.TEXT_FIELDS,
        "Converte tudo para texto, remove emojis e repara metadados.",
        note="Remove emojis, preserva quebras de linha e repara metadados "
        "automaticamente.",
        multiple_files=True,
        default_all_sheets=True,
        run_handler=run_all_str,
    ),
)
"""Ferramentas nativas, em ordem alfabética: cartões do Início e lista principal."""

PLUGINS = ToolPage(
    id="plugins",
    label="Plugins",
    icon=ft.Icons.EXTENSION,
    description="Instale ferramentas locais, veja as permissões e execute.",
    build=build_plugins,
)

FOOTER_PAGES: tuple[ToolPage, ...] = (PLUGINS,)
"""Páginas fixas no rodapé da sidebar, fora do hub."""

PAGES: tuple[ToolPage, ...] = TOOLS + FOOTER_PAGES
"""Todas as páginas navegáveis, cada uma uma única vez."""

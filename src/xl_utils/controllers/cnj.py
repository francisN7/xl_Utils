"""Executa a extração de CNJ e mantém a lista única em memória para salvar.

Planilha: lê pelo pipeline do ``all_str``. PDF: lê o texto página a página
(``core/pdf.py``), com progresso e cancelamento entre as páginas.
"""

from collections.abc import Collection, Sequence
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from xl_utils.core.mime import PDF_ACCEPTED, PDF_SUFFIX, resolve_suffix
from xl_utils.core.paths import default_output_dir
from xl_utils.core.pdf import iter_pdf_pages, pdf_page_count
from xl_utils.core.save import SaveItem
from xl_utils.core.tools.all_str import prepare_workbook
from xl_utils.core.tools.cnj import PdfCnjCollector, summarize_cnjs
from xl_utils.core.tools.sheets import filter_sheets
from xl_utils.shared.log import RunLog
from xl_utils.shared.progress import CancelToken, NullReporter, ProgressReporter

PDF_PROGRESS_STEP = 25
"""A cada quantas páginas o painel recebe "página i de N"."""

PAGES_SHOWN = 20
"""Quantas páginas sem texto o log lista antes de abreviar."""


@dataclass(frozen=True, slots=True)
class CnjOutcome:
    """Resultado de uma execução de extração de CNJ."""

    source: Path
    item: SaveItem
    cnjs: list[str]
    found: int
    log: RunLog
    is_pdf: bool = False
    total_pages: int = 0
    empty_pages: list[int] = field(default_factory=list)
    near: list[tuple[str, int]] = field(default_factory=list)
    cancelled: bool = False
    # PDF com páginas lidas e nenhuma com texto (escaneado); vem do coletor.
    without_text: bool = False

    @property
    def suggested_name(self) -> str:
        return self.item.suggested_name

    @property
    def sheets(self) -> dict[str, pd.DataFrame]:
        return self.item.sheets

    @property
    def duplicates(self) -> int:
        return self.found - len(self.cnjs)


def run_cnj(
    source: Path,
    selected: Collection[str] | None = None,
    progress: ProgressReporter | NullReporter | None = None,
    token: CancelToken | None = None,
) -> CnjOutcome:
    """Extrai CNJs das abas escolhidas (ou das páginas do PDF), sem gravar."""
    reporter = progress or NullReporter()
    log = RunLog().info(f"Arquivo: {source.name}")
    if resolve_suffix(source, PDF_ACCEPTED) == PDF_SUFFIX:
        return _run_pdf(source, log, reporter, token or CancelToken())
    reporter.note(log, f"{source.name}: lendo e limpando planilha")
    sheets = filter_sheets(prepare_workbook(source), selected)
    reporter.note(log, f"{source.name}: planilha carregada · {len(sheets)} aba(s)")
    log.info(f"Tipo detectado: {resolve_suffix(source)}")

    reporter.note(log, f"{source.name}: procurando CNJs em {len(sheets)} aba(s)")
    found, cnjs = summarize_cnjs(sheets)
    reporter.note(
        log,
        f"{source.name}: {found} CNJ(s) encontrado(s) · {len(cnjs)} único(s)",
    )

    name = f"{source.stem} lista cnj.xlsx"
    item = SaveItem(
        suggested_name=name,
        sheets={"PROCESSOS": pd.DataFrame({"PROCESSOS": cnjs})},
        output_dir=default_output_dir(source),
    )

    log.info(f"Abas lidas: {len(sheets)} ({', '.join(sheets)})")
    log.info(f"CNJs encontrados: {found}")
    log.info(f"Duplicados removidos: {found - len(cnjs)}")
    log.info(f"CNJs únicos: {len(cnjs)}")
    log.success(f"Pronto para salvar: {name}")
    return CnjOutcome(
        source=source,
        item=item,
        cnjs=cnjs,
        found=found,
        log=log,
    )


def _run_pdf(
    source: Path,
    log: RunLog,
    reporter: ProgressReporter | NullReporter,
    token: CancelToken,
) -> CnjOutcome:
    """Lê o PDF uma página por vez; o cancelamento vale entre páginas."""
    log.info(f"Tipo detectado: {PDF_SUFFIX}")
    total = pdf_page_count(source)
    reporter.note(log, f"{source.name}: lendo o texto de {total} página(s)")
    collector = PdfCnjCollector()
    cancelled = False
    for page in iter_pdf_pages(source):
        if token.cancelled:
            cancelled = True
            break
        collector.add(page.number, page.text)
        if page.number % PDF_PROGRESS_STEP == 0 or page.number == total:
            reporter.stage(f"{source.name}: página {page.number} de {total}")

    cnjs = [cnj for cnj, _ in collector.cnjs]
    sheets = {
        "PROCESSOS": pd.DataFrame(
            {
                "PROCESSOS": cnjs,
                "PÁGINAS": [_pages_text(pages) for _, pages in collector.cnjs],
            }
        )
    }
    if collector.near:
        sheets["REVISAR"] = pd.DataFrame(
            {
                "VALOR": [value for value, _ in collector.near],
                "PÁGINA": [str(number) for _, number in collector.near],
            }
        )
    name = f"{source.stem} lista cnj.xlsx"
    item = SaveItem(
        suggested_name=name,
        sheets=sheets,
        output_dir=default_output_dir(source),
    )

    read = collector.total_pages
    log.info(f"Páginas lidas: {read} de {total}")
    if cancelled:
        log.warning(f"Leitura cancelada na página {read + 1} de {total}")
    if collector.empty_pages:
        log.warning(
            f"Páginas sem texto selecionável: {len(collector.empty_pages)} "
            f"({_pages_text(collector.empty_pages, limit=PAGES_SHOWN)})"
        )
    without_text = bool(read) and not collector.has_text
    if without_text:
        log.warning("O PDF não tem texto selecionável (provavelmente escaneado)")
    log.info(f"CNJs encontrados: {collector.found}")
    log.info(f"Duplicados removidos: {collector.found - len(cnjs)}")
    log.info(f"CNJs únicos: {len(cnjs)}")
    if collector.near:
        log.warning(
            f"Quase CNJ (um dígito a menos) para revisar: {len(collector.near)} "
            "na aba REVISAR"
        )
    if cancelled:
        log.warning("Lista incompleta: a leitura foi cancelada e nada será salvo")
    else:
        log.success(f"Pronto para salvar: {name}")
    return CnjOutcome(
        source=source,
        item=item,
        cnjs=cnjs,
        found=collector.found,
        log=log,
        is_pdf=True,
        without_text=without_text,
        total_pages=read,
        empty_pages=list(collector.empty_pages),
        near=list(collector.near),
        cancelled=cancelled,
    )


def _pages_text(pages: Sequence[int], *, limit: int | None = None) -> str:
    """``[3, 17]`` → ``"3, 17"``; com ``limit``, abrevia o resto com "…"."""
    shown = pages if limit is None else pages[:limit]
    text = ", ".join(str(number) for number in shown)
    if limit is not None and len(pages) > limit:
        text += f", … (+{len(pages) - limit})"
    return text

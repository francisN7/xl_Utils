"""Detecta o formato real pelo conteúdo do arquivo, nunca pelo nome.

Entrada: caminho de um arquivo qualquer.
Saída: sufixo detectado/efetivo ou um ``FormatCheck`` imutável.
Erros: nenhum; conteúdo ilegível vira ``None`` e a extensão decide.
"""

from collections.abc import Collection
from dataclasses import dataclass, field
from pathlib import Path

import puremagic

PICKER_SUFFIXES = (".xlsx", ".xlsm", ".xls", ".csv", ".html", ".htm")
"""Planilhas na ordem em que o seletor de arquivo as mostra."""

SUPPORTED_SUFFIXES = frozenset(PICKER_SUFFIXES)
"""Planilhas: o que toda ferramenta lê."""

PDF_SUFFIX = ".pdf"
PDF_ACCEPTED = SUPPORTED_SUFFIXES | {PDF_SUFFIX}
"""Planilhas e PDF: só ferramentas que leem texto de PDF (Extrair CNJs)."""

IMAGE_SUFFIXES = frozenset({".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"})
"""Imagens que o OCR lê."""

OCR_ACCEPTED = IMAGE_SUFFIXES | {PDF_SUFFIX}
"""Imagem e PDF: o que a ferramenta de OCR lê (sem planilhas)."""


def picker_suffixes(accepted: Collection[str] = SUPPORTED_SUFFIXES) -> tuple[str, ...]:
    """Sufixos do seletor, em ordem: planilhas, ``.pdf`` e imagens ordenadas."""
    sheets = tuple(suffix for suffix in PICKER_SUFFIXES if suffix in accepted)
    pdf = (PDF_SUFFIX,) if PDF_SUFFIX in accepted else ()
    images = tuple(sorted(IMAGE_SUFFIXES & set(accepted)))
    return (*sheets, *pdf, *images)


def picker_label(accepted: Collection[str] = SUPPORTED_SUFFIXES) -> str:
    """Texto do seletor: ``.xlsx, .xlsm, ...`` com os mesmos sufixos aceitos."""
    return ", ".join(picker_suffixes(accepted))


def has_spreadsheet(accepted: Collection[str]) -> bool:
    """Indica se ``accepted`` inclui alguma planilha."""
    return any(suffix in accepted for suffix in PICKER_SUFFIXES)


# Formatos que o leitor trata igual. Sem isso, um ``.xlsm`` detectado como
# ``.xlsx`` (mesmo container zip) apareceria como divergência em toda macro.
_EQUIVALENT_SUFFIXES = (
    frozenset({".xlsx", ".xlsm"}),
    frozenset({".htm", ".html"}),
    frozenset({".jpg", ".jpeg"}),
    frozenset({".tif", ".tiff"}),
)


@dataclass(frozen=True, slots=True)
class FormatCheck:
    """O que o conteúdo diz, o que o nome diz e o que será lido."""

    path: Path
    detected: str | None
    declared: str
    effective: str
    accepted: frozenset[str] = field(default=SUPPORTED_SUFFIXES)

    @property
    def identified(self) -> bool:
        """Indica se conteúdo ou nome aponta para um formato suportado."""
        return self.effective in self.accepted

    @property
    def diverges(self) -> bool:
        """Indica se o conteúdo aponta para outro formato suportado.

        Formatos equivalentes (``.xlsx``/``.xlsm`` e ``.htm``/``.html``) não
        contam como divergência: a leitura é a mesma.
        """
        return (
            self.identified
            and self.detected in self.accepted
            and self.detected != self.declared
            and not _same_family(self.detected or "", self.declared)
        )

    @property
    def reason(self) -> str:
        """Descreve os sufixos detectado e declarado para a UI."""
        detected = self.detected or "desconhecido"
        declared = self.declared or "sem extensão"
        return f"conteúdo: {detected} · nome: {declared}"

    @property
    def summary(self) -> str:
        """Descreve a checagem para o log e o diagnóstico."""
        detected = self.detected or "desconhecido"
        declared = self.declared or "sem extensão"
        if not self.identified:
            return f"não identificado (conteúdo {detected} · nome {declared})"
        return f"conteúdo {detected} · nome {declared} · leitura {self.effective}"


def detect_suffix(path: Path) -> str | None:
    """Devolve a extensão detectada pelo conteúdo.

    Retorna ``None`` quando o conteúdo não pode ser identificado.
    """
    try:
        suffix = puremagic.from_file(path)
    except puremagic.PureError, OSError:
        return None
    return suffix.lower() or None


def resolve_suffix(path: Path, accepted: Collection[str] = SUPPORTED_SUFFIXES) -> str:
    """Escolhe o sufixo usado para ler o arquivo.

    O conteúdo real vence o nome original, mas detecções genéricas como ``.txt``
    caem para a extensão original quando ela é suportada. O arquivo nunca é
    renomeado. ``accepted`` é o que a ferramenta lê (planilhas por padrão).
    """
    return _pick_suffix(path.suffix.lower(), detect_suffix(path), accepted)


def check_format(
    path: Path, accepted: Collection[str] = SUPPORTED_SUFFIXES
) -> FormatCheck:
    """Resume os sufixos detectado, declarado e efetivo de um arquivo.

    ``accepted`` é o conjunto que a ferramenta lê; fora dele o arquivo fica
    "não identificado" e a UI bloqueia a execução.
    """
    declared = path.suffix.lower()
    detected = detect_suffix(path)
    return FormatCheck(
        path=path,
        detected=detected,
        declared=declared,
        effective=_pick_suffix(declared, detected, accepted),
        accepted=frozenset(accepted),
    )


def _pick_suffix(declared: str, detected: str | None, accepted: Collection[str]) -> str:
    """Aplica a precedência: conteúdo suportado > extensão suportada > resto."""
    if detected is not None and detected in accepted:
        return detected
    if declared in accepted:
        return declared
    return detected or declared


def _same_family(left: str, right: str) -> bool:
    """Indica se dois sufixos usam o mesmo leitor."""
    return any({left, right} <= group for group in _EQUIVALENT_SUFFIXES)

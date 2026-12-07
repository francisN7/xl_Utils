"""Extração pura de CNJ: encontra, padroniza e deduplica.

Entrada: mapa de abas, um texto isolado ou páginas de PDF.
Saída: lista ordenada de CNJs no formato pontuado ou a contagem de achados;
no PDF, também as páginas de cada CNJ, os "quase CNJ" e as páginas sem texto.
Erros: ``ValueError`` em ``normalize_cnj`` para valor inválido.
"""

import re
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass, field

import pandas as pd

# Separadores tolerados entre os blocos: espaço, quebra, ponto, barra e hífens,
# até 3 caracteres por fronteira (mesmo limite do "quase CNJ"). Ver também
# ``_plausible``: só espaço entre alguns blocos não basta.
_SEPARATOR = r"[\s./\-\u2010-\u2015\u2212]{0,3}"

# 20 dígitos: formato CNJ com separadores flexíveis ou sequência contínua. Os
# lookarounds impedem que um match comece ou termine dentro de um número maior
# (CPF, protocolo, etc.). O dígito verificador não é validado de propósito.
_CNJ_PATTERN = re.compile(
    rf"(?<![0-9])"
    rf"(?:[0-9]{{7}}{_SEPARATOR}[0-9]{{2}}{_SEPARATOR}[0-9]{{4}}"
    rf"{_SEPARATOR}[0-9]{_SEPARATOR}[0-9]{{2}}{_SEPARATOR}[0-9]{{4}}"
    rf"|[0-9]{{20}})"
    rf"(?![0-9])"
)

# Tamanhos dos blocos NNNNNNN-DD.AAAA.J.TR.OOOO.
_BLOCKS = (7, 2, 4, 1, 2, 4)

# Separador real (pelo menos um caractere) do "quase CNJ": sem ele, qualquer
# sequência de 19 dígitos viraria suspeita.
_NEAR_SEPARATOR = r"[\s./\-]{1,3}"


def _near_alternative(short: int) -> str:
    sizes = [size - 1 if index == short else size for index, size in enumerate(_BLOCKS)]
    return _NEAR_SEPARATOR.join(f"[0-9]{{{size}}}" for size in sizes)


# "Quase CNJ": formato pontuado com um bloco faltando um dígito (19 no total).
# Típico de PDF com dígito perdido na origem; vai para revisão, nunca para a
# lista, porque não dá para saber qual dígito falta.
_NEAR_PATTERN = re.compile(
    r"(?<![0-9])(?:"
    + "|".join(
        _near_alternative(index) for index, size in enumerate(_BLOCKS) if size > 1
    )
    + r")(?![0-9])"
)

# Quebra de linha (com espaços em volta) entre dois caracteres que podem fazer
# parte de um CNJ: é o ponto onde o PDF pode ter quebrado um bloco ao meio.
_WRAP_BREAK = re.compile(r"(?<=[0-9./\-])[ \t]*\n[ \t]*(?=[0-9./\-])")

_INVISIBLE = dict.fromkeys(map(ord, "\u200b\u200c\u200d\u2060\u00ad\ufeff"))
_SPACES = str.maketrans({"\u00a0": " ", "\u2007": " ", "\u202f": " "})
_DASHES = str.maketrans(
    {
        "\u2010": "-",
        "\u2011": "-",
        "\u2012": "-",
        "\u2013": "-",
        "\u2014": "-",
        "\u2015": "-",
        "\u2212": "-",
    }
)


def _plausible(value: str) -> bool:
    """Diz se um match tem cara de CNJ, e não de números soltos lado a lado.

    Vale o número de 20 dígitos colado, o que tem pontuação (``-``, ``.`` ou
    ``/``) e o que tem separador nas cinco fronteiras (``0001234 56 2024 8 26
    0100``). ``Conta 1234567 8920248260100`` não vale: só um espaço no meio.
    """
    if re.search(r"[./\-]", value):
        return True
    return len(re.findall(r"[0-9]+", value)) in (1, len(_BLOCKS))


def _cnj_matches(text: str) -> Iterator[re.Match[str]]:
    return (m for m in _CNJ_PATTERN.finditer(text) if _plausible(m.group(0)))


def _sanitize(text: str) -> str:
    """Remove invisíveis e uniformiza espaços e travessões só para a busca."""
    return text.translate(_INVISIBLE).translate(_SPACES).translate(_DASHES)


def extract_cnjs(text: str) -> list[str]:
    """Devolve cada valor com cara de CNJ em ``text``, na ordem de origem."""
    if not isinstance(text, str) or not text:
        return []
    clean = _sanitize(text)
    return [match.group(0) for match in _cnj_matches(clean)]


def extract_cnjs_wrapped(text: str) -> list[str]:
    """Como ``extract_cnjs``, mas aceita CNJ com um bloco quebrado entre linhas.

    Comum em texto extraído de PDF (``1234\n567-89.2024...``). Um achado que só
    existe depois de juntar as linhas precisa estar no formato pontuado: duas
    linhas de números colados nunca viram um CNJ de 20 dígitos.
    """
    return [value for value, _ in _scan(text)[0]]


def extract_near_cnjs(text: str) -> list[str]:
    """Devolve os "quase CNJ" (um bloco com um dígito a menos) em ``text``.

    Considera as mesmas quebras de linha de ``extract_cnjs_wrapped`` e ignora o
    que se sobrepõe a um CNJ válido. O valor volta como veio, só com os espaços
    e quebras internos reduzidos a um espaço.
    """
    return _scan(text)[1]


def _scan(text: str) -> tuple[list[tuple[str, tuple[int, int]]], list[str]]:
    """Acha CNJs (com posição na origem) e "quase CNJ" numa só passada."""
    if not isinstance(text, str) or not text:
        return [], []
    clean = _sanitize(text)
    found = [(match.group(0), match.span()) for match in _cnj_matches(clean)]

    joined, origin = _join_wrapped(clean)
    breaks = {
        index
        for index in range(1, len(joined))
        if origin[index] - origin[index - 1] > 1
    }
    if breaks:
        for match in _cnj_matches(joined):
            start, end = match.span()
            if not any(start < cut < end for cut in breaks):
                continue
            if re.fullmatch(r"[0-9]{20}", match.group(0)):
                continue
            span = (origin[start], origin[end - 1] + 1)
            if not any(_overlaps(span, other) for _, other in found):
                found.append((match.group(0), span))
        found.sort(key=lambda item: item[1])

    # Mesma regra dos válidos: a origem primeiro; do texto juntado, só o que
    # atravessa uma quebra (juntar pode colar um número inteiro no vizinho).
    near: list[tuple[str, tuple[int, int]]] = [
        (match.group(0), match.span()) for match in _NEAR_PATTERN.finditer(clean)
    ]
    for match in _NEAR_PATTERN.finditer(joined) if breaks else ():
        start, end = match.span()
        if not any(start < cut < end for cut in breaks):
            continue
        span = (origin[start], origin[end - 1] + 1)
        if not any(_overlaps(span, other) for _, other in near):
            near.append((match.group(0), span))
    near.sort(key=lambda item: item[1])
    kept = [
        " ".join(value.split())
        for value, span in near
        if not any(_overlaps(span, other) for _, other in found)
    ]
    return found, kept


def _join_wrapped(text: str) -> tuple[str, list[int]]:
    """Remove as quebras entre fragmentos de CNJ e guarda a posição de origem."""
    parts: list[str] = []
    origin: list[int] = []
    position = 0
    for match in _WRAP_BREAK.finditer(text):
        parts.append(text[position : match.start()])
        origin.extend(range(position, match.start()))
        position = match.end()
    parts.append(text[position:])
    origin.extend(range(position, len(text)))
    return "".join(parts), origin


def _overlaps(left: tuple[int, int], right: tuple[int, int]) -> bool:
    return left[0] < right[1] and right[0] < left[1]


def normalize_cnj(value: str) -> str:
    """Converte um CNJ pontuado ou de 20 dígitos para o formato pontuado."""
    text = _sanitize(value).strip()
    if not _CNJ_PATTERN.fullmatch(text) or not _plausible(text):
        raise ValueError(
            "CNJ inválido: esperado 20 dígitos ou o formato pontuado, "
            f"recebido {value!r}."
        )

    digits = re.sub(r"[^0-9]", "", text)
    return (
        f"{digits[:7]}-{digits[7:9]}.{digits[9:13]}."
        f"{digits[13]}.{digits[14:16]}.{digits[16:]}"
    )


def summarize_cnjs(
    sheets: Mapping[str, pd.DataFrame],
) -> tuple[int, list[str]]:
    """Percorre as abas uma vez e devolve ``(achados, únicos ordenados)``.

    A UI precisa das duas informações no mesmo log; fazer uma passada só evita
    reler todas as células de planilhas grandes.
    """
    values = list(_iter_normalized(sheets))
    return len(values), sorted(set(values))


def collect_cnjs(sheets: Mapping[str, pd.DataFrame]) -> list[str]:
    """Normaliza todos os CNJs das abas e devolve uma lista única e ordenada."""
    return summarize_cnjs(sheets)[1]


def count_cnjs(sheets: Mapping[str, pd.DataFrame]) -> int:
    """Conta cada match, antes da deduplicação."""
    return summarize_cnjs(sheets)[0]


def _iter_normalized(sheets: Mapping[str, pd.DataFrame]) -> Iterator[str]:
    for frame in sheets.values():
        for row in frame.itertuples(index=False, name=None):
            for value in row:
                if not isinstance(value, str):
                    continue
                for match in extract_cnjs(value):
                    yield normalize_cnj(match)


@dataclass(slots=True)
class PdfCnjCollector:
    """Acumula os achados de um PDF página a página.

    O controller alimenta uma página por vez (com progresso e cancelamento
    entre elas); ``found`` conta cada achado antes da deduplicação.
    """

    total_pages: int = 0
    found: int = 0
    empty_pages: list[int] = field(default_factory=list)
    near: list[tuple[str, int]] = field(default_factory=list)
    _pages: dict[str, set[int]] = field(default_factory=dict)

    def add(self, number: int, text: str) -> None:
        """Registra o texto da página ``number`` (a partir de 1)."""
        self.total_pages += 1
        if not text.strip():
            self.empty_pages.append(number)
            return
        cnjs, near = _scan(text)
        for value, _ in cnjs:
            self.found += 1
            self._pages.setdefault(normalize_cnj(value), set()).add(number)
        self.near.extend((value, number) for value in near)

    @property
    def cnjs(self) -> list[tuple[str, list[int]]]:
        """CNJs únicos e ordenados, cada um com as páginas onde aparece."""
        return [(cnj, sorted(self._pages[cnj])) for cnj in sorted(self._pages)]

    @property
    def has_text(self) -> bool:
        """Indica se alguma página tinha texto selecionável."""
        return len(self.empty_pages) < self.total_pages


def collect_pdf_pages(pages: Iterable[tuple[int, str]]) -> PdfCnjCollector:
    """Atalho puro: lê ``(número, texto)`` de todas as páginas de uma vez."""
    collector = PdfCnjCollector()
    for number, text in pages:
        collector.add(number, text)
    return collector

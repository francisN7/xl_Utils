"""Nomes reservados do Windows, numa fonte só para pacote e manifesto."""

WINDOWS_RESERVED = frozenset(
    {
        "aux",
        "con",
        "nul",
        "prn",
        *(f"com{number}" for number in range(1, 10)),
        *(f"lpt{number}" for number in range(1, 10)),
    }
)
"""Nomes que o Windows recusa como arquivo, com ou sem extensão."""


def is_windows_reserved(name: str) -> bool:
    """Diz se ``name`` (sem caixa e antes do primeiro ponto) é reservado."""
    return name.casefold().split(".", 1)[0] in WINDOWS_RESERVED


__all__ = ["WINDOWS_RESERVED", "is_windows_reserved"]

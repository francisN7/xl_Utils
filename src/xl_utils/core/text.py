"""Limpeza de texto compartilhada por todas as ferramentas."""

import emoji
import pandas as pd


def remove_emojis(value: object) -> object:
    """Remove emojis de uma célula de texto, preservando quebras de linha.

    Valores que não são texto (números, vazios, ``NA``) passam intactos.
    """
    if not isinstance(value, str) or value.isascii():
        return value
    return emoji.replace_emoji(value, replace="")


def cell_text(value: object) -> str:
    """Texto de uma célula para exibir; ``None``, ``NaN`` e ``NA`` viram ``""``."""
    try:
        if pd.isna(value):  # pyright: ignore[reportGeneralTypeIssues]  # array: ValueError abaixo
            return ""
    except TypeError, ValueError:
        pass
    return str(value)

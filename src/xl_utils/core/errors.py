"""Erros tipados do core, para a interface separar causa de falha interna."""


class InputError(ValueError):
    """Entrada do usuário que a regra recusa (seleção, opção ou coluna)."""


class WorkbookReadError(ValueError):
    """O livro não pôde ser lido nem após a tentativa de reparo."""

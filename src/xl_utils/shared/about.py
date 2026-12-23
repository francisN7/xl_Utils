"""Dados do “Sobre”: versão, créditos, licença e endereços do projeto.

Fonte única para o rodapé da sidebar e o diálogo Sobre. A versão vem de
``xl_utils.__version__`` e o Python é o da execução, nunca texto fixo.
"""

import platform

from xl_utils import __version__

APP_NAME = "xl_Utils"
AUTHOR = "francisN7"
THEME_CREDIT = "Dracula / Alucard"
LICENSE_ID = "GPL-3.0-or-later"
REPO_URL = "https://github.com/francisN7/xl_Utils"
LICENSE_URL = f"{REPO_URL}/blob/main/LICENSE"
PLUGIN_GUIDE_URL = f"{REPO_URL}/blob/main/docs/plugins/README.md"
SITE_URL = "https://francisn7.github.io/xl_Utils/"
HELP_URL = f"{SITE_URL}ajuda.html"
"""Ajuda de uso no site do Pages (``docs/ajuda.html``), fonte única das regras."""
HELP_LABEL = "Como usar"


def app_version() -> str:
    """Versão do app (a mesma do ``pyproject.toml``)."""
    return __version__


def version_label() -> str:
    """Rótulo curto do rodapé: nome e versão do app."""
    return f"{APP_NAME} {app_version()}"


def runtime_label() -> str:
    """Python em execução, como “Python 3.15.2”."""
    return f"Python {platform.python_version()}"

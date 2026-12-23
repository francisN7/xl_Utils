"""Canal entre o ``run`` do plugin e a tela do host (ADR 0042).

``ask`` bloqueia a thread do ``run`` até o host responder, falhar, fechar a tela
ou a execução ser cancelada. Não importa ``api.py`` (que importa este módulo).
"""

from __future__ import annotations

import threading
from collections.abc import Callable, Iterable
from typing import Protocol

from xl_utils.core.plugins.custom_screen import (
    CustomAnswer,
    CustomScreen,
    check_answer,
)
from xl_utils.core.plugins.errors import PluginError
from xl_utils.shared.progress import CancelToken


class AskCancelled(Exception):
    """O usuário cancelou a execução ou fechou a tela."""


class PluginUI(Protocol):
    """O que o plugin enxerga em ``request.ui``."""

    def ask(self, screen: CustomScreen) -> CustomAnswer:
        """Mostra a tela e devolve a resposta validada."""
        ...


class PendingAsk:
    """Pergunta aberta: o host chama ``answer``, ``fail`` ou ``close``.

    Vale de qualquer thread.
    """

    def __init__(self, screen: CustomScreen, token: CancelToken) -> None:
        self._screen = screen
        self._token = token
        self._lock = threading.Lock()
        self._done = threading.Event()
        self._answer: CustomAnswer | None = None
        self._error: PluginError | None = None
        self._concluded = False

    @property
    def done(self) -> bool:
        """Diz se a pergunta já acabou: o host não deve mais abrir a tela."""
        with self._lock:
            return self._concluded

    def answer(self, answer: CustomAnswer) -> None:
        """Entrega a resposta.

        Resposta inválida levanta ``PluginError`` e a pergunta continua aberta.
        Depois da primeira conclusão, chamadas seguintes não têm efeito.
        """
        if self.done:
            return
        check_answer(self._screen, answer)
        self._settle(answer)

    def fail(self, error: PluginError) -> None:
        """A tela falhou: ``ask`` levanta ``error``, sem cancelar a execução.

        Depois da primeira conclusão não tem efeito.
        """
        if self._conclude(None, error):
            self._done.set()

    def close(self) -> None:
        """Tela fechada sem resposta: cancela a execução.

        Depois de uma resposta não tem efeito.
        """
        if not self._conclude(None):
            return
        # Cancela antes de acordar: a thread do ``run`` já vê o token cancelado.
        # Fora do lock, porque o cancelamento volta a ``_settle``.
        self._token.cancel()
        self._done.set()

    def _settle(self, answer: CustomAnswer | None) -> None:
        if self._conclude(answer):
            self._done.set()

    def _conclude(
        self, answer: CustomAnswer | None, error: PluginError | None = None
    ) -> bool:
        """Registra a primeira conclusão; diz se foi esta chamada."""
        with self._lock:
            if self._concluded:
                return False
            self._concluded = True
            self._answer = answer
            self._error = error
            return True

    def _wait(self) -> CustomAnswer:
        self._done.wait()
        if self._error is not None:
            raise self._error
        if self._answer is None:
            raise AskCancelled("Execução cancelada pelo usuário.")
        return self._answer


Present = Callable[[CustomScreen, PendingAsk], None]


class UiBridge:
    """``request.ui`` no app: entrega a tela ao host e espera."""

    def __init__(self, present: Present, token: CancelToken) -> None:
        self._present = present
        self._token = token

    def ask(self, screen: CustomScreen) -> CustomAnswer:
        """Chama ``present`` na thread do ``run`` e bloqueia até a conclusão."""
        if self._token.cancelled:
            raise AskCancelled("Execução cancelada pelo usuário.")
        pending = PendingAsk(screen, self._token)
        unregister = self._token.on_cancel(lambda: pending._settle(None))
        try:
            if not pending.done:
                self._present(screen, pending)
            return pending._wait()
        finally:
            unregister()


class UnavailableUI:
    """``request.ui`` sem tela: falha na hora, sem bloquear."""

    def __init__(self, reason: str = "esta execução não tem tela") -> None:
        self._reason = reason

    def ask(self, screen: CustomScreen) -> CustomAnswer:  # noqa: ARG002  # assinatura de PluginUI
        """Sempre falha com ``ui_unavailable``."""
        raise PluginError(
            "ui_unavailable", f"Não dá para perguntar ao usuário: {self._reason}."
        )


class ScriptedUI:
    """Respostas fornecidas em ordem, para testar o plugin sem tela.

    Um ``AskCancelled()`` na lista é levantado no lugar da resposta.
    ``screens`` guarda as telas pedidas.
    """

    def __init__(self, answers: Iterable[CustomAnswer | AskCancelled]) -> None:
        self._answers = list(answers)
        self.screens: list[CustomScreen] = []

    def ask(self, screen: CustomScreen) -> CustomAnswer:
        """Valida e devolve a próxima resposta da lista."""
        self.screens.append(screen)
        if not self._answers:
            raise PluginError("answers_missing", "Faltou resposta para a tela.")
        answer = self._answers.pop(0)
        if isinstance(answer, AskCancelled):
            raise answer
        check_answer(screen, answer)
        return answer

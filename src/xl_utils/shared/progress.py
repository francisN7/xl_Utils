"""Progresso, log ao vivo e cancelamento cooperativo, sem conteúdo de célula."""

import contextlib
import threading
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Literal

from xl_utils.shared.log import RunLog

ProgressKind = Literal["start", "file_started", "file_done", "stage", "finish", "log"]

ProgressHandler = Callable[["ProgressEvent"], None]
ErrorHandler = Callable[[str], None]


@dataclass(frozen=True, slots=True)
class ProgressEvent:
    """Marco de uma execução: início, arquivo em andamento ou fim."""

    kind: ProgressKind
    total: int
    completed: int
    index: int = 0
    name: str = ""
    line: str = ""

    @property
    def text(self) -> str:
        """Devolve o texto exibido no painel, sem dados de célula."""
        if self.kind in ("log", "stage"):
            return self.line
        if self.kind == "start":
            return f"Arquivo 0 de {self.total}"
        if self.kind == "file_started":
            return f"Arquivo {self.index} de {self.total}: {self.name}"
        if self.kind == "file_done":
            return f"Arquivo {self.completed} de {self.total} concluído(s)"
        return f"{self.completed} de {self.total} arquivo(s) concluído(s)"

    @property
    def value(self) -> float:
        """Devolve a fração concluída entre 0 e 1."""
        if self.total <= 0:
            return 0.0
        return min(max(self.completed / self.total, 0.0), 1.0)


class CancelToken:
    """Pedido cooperativo de parada: só vale no próximo ponto de checagem."""

    __slots__ = ("_callbacks", "_cancelled", "_lock")

    def __init__(self) -> None:
        self._cancelled = False
        self._callbacks: list[Callable[[], None]] = []
        self._lock = threading.Lock()

    @property
    def cancelled(self) -> bool:
        """Diz se o usuário já pediu para cancelar."""
        return self._cancelled

    def cancel(self) -> None:
        """Registra o pedido; a execução para ao terminar o item atual."""
        with self._lock:
            if self._cancelled:
                return
            self._cancelled = True
            callbacks, self._callbacks = self._callbacks, []
        for callback in callbacks:
            callback()

    def on_cancel(self, callback: Callable[[], None]) -> Callable[[], None]:
        """Chama `callback` no cancelamento e devolve quem o desregistra.

        Serve para acordar uma espera bloqueada. Se já houve cancelamento, a
        chamada é imediata.
        """
        with self._lock:
            if not self._cancelled:
                self._callbacks.append(callback)
                return lambda: self._discard(callback)
        callback()
        return lambda: None

    def _discard(self, callback: Callable[[], None]) -> None:
        with self._lock:
            if callback in self._callbacks:
                self._callbacks.remove(callback)


class NullReporter:
    """Ignora os marcos de progresso (testes e execução síncrona)."""

    def start(self, total: int) -> None:
        """Marca o início de uma execução."""

    def file_started(self, name: str) -> None:
        """Marca o início do processamento de um arquivo."""

    def file_done(self, name: str = "") -> None:
        """Marca o fim do processamento de um arquivo."""

    def log(self, lines: Iterable[str] | str) -> None:
        """Ignora linhas de log no caminho síncrono."""

    def stage(self, text: str) -> None:
        """Ignora a etapa atual no caminho síncrono."""

    def note(self, log: RunLog, text: str) -> None:
        """Acrescenta a etapa ao log mesmo sem um painel conectado."""
        log.info(text)

    def finish(self) -> None:
        """Marca o fim da execução."""


class ProgressReporter(NullReporter):
    """Converte os marcos em `ProgressEvent` e entrega ao callback."""

    def __init__(
        self,
        emit: ProgressHandler | None = None,
        *,
        on_error: ErrorHandler | None = None,
    ) -> None:
        self._emit = emit
        self._on_error = on_error
        self._total = 0
        self._completed = 0

    @property
    def total(self) -> int:
        """Devolve quantos arquivos foram declarados no início."""
        return self._total

    @property
    def completed(self) -> int:
        """Devolve quantos arquivos foram concluídos até agora."""
        return self._completed

    def start(self, total: int) -> None:
        """Reinicia a contagem para uma execução com `total` arquivos."""
        self._total = max(int(total), 0)
        self._completed = 0
        self._send("start")

    def file_started(self, name: str) -> None:
        """Emite o arquivo atual, contando a partir de um."""
        index = min(self._completed + 1, self._total)
        self._send("file_started", index=index, name=name)

    def file_done(self, name: str = "") -> None:
        """Acrescenta um arquivo concluído, sem passar do total."""
        if self._total:
            self._completed = min(self._completed + 1, self._total)
        self._send("file_done", name=name)

    def log(self, lines: Iterable[str] | str) -> None:
        """Emite linhas de log já formatadas, sem dados de célula."""
        if isinstance(lines, str):
            lines = [lines]
        for line in lines:
            self._send("log", line=str(line))

    def stage(self, text: str) -> None:
        """Emite a etapa atual; a barra continua no arquivo em andamento."""
        self._send("stage", line=text)

    def note(self, log: RunLog, text: str) -> None:
        """Registra a etapa no log canônico e a mostra ao vivo."""
        log.info(text)
        self.stage(text)

    def finish(self) -> None:
        """Emite o encerramento com a contagem real."""
        self._send("finish")

    def _send(
        self,
        kind: ProgressKind,
        *,
        index: int = 0,
        name: str = "",
        line: str = "",
    ) -> None:
        if self._emit is None:
            return
        event = ProgressEvent(
            kind=kind,
            total=self._total,
            completed=self._completed,
            index=index,
            name=name,
            line=line,
        )
        try:
            self._emit(event)
        except Exception as error:  # progresso nunca derruba a execução
            if self._on_error is not None:
                detail = f"Progresso indisponível: {type(error).__name__}: {error}"
                with contextlib.suppress(Exception):
                    self._on_error(detail)

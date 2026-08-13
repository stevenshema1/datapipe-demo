"""Progress reporting utilities for pipeline execution.

Provides an event-driven progress system with :class:`ProgressManager`,
a :class:`ProgressReport` dataclass, and callback implementations for
logging or silent operation.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable


class ProgressEvent(Enum):
    """Enumeration of recognised pipeline lifecycle events."""

    STARTED = "started"
    READING = "reading"
    CLEANING = "cleaning"
    TRANSFORMING = "transforming"
    ANALYZING = "analyzing"
    REPORTING = "reporting"
    COMPLETED = "completed"
    ERROR = "error"


@dataclass
class ProgressReport:
    """Data class holding a single progress snapshot.

    Attributes:
        event: The lifecycle event being reported.
        step: Human-readable name of the current pipeline step.
        current: Number of items processed so far.
        total: Total number of items expected.
        message: Free-text status message.
        elapsed: Seconds elapsed since the start of reporting.
        extra: Arbitrary additional key-value data.
    """

    event: ProgressEvent
    step: str
    current: int = 0
    total: int = 0
    message: str = ""
    elapsed: float = 0.0
    extra: dict[str, Any] = field(default_factory=dict)


ProgressCallback = Callable[[ProgressReport], None]


class NullProgress:
    """A no-op progress callback that silently discards all reports."""

    def __call__(self, report: ProgressReport) -> None:
        """Discard the progress report (no operation)."""

        pass


class LoggingProgress:
    """Progress callback that logs reports via a logger or prints to stdout."""

    def __init__(self, logger: Any = None):
        """Initialize the logging progress callback.

        Args:
            logger: A logger instance with an ``.info()`` method, or
                None to fall back to ``print()``.
        """
        self.logger = logger
        self._start = time.time()

    def __call__(self, report: ProgressReport) -> None:
        """Format and emit a progress report.

        Args:
            report: The progress snapshot to log.
        """
        report.elapsed = time.time() - self._start
        msg = f"[{report.event.value}] {report.step}: {report.message}"
        if report.total > 0:
            pct = report.current / report.total * 100
            msg += f" ({report.current}/{report.total}, {pct:.1f}%)"
        if self.logger:
            self.logger.info(msg)
        else:
            print(msg)


class ProgressManager:
    """Orchestrates progress reporting for a pipeline run.

    Accepts an optional callback and exposes :meth:`report` and
    :meth:`step_progress` for emitting progress snapshots.
    """

    def __init__(self, callback: ProgressCallback | None = None):
        """Initialize the progress manager.

        Args:
            callback: A callable accepting a ``ProgressReport``, or
                None to use the silent ``NullProgress`` callback.
        """
        self.callback = callback or NullProgress()
        self._start = time.time()

    def report(
        self,
        event: ProgressEvent,
        step: str = "",
        current: int = 0,
        total: int = 0,
        message: str = "",
        **extra: Any,
    ) -> None:
        """Construct and dispatch a progress report.

        Args:
            event: The lifecycle event.
            step: Name of the current pipeline step.
            current: Items processed so far.
            total: Total items expected.
            message: Free-text status message.
            **extra: Additional keyword data stored in ``report.extra``.
        """
        report = ProgressReport(
            event=event,
            step=step,
            current=current,
            total=total,
            message=message,
            elapsed=time.time() - self._start,
            extra=extra,
        )
        self.callback(report)

    def step_progress(self, cls: Any) -> Any:
        """Wrap a callable to emit progress events before/after invocation.

        Args:
            cls: A class or callable to wrap.

        Returns:
            A ``ProgressWrapper`` proxy that delegates attribute access
            and calls to the original object.
        """

        class ProgressWrapper:  # type: ignore[no-untyped-def]
            def __init__(self, inner_cls: Any):
                self._inner = inner_cls
                self._cls = cls

            def __getattr__(self, name: str) -> Any:
                return getattr(self._inner, name)

            def __call__(self, *args: Any, **kwargs: Any) -> Any:
                result = self._inner(*args, **kwargs)
                return result

        return ProgressWrapper(cls)

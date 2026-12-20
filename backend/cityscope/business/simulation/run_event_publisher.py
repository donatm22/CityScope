import logging
from threading import Lock

from .run_info import RunInfo
from .run_status import RunStatus
from .simulation_run_listener import SimulationRunListener

logger = logging.getLogger(__name__)


class RunEventPublisher:
    def __init__(self) -> None:
        self._listeners: list[SimulationRunListener] = []
        self._lock = Lock()

    def subscribe(self, listener: SimulationRunListener) -> None:
        if not callable(getattr(listener, "on_run_finished", None)):
            raise TypeError("Listener must implement on_run_finished")
        with self._lock:
            if listener not in self._listeners:
                self._listeners.append(listener)

    def publish_finished(self, run: RunInfo) -> None:
        if run.status not in (
            RunStatus.COMPLETED,
            RunStatus.CANCELLED,
            RunStatus.FAILED,
        ):
            raise ValueError("Only finished runs can be published")
        with self._lock:
            listeners = tuple(self._listeners)
        for listener in listeners:
            try:
                listener.on_run_finished(run)
            except Exception:
                logger.exception("Listener failed for run %s", run.run_id)

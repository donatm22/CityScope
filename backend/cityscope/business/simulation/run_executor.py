import logging
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Event, Lock
from typing import Protocol

from .run_event_publisher import RunEventPublisher
from .run_status import RunStatus
from .simulation_engine import SimulationEngine, run_simulation
from .simulation_run import SimulationRun
from .sumo_input_builder import SumoInputBuilder
from .sumo_traci_engine import SumoTraciEngine

logger = logging.getLogger(__name__)


class RunStore(Protocol):
    def save(self, record: SimulationRun) -> None: ...


class RunExecutor:
    def __init__(
        self,
        repository: RunStore,
        publisher: RunEventPublisher,
        network_file: Path,
        runs_dir: Path,
        engine_factory: Callable[[], SimulationEngine] = SumoTraciEngine,
    ) -> None:
        self._repository = repository
        self._publisher = publisher
        self._network_file = network_file
        self._runs_dir = runs_dir
        self._engine_factory = engine_factory
        self._pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix="simulation")
        self._jobs: dict[str, tuple[SimulationRun, Event]] = {}
        self._lock = Lock()
        self._closed = False

    def execute(self, run: SimulationRun) -> None:
        with self._lock:
            if self._closed:
                raise RuntimeError("Executor is closed")
            if run.status != RunStatus.QUEUED or run.run_id in self._jobs:
                raise ValueError("Expected a new queued run")
            if (
                not run.run_id
                or Path(run.run_id).name != run.run_id
                or run.run_id == ".."
            ):
                raise ValueError("Invalid run ID")
            if not run.version:
                self._repository.save(run)
            cancel = Event()
            self._jobs[run.run_id] = (run, cancel)
            self._pool.submit(self._execute, run, cancel)

    def cancel(self, run_id: str) -> bool:
        with self._lock:
            job = self._jobs.get(run_id)
            if job is None:
                return False
            run, cancel = job
            if run.status == RunStatus.RUNNING:
                cancel.set()
                return True
            if run.status != RunStatus.QUEUED:
                return False
            run.cancel()
            self._repository.save(run)
            del self._jobs[run_id]
        self._publisher.publish_finished(run.to_run_info())
        return True

    def _execute(self, run: SimulationRun, cancel: Event) -> None:
        def progress(seconds: int) -> None:
            run.update_progress(seconds)
            self._repository.save(run)

        try:
            with self._lock:
                if run.status == RunStatus.CANCELLED:
                    return
                run.prepare()
            self._repository.save(run)
            bundle = SumoInputBuilder.from_snapshot(
                run.snapshot, self._network_file, self._runs_dir / run.run_id
            ).build()
            engine = self._engine_factory()
            with self._lock:
                run.start_running()
            self._repository.save(run)
            run_simulation(engine, bundle, run.snapshot.duration_s, progress, cancel)
            with self._lock:
                if cancel.is_set():
                    run.cancel()
                else:
                    run.complete()
        except Exception as error:
            logger.exception("Simulation %s failed", run.run_id)
            with self._lock:
                run.fail(str(error).strip() or type(error).__name__)
        finally:
            with self._lock:
                self._jobs.pop(run.run_id, None)
        self._repository.save(run)
        self._publisher.publish_finished(run.to_run_info())

    def shutdown(self) -> None:
        with self._lock:
            self._closed = True
        self._pool.shutdown()

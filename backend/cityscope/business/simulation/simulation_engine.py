from collections.abc import Callable
from threading import Event
from typing import Protocol

from .sumo_input_builder import SumoInputBundle


class SimulationEngine(Protocol):
    def start(self, bundle: SumoInputBundle) -> None: ...

    def step(self) -> int: ...

    def close(self) -> None: ...


def run_simulation(
    engine: SimulationEngine,
    bundle: SumoInputBundle,
    duration_s: int,
    on_progress: Callable[[int], None],
    cancel: Event | None = None,
) -> bool:
    if duration_s <= 0:
        raise ValueError("Simulation duration must be positive")
    if cancel is not None and cancel.is_set():
        return False

    engine.start(bundle)
    try:
        elapsed = 0
        while elapsed < duration_s:
            if cancel is not None and cancel.is_set():
                return False
            current = engine.step()
            if current <= elapsed or current > duration_s:
                raise RuntimeError("Unexpected simulation time")
            if current // 10 > elapsed // 10 or current == duration_s:
                on_progress(current)
            elapsed = current
        return True
    finally:
        engine.close()

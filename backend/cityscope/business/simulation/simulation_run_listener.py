from typing import Protocol

from .run_info import RunInfo


class SimulationRunListener(Protocol):
    def on_run_finished(self, run: RunInfo) -> None: ...

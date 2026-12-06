from dataclasses import dataclass
from datetime import datetime

from .run_status import RunStatus


@dataclass(frozen=True)
class RunInfo:
    run_id: str
    scenario_id: int
    status: RunStatus
    network_id: str
    duration_s: int
    random_seed: int
    flows_hash: str
    started_at: datetime | None = None
    finished_at: datetime | None = None
    simulated_time_s: float = 0.0

import hashlib
import json
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from uuid import uuid4

from cityscope.business.scenarios import ScenarioSnapshot

from .run_info import RunInfo
from .run_status import CANCELLABLE_STATUSES, RunStatus


@dataclass
class SimulationRun:
    snapshot: ScenarioSnapshot
    network_id: str
    run_id: str = field(default_factory=lambda: uuid4().hex)
    status: RunStatus = RunStatus.QUEUED
    simulated_time_s: float = 0.0
    requested_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    started_at: datetime | None = None
    finished_at: datetime | None = None
    failure_reason: str | None = None
    version: int = 0

    def _require(self, *allowed: RunStatus) -> None:
        if self.status not in allowed:
            raise ValueError(f"Invalid operation for run in {self.status}")

    def prepare(self) -> None:
        self._require(RunStatus.QUEUED)
        self.status = RunStatus.PREPARING

    def start_running(self) -> None:
        self._require(RunStatus.PREPARING)
        self.started_at = datetime.now(UTC)
        self.status = RunStatus.RUNNING

    def update_progress(self, simulated_time_s: float) -> None:
        self._require(RunStatus.RUNNING)
        if not self.simulated_time_s <= simulated_time_s <= self.snapshot.duration_s:
            raise ValueError("Progress must increase within the simulation duration")
        self.simulated_time_s = simulated_time_s

    def complete(self) -> None:
        self._require(RunStatus.RUNNING)
        self.simulated_time_s = self.snapshot.duration_s
        self.finished_at = datetime.now(UTC)
        self.status = RunStatus.COMPLETED

    def cancel(self) -> None:
        self._require(*CANCELLABLE_STATUSES)
        self.finished_at = datetime.now(UTC)
        self.status = RunStatus.CANCELLED

    def fail(self, reason: str) -> None:
        self._require(RunStatus.PREPARING, RunStatus.RUNNING)
        if not reason.strip():
            raise ValueError("A failure reason is required")
        self.failure_reason = reason
        self.finished_at = datetime.now(UTC)
        self.status = RunStatus.FAILED

    def to_run_info(self) -> RunInfo:
        flows = [asdict(flow) for flow in self.snapshot.traffic_flows]
        encoded = json.dumps(flows, sort_keys=True, separators=(",", ":")).encode()
        return RunInfo(
            run_id=self.run_id,
            scenario_id=self.snapshot.scenario_id,
            status=self.status,
            network_id=self.network_id,
            duration_s=self.snapshot.duration_s,
            random_seed=self.snapshot.seed,
            flows_hash=hashlib.sha256(encoded).hexdigest(),
            started_at=self.started_at,
            finished_at=self.finished_at,
            simulated_time_s=self.simulated_time_s,
        )

from collections.abc import Iterable

from .restriction import Restriction
from .scenario_errors import ScenarioArchivedError
from .scenario_snapshot import ScenarioSnapshot
from .scenario_status import ScenarioStatus
from .traffic_flow import TrafficFlow

DEFAULT_DURATION_S = 900


class Scenario:
    """A traffic scenario that the user edits, validates and archives.

    Every change returns the scenario to DRAFT, so a READY scenario is always
    the one that was validated. An ARCHIVED scenario can only be read.
    """

    def __init__(
        self,
        name: str,
        duration_s: int = DEFAULT_DURATION_S,
        random_seed: int = 0,
        traffic_flows: Iterable[TrafficFlow] = (),
        restrictions: Iterable[Restriction] = (),
        status: ScenarioStatus = ScenarioStatus.DRAFT,
        id: int | None = None,
        version: int = 0,
    ) -> None:
        self._name = name
        self._duration_s = duration_s
        self._random_seed = random_seed
        self._traffic_flows = list(traffic_flows)
        self._restrictions = list(restrictions)
        self._status = status
        self._id = id
        self._version = version

    @property
    def id(self) -> int | None:
        """The database id, or ``None`` until the scenario is saved."""

        return self._id

    @property
    def version(self) -> int:
        """How many times the scenario was saved."""

        return self._version

    @property
    def name(self) -> str:
        return self._name

    @property
    def duration_s(self) -> int:
        return self._duration_s

    @property
    def random_seed(self) -> int:
        return self._random_seed

    @property
    def status(self) -> ScenarioStatus:
        return self._status

    @property
    def traffic_flows(self) -> tuple[TrafficFlow, ...]:
        return tuple(self._traffic_flows)

    @property
    def restrictions(self) -> tuple[Restriction, ...]:
        return tuple(self._restrictions)

    def change_details(self, name: str, duration_s: int, random_seed: int) -> None:
        self.mark_draft()
        self._name = name
        self._duration_s = duration_s
        self._random_seed = random_seed

    def replace_content(
        self, flows: Iterable[TrafficFlow], restrictions: Iterable[Restriction]
    ) -> None:
        self.mark_draft()
        self._traffic_flows = list(flows)
        self._restrictions = list(restrictions)

    def add_flow(self, flow: TrafficFlow) -> None:
        self.mark_draft()
        self._traffic_flows.append(flow)

    def remove_flow(self, index: int) -> None:
        _require_index(index, self._traffic_flows, "traffic flow")
        self.mark_draft()
        del self._traffic_flows[index]

    def add_restriction(self, restriction: Restriction) -> None:
        self.mark_draft()
        self._restrictions.append(restriction)

    def remove_restriction(self, index: int) -> None:
        _require_index(index, self._restrictions, "restriction")
        self.mark_draft()
        del self._restrictions[index]

    def mark_draft(self) -> None:
        self._require_not_archived()
        self._status = ScenarioStatus.DRAFT

    def mark_ready(self) -> None:
        """Allow simulations. Call it only after a validation without errors."""

        self._require_not_archived()
        self._status = ScenarioStatus.READY

    def archive(self) -> None:
        self._require_not_archived()
        self._status = ScenarioStatus.ARCHIVED

    def mark_saved(self, id: int, version: int) -> None:
        """Remember the id and version that the repository stored."""

        self._id = id
        self._version = version

    def to_snapshot(self) -> ScenarioSnapshot:
        """Return an immutable copy for a simulation.

        Raises:
            ValueError: If the scenario is not saved or is not READY.
        """

        if self._id is None or self._status is not ScenarioStatus.READY:
            raise ValueError(f"Scenario {self._id} is not READY")
        return ScenarioSnapshot(
            scenario_id=self._id,
            name=self._name,
            duration_s=self._duration_s,
            seed=self._random_seed,
            traffic_flows=self.traffic_flows,
            restrictions=self.restrictions,
        )

    def _require_not_archived(self) -> None:
        if self._status is ScenarioStatus.ARCHIVED:
            raise ScenarioArchivedError(f"Scenario {self._id} is ARCHIVED")


def _require_index(index: int, items: list, kind: str) -> None:
    # Python would accept -1 and remove the last item.
    if not 0 <= index < len(items):
        raise ValueError(f"Unknown {kind}: {index}")

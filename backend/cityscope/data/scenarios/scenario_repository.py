import sqlite3
from collections.abc import Callable, Iterator
from contextlib import closing, contextmanager

from pydantic import TypeAdapter

from cityscope.business.scenarios.restriction_factory import (
    RestrictionFactory,
    RestrictionSpec,
)
from cityscope.business.scenarios.scenario import Scenario
from cityscope.business.scenarios.scenario_errors import ScenarioConflictError
from cityscope.business.scenarios.scenario_status import ScenarioStatus
from cityscope.business.scenarios.traffic_flow import TrafficFlow

_SCHEMA = """
CREATE TABLE IF NOT EXISTS scenarios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    version INTEGER NOT NULL,
    name TEXT NOT NULL,
    duration_s INTEGER NOT NULL,
    random_seed INTEGER NOT NULL,
    status TEXT NOT NULL,
    traffic_flows TEXT NOT NULL,
    restrictions TEXT NOT NULL
)
"""

_SELECT = """
SELECT id, version, name, duration_s, random_seed, status,
       traffic_flows, restrictions
FROM scenarios
"""

_flows_adapter = TypeAdapter(tuple[TrafficFlow, ...])
_specs_adapter = TypeAdapter(tuple[RestrictionSpec, ...])


class ScenarioRepository:
    """Stores scenarios in SQLite, with their flows and restrictions as JSON."""

    def __init__(self, connect: Callable[[], sqlite3.Connection]) -> None:
        self._connect = connect
        self._factory = RestrictionFactory()

    def create_tables(self) -> None:
        with self._transaction() as connection:
            connection.execute(_SCHEMA)

    def save(self, scenario: Scenario) -> None:
        """Insert a new scenario and give it an id, or update a saved one.

        Raises:
            RuntimeError: If the scenario was saved by another request after it
                was read, so that one change cannot overwrite another.
        """

        version = scenario.version + 1
        specs = tuple(self._factory.to_spec(item) for item in scenario.restrictions)
        values = (
            version,
            scenario.name,
            scenario.duration_s,
            scenario.random_seed,
            scenario.status.value,
            _flows_adapter.dump_json(scenario.traffic_flows).decode(),
            _specs_adapter.dump_json(specs).decode(),
        )
        with self._transaction() as connection:
            if scenario.id is None:
                cursor = connection.execute(
                    """
                    INSERT INTO scenarios
                        (version, name, duration_s, random_seed, status,
                         traffic_flows, restrictions)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    values,
                )
                scenario_id = cursor.lastrowid
            else:
                scenario_id = scenario.id
                cursor = connection.execute(
                    """
                    UPDATE scenarios SET
                        version = ?, name = ?, duration_s = ?, random_seed = ?,
                        status = ?, traffic_flows = ?, restrictions = ?
                    WHERE id = ? AND version = ?
                    """,
                    (*values, scenario_id, scenario.version),
                )
                if cursor.rowcount != 1:
                    raise ScenarioConflictError(
                        f"Scenario {scenario_id} was already changed"
                    )
        scenario.mark_saved(scenario_id, version)

    def find_by_id(self, scenario_id: int) -> Scenario | None:
        with self._transaction() as connection:
            row = connection.execute(
                f"{_SELECT} WHERE id = ?", (scenario_id,)
            ).fetchone()
        return None if row is None else self._to_scenario(row)

    def find_all(self) -> list[Scenario]:
        """Return every scenario, the oldest first."""

        with self._transaction() as connection:
            rows = connection.execute(f"{_SELECT} ORDER BY id").fetchall()
        return [self._to_scenario(row) for row in rows]

    def _to_scenario(self, row: tuple) -> Scenario:
        scenario_id, version, name, duration_s, seed, status, flows, specs = row
        return Scenario(
            name=name,
            duration_s=duration_s,
            random_seed=seed,
            traffic_flows=_flows_adapter.validate_json(flows),
            restrictions=[
                self._factory.create(spec) for spec in _specs_adapter.validate_json(specs)
            ],
            status=ScenarioStatus(status),
            id=scenario_id,
            version=version,
        )

    @contextmanager
    def _transaction(self) -> Iterator[sqlite3.Connection]:
        with closing(self._connect()) as connection, connection:
            yield connection

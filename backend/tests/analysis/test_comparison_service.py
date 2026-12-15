from dataclasses import replace

import pytest
from fakes import FakeScenarioProvider, FakeSimulationResultsProvider

from cityscope.business.analysis import AnalysisService, ComparisonService
from cityscope.business.analysis.comparability import Comparability
from cityscope.business.scenarios import ScenarioSnapshot
from cityscope.business.simulation import RunInfo, RunStatus, TripRecord
from cityscope.data.analysis import AnalysisRepository

BASELINE = RunInfo("base", 1, RunStatus.COMPLETED, "prishtina", 900, 42, "abc")
VARIANT = replace(BASELINE, run_id="variant", scenario_id=2)


def make_trip(time_s: float, segment_times: list[tuple[str, float]]) -> TripRecord:
    return TripRecord("v", "CAR", 0, time_s, 1000, time_s, 0, 0, True, segment_times)


BASELINE_TRIPS = [make_trip(100, [("detour", 10.0), ("other", 5.0), ("closed", 8.0)])]
VARIANT_TRIPS = [make_trip(125, [("detour", 40.0), ("other", 4.0)])]


def make_service(
    repository: AnalysisRepository,
    variant: RunInfo = VARIANT,
    baseline_trips: list[TripRecord] = BASELINE_TRIPS,
) -> ComparisonService:
    scenarios = FakeScenarioProvider()
    scenarios.add_scenario(ScenarioSnapshot(1, "Trafiku normal", 900, 42, (), ()))
    scenarios.add_scenario(ScenarioSnapshot(2, "Mbyllja", 900, 42, (), ()))
    results = FakeSimulationResultsProvider()
    results.add_run(BASELINE, baseline_trips)
    results.add_run(variant, VARIANT_TRIPS)
    analysis = AnalysisService(results, repository)
    analysis.analyze_run(BASELINE.run_id)
    analysis.analyze_run(variant.run_id)
    return ComparisonService(analysis, results, scenarios, repository)


def test_comparison_has_the_differences_and_is_saved(
    repository: AnalysisRepository,
) -> None:
    comparison = make_service(repository).compare("base", "variant")

    assert comparison.title == "Trafiku normal / Mbyllja"
    assert comparison.comparability is Comparability.FULL
    assert comparison.deltas == {
        "average_speed_kmh": pytest.approx(-7.2),
        "average_travel_time_s": pytest.approx(25.0),
    }
    assert comparison.percent_change("average_speed_kmh") == pytest.approx(-20.0)
    assert comparison.id is not None
    assert repository.find_comparison(comparison.id) == comparison


def test_segments_missing_from_one_run_are_left_out(
    repository: AnalysisRepository,
) -> None:
    comparison = make_service(repository).compare("base", "variant")

    assert comparison.segment_deltas == {"detour": 30.0, "other": -1.0}
    assert comparison.most_affected_segments(5) == ["detour"]


@pytest.mark.parametrize(
    "variant",
    [replace(VARIANT, random_seed=7), replace(VARIANT, flows_hash="other")],
)
def test_different_seed_or_flows_give_a_warning(
    repository: AnalysisRepository, variant: RunInfo
) -> None:
    comparison = make_service(repository, variant).compare("base", "variant")

    assert comparison.comparability is Comparability.WITH_WARNINGS


@pytest.mark.parametrize(
    "variant",
    [replace(VARIANT, network_id="other"), replace(VARIANT, duration_s=600)],
)
def test_different_network_or_duration_is_rejected(
    repository: AnalysisRepository, variant: RunInfo
) -> None:
    service = make_service(repository, variant)

    with pytest.raises(ValueError):
        service.compare("base", "variant")
    assert repository.find_comparison(1) is None


def test_both_runs_need_a_report(repository: AnalysisRepository) -> None:
    results = FakeSimulationResultsProvider()
    results.add_run(BASELINE, BASELINE_TRIPS)
    results.add_run(VARIANT, VARIANT_TRIPS)
    analysis = AnalysisService(results, repository)
    analysis.analyze_run("base")
    service = ComparisonService(analysis, results, FakeScenarioProvider(), repository)

    with pytest.raises(ValueError, match="variant"):
        service.compare("base", "variant")


def test_csv_has_one_row_for_each_kpi(repository: AnalysisRepository) -> None:
    service = make_service(repository)
    comparison = service.compare("base", "variant")
    assert comparison.id is not None

    lines = service.export(comparison.id, "csv").decode("utf-8").splitlines()

    assert lines[0] == "kpi,baseline,variant,delta,delta_percent"
    assert len(lines) == 3
    assert lines[2] == "average_travel_time_s,100.0,125.0,25.0,25.0"


def test_csv_percent_is_empty_when_the_baseline_is_zero(
    repository: AnalysisRepository,
) -> None:
    service = make_service(repository, baseline_trips=[])
    comparison = service.compare("base", "variant")
    assert comparison.id is not None

    lines = service.export(comparison.id, "csv").decode("utf-8").splitlines()

    assert lines[2] == "average_travel_time_s,0.0,125.0,125.0,"


def test_export_rejects_unknown_comparisons_and_formats(
    repository: AnalysisRepository,
) -> None:
    service = make_service(repository)
    comparison = service.compare("base", "variant")
    assert comparison.id is not None

    with pytest.raises(ValueError):
        service.export(999, "csv")
    with pytest.raises(ValueError):
        service.export(comparison.id, "pdf")

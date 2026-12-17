from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime

from cityscope.business.analysis.analysis_status import AnalysisStatus
from cityscope.business.analysis.comparability import Comparability
from cityscope.business.analysis.kpi_report import KpiReport
from cityscope.business.analysis.scenario_comparison import ScenarioComparison
from cityscope.data.analysis import AnalysisRepository


def make_report(run_id: str, speed: float = 31.7) -> KpiReport:
    return KpiReport(
        run_id,
        AnalysisStatus.AVAILABLE,
        {"average_speed_kmh": speed},
        {"edge-1": 0.1 + 0.2},
    )


def test_report_is_read_back_unchanged(repository: AnalysisRepository) -> None:
    report = make_report("run-1")
    repository.save_report(report)

    assert repository.find_report("run-1") == report


def test_saving_again_replaces_the_report(repository: AnalysisRepository) -> None:
    repository.save_report(KpiReport("run-1", AnalysisStatus.COMPUTING))
    report = make_report("run-1")
    repository.save_report(report)

    assert repository.find_report("run-1") == report


def test_statuses_are_listed_from_the_newest(repository: AnalysisRepository) -> None:
    for day, status in ((1, AnalysisStatus.FAILED), (2, AnalysisStatus.AVAILABLE)):
        created_at = datetime(2026, 12, day, tzinfo=UTC)
        repository.save_report(KpiReport(f"run-{day}", status, {}, {}, created_at))

    assert repository.list_statuses() == [
        ("run-2", AnalysisStatus.AVAILABLE),
        ("run-1", AnalysisStatus.FAILED),
    ]


def test_comparison_gets_an_id_and_is_read_back(
    repository: AnalysisRepository,
) -> None:
    baseline, variant = make_report("run-1"), make_report("run-2", 20.0)
    repository.save_report(baseline)
    repository.save_report(variant)
    comparison = ScenarioComparison(
        title="Trafiku normal / Mbyllja",
        comparability=Comparability.WITH_WARNINGS,
        baseline=baseline,
        variant=variant,
        deltas={"average_speed_kmh": -11.7},
        segment_deltas={"edge-1": 2.5},
    )

    first = repository.save_comparison(comparison)
    second = repository.save_comparison(comparison)

    assert first.id is not None
    assert first.id != second.id
    assert repository.find_comparison(first.id) == first


def test_missing_rows_are_none(repository: AnalysisRepository) -> None:
    assert repository.find_report("run-1") is None
    assert repository.find_comparison(1) is None


def test_creating_tables_twice_keeps_the_data(repository: AnalysisRepository) -> None:
    repository.save_report(make_report("run-1"))
    repository.create_tables()

    assert repository.find_report("run-1") is not None


def test_report_saved_on_another_thread_can_be_read(
    repository: AnalysisRepository,
) -> None:
    report = make_report("run-1")
    with ThreadPoolExecutor(max_workers=1) as executor:
        executor.submit(repository.save_report, report).result()

    assert repository.find_report("run-1") == report

import shutil

import pytest
import sumolib

from cityscope.business.common.road_network import Period
from cityscope.data.database import BACKEND_DIR
from cityscope.traffic_estimate import TrafficEstimator


@pytest.fixture(scope="module")
def estimator() -> TrafficEstimator:
    if not shutil.which(sumolib.checkBinary("duarouter")):
        pytest.skip("SUMO is not installed")
    return TrafficEstimator(BACKEND_DIR / "network/prishtina.net.xml")


def test_every_counted_street_has_both_directions(estimator):
    for period in Period:
        targets = estimator.targets(period)

        streets = {target.street for target in targets}
        assert len(streets) == 12
        for street in streets:
            directions = {item.inbound for item in targets if item.street == street}
            assert directions == {True, False}


def test_rush_hours_have_more_traffic_than_midday(estimator):
    totals = {period: 0 for period in Period}
    for route in estimator.estimate():
        assert len(route["segment_ids"]) > 1
        for period in Period:
            totals[period] += route["vehicles_per_hour"][period]

    assert totals[Period.MORNING] > totals[Period.MIDDAY]
    assert totals[Period.EVENING] > totals[Period.MIDDAY]

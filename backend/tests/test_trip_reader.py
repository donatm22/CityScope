from cityscope.business.simulation.trip_reader import iter_trips
from cityscope.business.simulation.trip_record import TripRecord


def test_read_finished_and_unfinished_trips(tmp_path):
    path = tmp_path / "tripinfo.xml"
    path.write_text(
        """<tripinfos>
        <tripinfo id="1" vType="BUS" depart="1.5" arrival="8" routeLength="34.5"
                  duration="6.5" timeLoss="1.2" waitingTime="1" vaporized=""/>
        <tripinfo id="2" vType="CAR" depart="3" arrival="-1" routeLength="12"
                  duration="5" timeLoss="2" waitingTime="0"/>
    </tripinfos>""",
        encoding="utf-8",
    )
    assert list(iter_trips(path)) == [
        TripRecord("1", "BUS", 1.5, 8, 34.5, 6.5, 1.2, 1, True),
        TripRecord("2", "CAR", 3, None, 12, 5, 2, 0, False),
    ]


def test_empty_demand_has_no_trip_records(tmp_path):
    path = tmp_path / "tripinfo.xml"
    path.write_text("<tripinfos/>", encoding="utf-8")
    assert list(iter_trips(path)) == []

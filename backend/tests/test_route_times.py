import pytest

from cityscope.business.simulation.route_times import read_route_times


def test_route_times_include_partial_edge_but_skip_unvisited_edges(tmp_path):
    path = tmp_path / "routes.xml"
    path.write_text(
        """<routes>
        <vehicle id="1" depart="10"><route edges="a b a" exitTimes="17 26.5 34"/></vehicle>
        <vehicle id="2" depart="30"><route edges="a b c" exitTimes="38 -1 -1"/></vehicle>
        <vehicle id="3" depart="40"><route edges="a b" exitTimes="-1 -1"/></vehicle>
    </routes>""",
        encoding="utf-8",
    )
    assert read_route_times(path, 45) == {
        "1": [("a", 7), ("b", 9.5), ("a", 7.5)],
        "2": [("a", 8), ("b", 7)],
        "3": [("a", 5)],
    }


@pytest.mark.parametrize("exits", ["5", "10 9", "12 60"])
def test_invalid_exit_times(tmp_path, exits):
    path = tmp_path / "routes.xml"
    path.write_text(
        f'''<routes><vehicle id="1" depart="0">
        <route edges="a b" exitTimes="{exits}"/></vehicle></routes>''',
        encoding="utf-8",
    )
    with pytest.raises(ValueError):
        read_route_times(path, 45)

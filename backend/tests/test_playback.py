from pathlib import Path

import pytest

from cityscope.business.simulation.playback import read_playback

STEPS = 50


@pytest.fixture
def positions(tmp_path: Path) -> Path:
    """Positions from SUMO: one more vehicle every second, and none at the start."""

    lines = ['<?xml version="1.0" encoding="UTF-8"?>', "<fcd-export>"]
    for time in range(STEPS):
        lines.append(f'    <timestep time="{time}.00">')
        lines += [
            f'        <vehicle id="car_{number}" x="{time}.50" y="{number}.00"'
            ' angle="90.00" speed="13.50"/>'
            for number in range(time)
        ]
        lines.append("    </timestep>")
    path = tmp_path / "run" / "output" / "positions.xml"
    path.parent.mkdir(parents=True)
    path.write_text("\n".join([*lines, "</fcd-export>"]), encoding="utf-8")
    return path


@pytest.mark.parametrize(
    ("from_s", "to_s"), [(0, 1), (0, STEPS), (1, 3), (27, 31), (STEPS - 1, STEPS)]
)
def test_any_part_of_a_run_can_be_read(positions, from_s, to_s):
    frames = read_playback(positions, from_s, to_s)

    assert [frame.time_s for frame in frames] == list(range(from_s, to_s))
    for frame in frames:
        assert len(frame.vehicles) == frame.time_s
        assert all(vehicle.x == frame.time_s + 0.5 for vehicle in frame.vehicles)


def test_a_part_after_the_last_step_is_empty(positions):
    assert read_playback(positions, STEPS, STEPS + 10) == []

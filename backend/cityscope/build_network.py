"""Build the road network of Prishtina from an OpenStreetMap file.

With SUMO in PATH:

    python -m cityscope.build_network prishtina.osm network/prishtina.net.xml

Then run `cityscope.traffic_estimate`, because the segments can get new IDs.
"""

import argparse
import shutil
import subprocess
import xml.etree.ElementTree as ET
from math import dist
from pathlib import Path
from tempfile import TemporaryDirectory

import sumolib

_AREA = "21.134,42.645,21.174,42.670"
# The offset of the first network, so that old simulations stay in their place.
_OFFSET = ("-512803.81", "-4722498.80")
_TYPE_MAPS = ("osmNetconvert.typ.xml", "osmNetconvertUrbanDe.typ.xml")

# Speeds in m/s. The narrow streets of the neighbourhoods are not a shortcut.
_SIDE_STREET_SPEEDS = {
    "highway.unclassified": "8.33",
    "highway.residential": "8.33",
    "highway.living_street": "5.56",
}

# Wide junctions that OpenStreetMap draws with many small ones: the position and
# the radius in meters. Without this every small one gets its own traffic light.
_WIDE_JUNCTIONS = (
    ((21.1641, 42.6550), 38),
    ((21.1648, 42.6503), 38),
    ((21.1677, 42.6541), 30),
    ((21.1586, 42.6511), 36),
    ((21.1563, 42.6652), 34),
    ((21.1578, 42.6598), 36),
    ((21.1450, 42.6570), 30),
    ((21.1727, 42.6490), 38),
)

_OUTPUT = ("--output.street-names", "--offset.disable-normalization")
_NO_TURNAROUNDS = "--no-turnarounds.except-deadend"
# The green time follows the cars that come, and left turns get their own green.
_LIGHTS = (
    "--tls.rebuild",
    "--tls.default-type",
    "actuated",
    "--tls.min-dur",
    "6",
    "--tls.max-dur",
    "50",
    "--tls.left-green.time",
    "10",
)


def build_network(osm_file: Path, network_file: Path) -> None:
    with TemporaryDirectory() as temp:
        # netconvert splits the list of type files at spaces, so it runs here.
        folder = Path(temp)
        shutil.copy(osm_file, folder / "city.osm")
        maps = Path(sumolib.checkBinary("netconvert")).parent.parent / "data/typemap"
        for name in _TYPE_MAPS:
            shutil.copy(maps / name, folder / name)
        _write_side_streets(folder / "prishtina.typ.xml")

        _netconvert(
            folder,
            "--osm-files",
            "city.osm",
            "--type-files",
            ",".join((*_TYPE_MAPS, "prishtina.typ.xml")),
            "--keep-edges.by-vclass",
            "passenger,bus",
            "--keep-edges.in-geo-boundary",
            _AREA,
            "--remove-edges.isolated",
            "--offset.x",
            _OFFSET[0],
            "--offset.y",
            _OFFSET[1],
            "--junctions.join",
            "--junctions.join-dist",
            "15",
            "--tls.join",
            "--tls.guess-signals",
            "--tls.guess-signals.dist",
            "30",
            "--output-file",
            "streets.net.xml",
        )
        _write_wide_junctions(folder / "streets.net.xml", folder / "joins.nod.xml")
        _netconvert(
            folder,
            "--sumo-net-file",
            "streets.net.xml",
            "--node-files",
            "joins.nod.xml",
            "--output-file",
            "junctions.net.xml",
        )
        _write_left_lanes(folder / "junctions.net.xml", folder / "left.con.xml")
        _netconvert(
            folder,
            "--sumo-net-file",
            "junctions.net.xml",
            "--connection-files",
            "left.con.xml",
            *_LIGHTS,
            "--output-file",
            "city.net.xml",
        )
        network = (folder / "city.net.xml").read_text(encoding="utf-8")
    declaration, body = network.split("\n", 1)
    licence = "<!-- Map data from OpenStreetMap, https://www.openstreetmap.org/copyright -->"
    network_file.write_text(f"{declaration}\n{licence}\n{body}", encoding="utf-8")


def _netconvert(folder: Path, *options: str) -> None:
    subprocess.run(
        [sumolib.checkBinary("netconvert"), *options, *_OUTPUT, _NO_TURNAROUNDS],
        cwd=folder,
        check=True,
    )


def _write_side_streets(path: Path) -> None:
    types = ET.Element("types")
    for name, speed in _SIDE_STREET_SPEEDS.items():
        ET.SubElement(types, "type", id=name, speed=speed)
    ET.ElementTree(types).write(path, encoding="utf-8")


def _write_wide_junctions(network_file: Path, path: Path) -> None:
    net = sumolib.net.readNet(str(network_file))
    nodes = ET.Element("nodes")
    for position, radius in _WIDE_JUNCTIONS:
        center = net.convertLonLat2XY(*position)
        ids = [
            node.getID()
            for node in net.getNodes()
            if dist(node.getCoord(), center) < radius
        ]
        ET.SubElement(nodes, "join", nodes=" ".join(ids))
    ET.ElementTree(nodes).write(path, encoding="utf-8")


def _write_left_lanes(network_file: Path, path: Path) -> None:
    """Keep the left lane before traffic lights for left turns.

    Otherwise one car that waits to turn left stops everybody behind it.
    """

    net = sumolib.net.readNet(str(network_file))
    connections = ET.Element("connections")
    for edge in net.getEdges():
        left_lane = edge.getLaneNumber() - 1
        if left_lane == 0 or edge.getToNode().getType() != "traffic_light":
            continue
        links = [link for group in edge.getOutgoing().values() for link in group]
        left = [link for link in links if link.getFromLane().getIndex() == left_lane]
        others = [link for link in links if link.getFromLane().getIndex() < left_lane]
        if not any(link.getDirection() in ("l", "L") for link in left) or not any(
            link.getDirection() == "s" for link in others
        ):
            continue
        for link in left:
            if link.getDirection() == "s":
                attributes = {
                    "from": edge.getID(),
                    "to": link.getTo().getID(),
                    "fromLane": str(left_lane),
                    "toLane": str(link.getToLane().getIndex()),
                }
                ET.SubElement(connections, "delete", attributes)
    ET.ElementTree(connections).write(path, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the network of Prishtina.")
    parser.add_argument("osm", type=Path)
    parser.add_argument("network", type=Path)
    args = parser.parse_args()
    build_network(args.osm, args.network)


if __name__ == "__main__":
    main()

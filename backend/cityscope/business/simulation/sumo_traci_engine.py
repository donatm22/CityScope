import subprocess

import sumolib
import traci

from .sumo_input_builder import SumoInputBundle


class SumoTraciEngine:
    def __init__(self) -> None:
        self._connection: traci.connection.Connection | None = None
        self._process: subprocess.Popen | None = None

    def start(self, bundle: SumoInputBundle) -> None:
        if self._process is not None:
            raise RuntimeError("SUMO is already running")
        port = sumolib.miscutils.getFreeSocketPort()
        if port is None:
            raise RuntimeError("No free port for TraCI")

        output = bundle.config_file.resolve().parent.parent / "output"
        output.mkdir(exist_ok=True)
        command = [
            sumolib.checkBinary("sumo"),
            "-c",
            str(bundle.config_file.resolve()),
            "--remote-port",
            str(port),
            "--step-length",
            "1",
            "--no-step-log",
            "--tripinfo-output",
            str(output / "tripinfo.xml"),
            "--tripinfo-output.write-unfinished",
            "--vehroute-output",
            str(output / "routes.xml"),
            "--vehroute-output.exit-times",
            "--vehroute-output.last-route",
            "--vehroute-output.write-unfinished",
            "--fcd-output",
            str(output / "positions.xml"),
        ]
        self._process = subprocess.Popen(command)
        try:
            try:
                code = self._process.wait(timeout=0.35)
            except subprocess.TimeoutExpired:
                pass
            else:
                raise RuntimeError(f"SUMO exited before TraCI connected (code {code})")
            self._connection = traci.connect(
                port=port,
                host="127.0.0.1",
                proc=self._process,
                numRetries=30,
                waitBetweenRetries=0.1,
            )
        except BaseException:
            self.close()
            raise

    def step(self) -> int:
        if self._connection is None:
            raise RuntimeError("SUMO is not running")
        self._connection.simulationStep()
        return int(self._connection.simulation.getTime())

    def close(self) -> None:
        connection, process = self._connection, self._process
        self._connection = None
        self._process = None
        if process is None:
            return
        try:
            if connection is not None:
                connection.close(wait=False)
            elif process.poll() is None:
                process.terminate()
        finally:
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()

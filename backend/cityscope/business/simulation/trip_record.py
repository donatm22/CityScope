from dataclasses import dataclass, field


@dataclass(frozen=True)
class TripRecord:
    vehicle_id: str
    vehicle_class: str
    depart_s: float
    arrival_s: float | None
    route_length_m: float
    travel_time_s: float
    time_loss_s: float
    waiting_time_s: float
    finished: bool
    segment_times: list[tuple[str, float]] = field(default_factory=list)

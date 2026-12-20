from enum import StrEnum


class RunStatus(StrEnum):
    QUEUED = "QUEUED"
    PREPARING = "PREPARING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


CANCELLABLE_STATUSES = (RunStatus.QUEUED, RunStatus.RUNNING)

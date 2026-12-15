from enum import StrEnum


class AnalysisStatus(StrEnum):
    PENDING = "PENDING"
    COMPUTING = "COMPUTING"
    AVAILABLE = "AVAILABLE"
    FAILED = "FAILED"

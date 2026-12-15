from enum import StrEnum


class Comparability(StrEnum):
    FULL = "FULL"
    WITH_WARNINGS = "WITH_WARNINGS"
    NOT_COMPARABLE = "NOT_COMPARABLE"

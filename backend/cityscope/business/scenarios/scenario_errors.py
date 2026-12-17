class ScenarioNotFoundError(ValueError):
    """The requested scenario does not exist."""


class ScenarioArchivedError(ValueError):
    """The requested change requires an editable scenario."""


class ScenarioConflictError(RuntimeError):
    """Another request saved the scenario after it was read."""

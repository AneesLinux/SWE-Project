"""Singleton Pattern — BudgetAlertConfig (bonus task 1D).

Problem
-------
The alert thresholds (80 % warning, 100 % exceeded) are read repeatedly
across every request that evaluates a budget.  Creating a fresh config
object on every call wastes memory and risks inconsistency if the
thresholds were ever changed at runtime.

Solution
--------
``BudgetAlertConfig`` is a Singleton: the class keeps exactly one instance
in ``_instance`` and returns it on every subsequent call to ``get_instance()``.
All callers share the same threshold values without passing a config object
around explicitly.

Usage
-----
    cfg = BudgetAlertConfig.get_instance()
    if ratio >= cfg.exceeded_threshold / 100:
        ...
"""


class BudgetAlertConfig:
    """Singleton configuration store for budget-alert thresholds.

    Attributes
    ----------
    warning_threshold : int
        Percentage at which a "approaching limit" warning is raised (default 80).
    exceeded_threshold : int
        Percentage at which a "budget exceeded" alert is raised (default 100).
    """

    _instance = None  # the single shared instance

    def __init__(self):
        self.warning_threshold: int = 80
        self.exceeded_threshold: int = 100

    @classmethod
    def get_instance(cls) -> "BudgetAlertConfig":
        """Return the shared instance, creating it on the first call."""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    @classmethod
    def _reset(cls):
        """Reset the singleton — only for use in unit tests."""
        cls._instance = None

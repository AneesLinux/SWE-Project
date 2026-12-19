"""Singleton Pattern - BudgetAlertConfig (bonus task 1D)

Problem:
    The alert thresholds (80% warning, 100% exceeded) need to be accessed
    from multiple places. We dont want to hardcode them everywhere or create
    a new config object every single time.

Solution (Singleton):
    BudgetAlertConfig keeps one single instance. Every caller gets the same
    object back from get_instance(). Change the thresholds once and it
    reflects everywhere.

How to use:
    cfg = BudgetAlertConfig.get_instance()
    print(cfg.warning_threshold)   # 80
    print(cfg.exceeded_threshold)  # 100
"""


class BudgetAlertConfig:
    """Single shared config object for budget alert thresholds."""

    _instance = None  # holds the one and only instance

    def __init__(self):
        self.warning_threshold = 80    # warn user at 80% spending
        self.exceeded_threshold = 100  # exceeded at 100% spending

    @classmethod
    def get_instance(cls):
        """Return the shared instance, create it if first time."""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    @classmethod
    def _reset(cls):
        """Reset singleton - only used in tests."""
        cls._instance = None

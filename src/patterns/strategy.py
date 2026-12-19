"""Strategy Pattern - AlertStrategy (bonus task 1D)

Problem:
    Budget alert evaluation (warn at 80%, exceeded at 100%) is hardcoded
    inside alert_service. If we want a different set of thresholds for
    different users or modes, we have to edit the service directly.

Solution (Strategy):
    Pull the threshold logic into swappable strategy classes. Each one
    implements evaluate(ratio) -> str and returns 'ok', 'warning', or
    'exceeded'. You pick the strategy you want at runtime.

Strategies included:
    - StandardAlertStrategy : warn 80%, exceeded 100%  (default, matches SRS)
    - StrictAlertStrategy   : warn 60%, exceeded 90%   (early warning mode)
    - LenientAlertStrategy  : warn 90%, exceeded 110%  (relaxed mode)

How to use:
    from patterns.strategy import StandardAlertStrategy

    strategy = StandardAlertStrategy()
    state = strategy.evaluate(0.85)  # returns 'warning'
"""


class AlertStrategy:
    """Base class - subclasses override evaluate()."""

    def evaluate(self, ratio):
        """
        ratio = spent / monthly_limit

        Returns 'ok', 'warning', or 'exceeded'
        """
        raise NotImplementedError


class StandardAlertStrategy(AlertStrategy):
    """Default - matches the SRS requirements exactly.

    warn at 80%, exceeded at 100%
    """

    def evaluate(self, ratio):
        if ratio >= 1.0:
            return 'exceeded'
        if ratio >= 0.80:
            return 'warning'
        return 'ok'


class StrictAlertStrategy(AlertStrategy):
    """Strict mode - warns the user earlier.

    warn at 60%, exceeded at 90%
    """

    def evaluate(self, ratio):
        if ratio >= 0.90:
            return 'exceeded'
        if ratio >= 0.60:
            return 'warning'
        return 'ok'


class LenientAlertStrategy(AlertStrategy):
    """Relaxed mode - gives more room before alerting.

    warn at 90%, exceeded at 110%
    """

    def evaluate(self, ratio):
        if ratio >= 1.10:
            return 'exceeded'
        if ratio >= 0.90:
            return 'warning'
        return 'ok'

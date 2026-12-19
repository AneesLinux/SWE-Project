"""Strategy Pattern — BudgetAlertStrategy (bonus task 1D).

Problem
-------
Budget alerting currently uses a fixed two-level rule (80 % warning,
100 % exceeded) hard-coded inside ``alert_service.evaluate_budget``.
If requirements change — e.g. a "strict" mode that warns at 60 % — the
service function itself must be modified, violating the Open/Closed
Principle.

Solution
--------
Extract the threshold-evaluation logic into interchangeable Strategy
objects.  Each strategy implements ``evaluate(ratio) -> str``, returning
one of ``'ok'``, ``'warning'``, or ``'exceeded'``.  The caller picks the
strategy at runtime; swapping from ``StandardAlertStrategy`` to
``StrictAlertStrategy`` changes behaviour without touching the service.

Usage
-----
    from patterns.strategy import StandardAlertStrategy, StrictAlertStrategy

    strategy = StandardAlertStrategy()   # or StrictAlertStrategy()
    state = strategy.evaluate(ratio)     # 'ok' | 'warning' | 'exceeded'
"""

from __future__ import annotations
from abc import ABC, abstractmethod


class AlertStrategy(ABC):
    """Abstract base for all budget-alert strategies."""

    @abstractmethod
    def evaluate(self, ratio: float) -> str:
        """Return the alert state for the given spending ratio.

        Parameters
        ----------
        ratio:
            spent / monthly_limit  (0.0 → 1.0+)

        Returns
        -------
        str
            ``'ok'``, ``'warning'``, or ``'exceeded'``
        """


class StandardAlertStrategy(AlertStrategy):
    """Default two-threshold strategy: warn at 80 %, exceeded at 100 %.

    Mirrors the existing hard-coded logic in alert_service so the rest
    of the codebase is unaffected.
    """

    WARNING_RATIO = 0.80
    EXCEEDED_RATIO = 1.00

    def evaluate(self, ratio: float) -> str:
        if ratio >= self.EXCEEDED_RATIO:
            return 'exceeded'
        if ratio >= self.WARNING_RATIO:
            return 'warning'
        return 'ok'


class StrictAlertStrategy(AlertStrategy):
    """Strict strategy: warn at 60 %, exceeded at 90 %.

    Useful for users who want an early heads-up before hitting their limit.
    """

    WARNING_RATIO = 0.60
    EXCEEDED_RATIO = 0.90

    def evaluate(self, ratio: float) -> str:
        if ratio >= self.EXCEEDED_RATIO:
            return 'exceeded'
        if ratio >= self.WARNING_RATIO:
            return 'warning'
        return 'ok'


class LenientAlertStrategy(AlertStrategy):
    """Lenient strategy: warn at 90 %, exceeded at 110 % (overspend tolerance).

    Useful for categories where slight over-budget is acceptable.
    """

    WARNING_RATIO = 0.90
    EXCEEDED_RATIO = 1.10

    def evaluate(self, ratio: float) -> str:
        if ratio >= self.EXCEEDED_RATIO:
            return 'exceeded'
        if ratio >= self.WARNING_RATIO:
            return 'warning'
        return 'ok'

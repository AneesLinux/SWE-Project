"""Adapter Pattern — ReportExportAdapter (bonus task 1D).

Problem
-------
``export_service`` exposes two functions with different signatures:
``export_csv(report, username)`` and ``export_pdf(report, username)``.
The report controller must branch on a format string and call the right
function manually, coupling it to the internal names of two separate
callables.

Solution
--------
``ReportExportAdapter`` wraps both callables behind a single uniform
``export(report, username)`` interface.  The controller picks the right
adapter by format name; after that it calls the same method regardless of
which format is active.  Adding a new format (e.g. XLSX) only requires a
new adapter class — the controller does not change.

Usage (in report_controller.py)
--------------------------------
    from patterns.adapter import CsvExportAdapter, PdfExportAdapter

    adapters = {'csv': CsvExportAdapter(), 'pdf': PdfExportAdapter()}
    adapter  = adapters.get(fmt)
    if adapter is None:
        flash('Unsupported export format.')
    else:
        payload  = adapter.export(report, current_user.username)
        mimetype = adapter.mimetype
        filename = adapter.filename(rng[0], rng[1])
"""

from __future__ import annotations
from services import export_service


class BaseExportAdapter:
    """Abstract base — subclasses must implement ``export``."""

    mimetype: str = ''

    def export(self, report: dict, username: str) -> bytes:
        raise NotImplementedError

    def filename(self, date_from, date_to) -> str:
        raise NotImplementedError


class CsvExportAdapter(BaseExportAdapter):
    """Adapts ``export_service.export_csv`` to the uniform interface."""

    mimetype = 'text/csv'

    def export(self, report: dict, username: str) -> bytes:
        return export_service.export_csv(report, username)

    def filename(self, date_from, date_to) -> str:
        return f"report_{date_from}_{date_to}.csv"


class PdfExportAdapter(BaseExportAdapter):
    """Adapts ``export_service.export_pdf`` to the uniform interface."""

    mimetype = 'application/pdf'

    def export(self, report: dict, username: str) -> bytes:
        return export_service.export_pdf(report, username)

    def filename(self, date_from, date_to) -> str:
        return f"report_{date_from}_{date_to}.pdf"


# Registry — extend here when new formats are added
EXPORT_ADAPTERS: dict[str, BaseExportAdapter] = {
    'csv': CsvExportAdapter(),
    'pdf': PdfExportAdapter(),
}

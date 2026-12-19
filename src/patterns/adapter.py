"""Adapter Pattern - ReportExportAdapter (bonus task 1D)

Problem:
    export_service has two separate functions: export_csv() and export_pdf()
    with different names. The report controller has to know about both and
    branch manually with if/else. Adding a new format means editing the
    controller.

Solution (Adapter):
    Wrap each export function behind a common interface with one method: export().
    The controller just picks the right adapter and calls .export() every time.
    New formats = new adapter class, controller stays untouched.

How to use:
    from patterns.adapter import EXPORT_ADAPTERS

    adapter = EXPORT_ADAPTERS.get(fmt)  # fmt = 'csv' or 'pdf'
    if adapter:
        payload  = adapter.export(report, username)
        mimetype = adapter.mimetype
        filename = adapter.filename(date_from, date_to)
"""

from services import export_service


class BaseExportAdapter:
    """Every export adapter must implement these."""

    mimetype = ''

    def export(self, report, username):
        raise NotImplementedError

    def filename(self, date_from, date_to):
        raise NotImplementedError


class CsvExportAdapter(BaseExportAdapter):
    """Wraps export_service.export_csv with the common interface."""

    mimetype = 'text/csv'

    def export(self, report, username):
        return export_service.export_csv(report, username)

    def filename(self, date_from, date_to):
        return f"report_{date_from}_{date_to}.csv"


class PdfExportAdapter(BaseExportAdapter):
    """Wraps export_service.export_pdf with the common interface."""

    mimetype = 'application/pdf'

    def export(self, report, username):
        return export_service.export_pdf(report, username)

    def filename(self, date_from, date_to):
        return f"report_{date_from}_{date_to}.pdf"


# add new formats here without touching the controller
EXPORT_ADAPTERS = {
    'csv': CsvExportAdapter(),
    'pdf': PdfExportAdapter(),
}

from flask import (Blueprint, render_template, redirect, url_for, flash,
                   request, Response)
from flask_login import login_required, current_user
from services import report_service, export_service

report_bp = Blueprint('reports', __name__)


def _range_or_redirect():
    rng = report_service.parse_range(
        request.args.get('from'), request.args.get('to'))
    if rng is None:
        flash('Invalid date range: "from" must not be after "to".', 'danger')
        return None
    return rng


@report_bp.route('/reports')
@login_required
def view_reports():
    """FR 14 / FR 18: analytics dashboard and monthly report view."""
    rng = _range_or_redirect()
    if rng is None:
        return redirect(url_for('reports.view_reports'))
    report = report_service.build_report(current_user, *rng)
    no_data = not report['expenses']
    return render_template('reports.html', r=report, no_data=no_data)


@report_bp.route('/reports/export')
@login_required
def export_report():
    """FR 19 / FR 20: download the report as PDF or CSV."""
    fmt = request.args.get('format', '').lower()
    if fmt not in ('pdf', 'csv'):
        flash('Unsupported export format. Choose PDF or CSV.', 'danger')
        return redirect(url_for('reports.view_reports'))
    rng = _range_or_redirect()
    if rng is None:
        return redirect(url_for('reports.view_reports'))
    report = report_service.build_report(current_user, *rng)

    if fmt == 'csv':
        payload = export_service.export_csv(report, current_user.username)
        mimetype = 'text/csv'
        filename = f"report_{rng[0]}_{rng[1]}.csv"
    else:
        payload = export_service.export_pdf(report, current_user.username)
        mimetype = 'application/pdf'
        filename = f"report_{rng[0]}_{rng[1]}.pdf"

    return Response(
        payload,
        mimetype=mimetype,
        headers={'Content-Disposition': f'attachment; filename={filename}'},
    )

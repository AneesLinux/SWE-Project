import csv
import io
from fpdf import FPDF


def export_csv(report, username):
    """FR 20: CSV export of the report dataset."""
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(['Title', 'Category', 'Date', 'Amount (EGP)', 'Notes'])
    for e in report['expenses']:
        writer.writerow([e.title, e.category, e.date.isoformat(),
                          f"{e.amount:.2f}", e.notes or ''])
    writer.writerow([])
    writer.writerow(['Total', '', '', f"{report['total']:.2f}", ''])
    return out.getvalue().encode('utf-8')


def export_pdf(report, username):
    """FR 19: PDF export of the monthly report (SD-06 step 6-9)."""
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font('Helvetica', 'B', 16)
    pdf.cell(0, 10, 'Monthly Spending Report', new_x='LMARGIN', new_y='NEXT')
    pdf.set_font('Helvetica', size=11)
    pdf.cell(0, 8, f"User: {username}", new_x='LMARGIN', new_y='NEXT')
    pdf.cell(0, 8, f"Period: {report['from']} to {report['to']}",
             new_x='LMARGIN', new_y='NEXT')
    pdf.cell(0, 8, f"Total spending: {report['total']:.2f} EGP",
             new_x='LMARGIN', new_y='NEXT')
    pdf.cell(0, 8, f"Top category: {report['top_category']}",
             new_x='LMARGIN', new_y='NEXT')
    pdf.ln(4)

    pdf.set_font('Helvetica', 'B', 12)
    pdf.cell(0, 8, 'Spending by category', new_x='LMARGIN', new_y='NEXT')
    pdf.set_font('Helvetica', size=11)
    for cat, amount in sorted(report['category_totals'].items(),
                              key=lambda kv: -kv[1]):
        pdf.cell(0, 7, f"{cat}: {amount:.2f} EGP", new_x='LMARGIN', new_y='NEXT')

    pdf.ln(4)
    pdf.set_font('Helvetica', 'B', 12)
    pdf.cell(0, 8, 'Budget comparison', new_x='LMARGIN', new_y='NEXT')
    pdf.set_font('Helvetica', size=11)
    if report['budget_status']:
        for b in report['budget_status']:
            pdf.cell(0, 7,
                     f"{b['category']} ({b['month'].strftime('%b %Y')}): "
                     f"{b['spent']:.2f} / {b['limit']:.2f} EGP "
                     f"({b['percent']}% used)",
                     new_x='LMARGIN', new_y='NEXT')
    else:
        pdf.cell(0, 7, 'No budgets configured.', new_x='LMARGIN', new_y='NEXT')

    pdf.ln(4)
    pdf.set_font('Helvetica', 'B', 12)
    pdf.cell(0, 8, 'Expenses', new_x='LMARGIN', new_y='NEXT')
    pdf.set_font('Helvetica', size=10)
    for e in report['expenses']:
        pdf.cell(0, 6, f"{e.date} | {e.category} | {e.title} | {e.amount:.2f} EGP",
                 new_x='LMARGIN', new_y='NEXT')

    return bytes(pdf.output())

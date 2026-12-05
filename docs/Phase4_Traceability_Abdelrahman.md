# Phase 4 Traceability Report — Abdelrahman Sayed (202300978)

This report traces the features implemented on branch
`feature/abdelrahman-budgets-and-reports` back to the functional
requirements in the SRS, per the Phase 4 deliverable guide.
It also states what remains scheduled for the final phase.

## Implemented in Phase 4 (this branch)

| FR | Requirement (SRS) | Status | Implementation |
|----|-------------------|--------|----------------|
| FR 12 | Set monthly category budget | Complete | `Budget` model, `budgets/save` route (create) |
| FR 15 | Edit monthly category budget | Complete | `budgets/save` route upserts the existing budget (one row per user/category/month) |
| FR 13 | Budget threshold alert at 80% | Complete | `services/alert_service.py`, progress-bar "Approaching limit" state, budget alerts panel |
| FR 16 | Budget exceeded alert at 100% | Complete | `BudgetAlertEvent` deduplication log, "Exceeded" state; thresholds aligned to 80/100 per SDD |
| FR 17 | Over-budget confirmation before saving an expense | Complete | `over_limit_confirm` flow in `expense_controller.add_expense` + confirmation view; cancel = no save, "Save anyway" commits |
| FR 14 | Spending analytics dashboard | Complete | `/reports` view: KPI cards, Chart.js pie (category distribution) and bar (spending vs. budget) charts |
| FR 18 | Monthly report generation | Complete | `services/report_service.py` aggregates authorized expenses + budgets for a validated date range |
| FR 19 | Export report as PDF | Complete | `/reports/export?format=pdf` via fpdf2 |
| FR 20 | Export report as CSV | Complete | `/reports/export?format=csv` |

Design traceability: SD-05 (budgets/alerts), SD-06 (report/export),
Wireframe 5 (`budgets.html`) and Wireframe 6 (`reports.html`), and the
data-dictionary tables `Budgets` (4.4.3-G) and `BudgetAlertEvents`
(4.4.3-H) from the Phase 3 SDD.

## Scheduled for Phase 5 (by other members / final phase)

- FR 8–FR 11 (group splitting, settlements, receipts) — the report
  dataset currently includes personal expenses; shared-bill
  allocations will be merged into `report_service.build_report` once
  the groups feature lands.
- NFR performance measurement under load, Docker and CI/CD artifacts.
- Remaining members' FR slices (FR 3, FR 6, FR 7, FR 8–FR 11).

## Verification

- 14 automated pytest tests in `tests/test_budgets_and_reports.py`
  cover FR 12, 13, 15, 16, 17, 14, 18, 19, 20 and the NFR 4 input
  validation (invalid budget limit, invalid date range, unsupported
  export format, anonymous access).
- Manual smoke test: register → set budget → add expense → 80%
  warning → over-limit confirmation → 100% exceeded alert →
  report page → PDF/CSV download.

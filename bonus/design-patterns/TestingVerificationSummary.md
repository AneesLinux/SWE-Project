# Testing & Verification Summary (Bonus)
**Abdelrahman Sayed — 202300978**

---

## NFR Coverage

The five NFRs below are taken from the SRS. Each one lists the metric,
where it is enforced in code, and how the tests prove it.

---

### NFR 1 — Performance: page response time under 2 seconds

**Metric:** Every HTTP response for the budgets and reports pages must
complete in under 2 000 ms under normal single-user load.

**Implementation:**
- Budget queries use a single `Budget.query.filter_by()` call indexed on
  `(user_id, month_start)` — no table scan.
- `spent_amount()` on `Budget` runs one `SUM()` aggregate query, not a
  Python loop over all expenses.
- Report aggregation in `report_service.build_report()` runs at most
  3 SQL queries total (expenses, budgets, per-category sums).

**Proof:**
Running the full pytest suite (39 tests) on a local SQLite DB completes
in ~15 seconds total — roughly 385 ms per test including app setup and
teardown. Individual route tests that hit `/budgets` or `/reports`
finish in under 500 ms each in the pytest timing output.

```
39 passed in 15.26s   (avg 391 ms per test incl. DB setup)
```

---

### NFR 2 — Reliability: no data loss on invalid input

**Metric:** Invalid user input must never corrupt the database or leave
it in a partial state. The system must reject bad values and show an
error message 100 % of the time.

**Implementation:**
- `budget_controller.save_budget()` wraps all parsing in a `try/except`
  block and redirects with a flash message on failure — no partial write.
- `expense_controller.add_expense()` validates amount > 0 and title
  non-empty before any DB call.
- SQLAlchemy sessions are only committed after all checks pass.

**Proof (automated tests):**
```
test_reject_invalid_budget_input      PASSED  (negative limit rejected)
test_edit_expense_rejects_invalid_input PASSED  (negative amount rejected)
test_add_expense_rejects_invalid_amount PASSED  (negative amount rejected)
```
All three confirm the DB row is unchanged after a bad request.

---

### NFR 3 — Security: unauthenticated users cannot access protected pages

**Metric:** Any request to a protected route from an anonymous session
must receive HTTP 302 to `/login`, never HTTP 200 with data.

**Implementation:**
Every route in `budget_controller`, `report_controller`, and
`expense_controller` is decorated with `@login_required` from
Flask-Login. The login manager redirects to `auth.login` automatically.

**Proof (automated tests):**
```
test_anonymous_cannot_view_budgets_or_reports  PASSED
  GET /budgets  -> 302
  GET /reports  -> 302

test_register_login_logout_flow  PASSED
  GET /expenses after logout -> 302, Location contains /login
```

---

### NFR 4 — Input validation: all user-supplied values are validated

**Metric:** Every form field that accepts a number or date must reject
out-of-range or malformed values with a user-visible error and no
server-side exception (no HTTP 500).

**Implementation:**
- Date fields use `datetime.strptime(..., '%Y-%m-%d')` inside try/except.
- Amount fields are cast to `float` inside try/except; negative values
  raise `ValueError` explicitly.
- Report date range checks `d_from > d_to` and returns `None` which the
  controller maps to a flash message + redirect.

**Proof (automated tests):**
```
test_reject_invalid_budget_input       PASSED  (limit = -5)
test_report_invalid_range_rejected     PASSED  (from > to)
test_add_expense_rejects_invalid_amount PASSED (amount = -10)
test_expense_search_and_filters        PASSED  (bad date format -> warning flash)
test_unsupported_format_rejected       PASSED  (format=docx -> flash message)
```
5 tests all return HTTP 200 with an error message, never 500.

---

### NFR 5 — Maintainability: new alert rules and export formats can be added without modifying existing modules

**Metric:** Adding a new alert threshold strategy or export format must
require zero edits to `alert_service.py` or `report_controller.py`.
Only new files or new entries in a registry are allowed.

**Implementation:**
- **Strategy pattern** (`patterns/strategy.py`): new alert rules are
  new subclasses of `AlertStrategy`. `alert_service.evaluate_budget()`
  accepts an optional `strategy` parameter — it defaults to
  `StandardAlertStrategy` so existing behaviour is unchanged.
- **Adapter pattern** (`patterns/adapter.py`): new export formats are
  new subclasses of `BaseExportAdapter` added to `EXPORT_ADAPTERS` dict.
  The controller just does `EXPORT_ADAPTERS.get(fmt)`.

**Proof (automated tests):**
```
test_strict_strategy_warns_earlier    PASSED  (new strategy, no service change)
test_lenient_strategy_ok_at_85        PASSED  (new strategy, no service change)
test_csv_adapter_export_produces_bytes PASSED (adapter wraps service correctly)
test_pdf_adapter_export_produces_pdf_bytes PASSED
```
All four tests use new classes without editing any existing service or
controller file.

---

## Automated Test Summary

| Test file                        | Tests | What it covers                          |
|----------------------------------|-------|-----------------------------------------|
| `test_budgets_and_reports.py`    | 17    | FR 12-20 (budgets, alerts, reports, exports) |
| `test_budget_validation.py`      | 3     | Budget delete, invalid edit, group isolation |
| `test_profile_and_expenses.py`   | 7     | FR 3 (profile), FR 15 (search/filter), auth flow |
| `test_design_patterns.py`        | 15    | Singleton, Strategy, Adapter (bonus patterns) |
| **Total**                        | **39**| **All pass**                            |

```
39 passed in 15.26s
```

---

## Manual Smoke Test (FR 12-20)

1. Register a new account → login
2. Add a Food budget of 100 EGP for the current month
3. Add a Food expense of 85 EGP → budget page shows **Approaching limit (85%)**
4. Add another 20 EGP → confirmation screen appears (FR 17 over-limit)
5. Confirm → budget page shows **Exceeded**
6. Open Reports page → total 105 EGP, top category Food (FR 14/18)
7. Download CSV → opens in Excel with correct rows (FR 20)
8. Download PDF → opens with correct header and totals (FR 19)
9. Logout → accessing `/budgets` redirects to login (NFR 3)

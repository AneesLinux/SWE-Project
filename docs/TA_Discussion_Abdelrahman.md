# TA Discussion Guide — Abdelrahman Sayed (202300978)

This document explains everything I implemented in Phase 4 and prepares
me for the TA discussion. It covers what I built, why I built it that
way, how each piece works, and the questions I should expect.

---

## What I Was Responsible For

My slice covers FR 12–20 from the SRS: monthly category budgets,
threshold alerts, over-budget confirmation, spending analytics, monthly
reports, and PDF/CSV export. The design decisions I followed came
directly from the Phase 3 SDD — specifically SD-05 (budgets and
alerts), SD-06 (reports and export), Wireframes 5 and 6, and data
dictionary tables 4.4.3-G and 4.4.3-H.

---

## Files I Created or Modified

| File | What it does |
|------|-------------|
| `src/models/budget.py` | Budget and BudgetAlertEvent database models |
| `src/services/alert_service.py` | 80%/100% threshold evaluation and alert deduplication |
| `src/controllers/budget_controller.py` | HTTP routes for creating, updating and deleting budgets |
| `src/view/templates/budgets.html` | Budgets page (Wireframe 5) |
| `src/view/templates/over_limit_confirm.html` | FR 17 confirmation page |
| `src/services/report_service.py` | Expense and budget aggregation for reports |
| `src/services/export_service.py` | PDF and CSV file generation |
| `src/controllers/report_controller.py` | HTTP routes for the reports page and export download |
| `src/view/templates/reports.html` | Reports page with Chart.js (Wireframe 6) |
| `src/controllers/expense_controller.py` | Modified to plug in FR 17 and FR 13 badge on the expenses page |
| `src/models/__init__.py` | Added Budget and BudgetAlertEvent re-exports |
| `src/app.py` | Registered budget_bp and report_bp |
| `src/seed.py` | Demo data script |
| `tests/conftest.py` | Pytest fixtures with isolated per-test database |
| `tests/test_budgets_and_reports.py` | 14 unit tests |
| `docs/Phase4_Traceability_Abdelrahman.md` | FR traceability report |
| `requirements.txt` | Added fpdf2==2.9.0 |

---

## How Each Feature Works

### FR 12 and FR 15 — Set and Edit Monthly Category Budget

There is one route: `POST /budgets/save`. It reads the category, month
and limit from the form. It then queries the database for an existing
budget row matching that user, category and month. If a row exists it
updates the limit (FR 15). If no row exists it inserts a new one (FR
12). This is called an upsert. The uniqueness is enforced at the
database level by a `UniqueConstraint` on `(user_id, category,
month_start)` in the Budget model, so it is impossible to end up with
two budgets for the same category in the same month.

### FR 13 and FR 16 — Threshold Alerts at 80% and 100%

The `alert_service.py` file has two jobs. The first is `evaluate_budget`
which takes a budget object, queries the total spending for that
category and month, and computes a ratio. If the ratio is 0.8 or above
but below 1.0 it returns state `warning`. If it is 1.0 or above it
returns state `exceeded`. The second job is `record_threshold_crossing`
which writes a `BudgetAlertEvent` row to the database when a threshold
is crossed for the first time. The deduplication works because
`BudgetAlertEvent` has a `UniqueConstraint` on `(budget_id,
threshold_percent)`. When the function tries to insert a second event
for the same budget and threshold it checks first with a query and skips
the insert if the row already exists. This means the alert fires exactly
once per crossing, which is what FR 13 requires. The alerts are shown on
the budgets page as a red panel and on the expenses page as coloured
badges so the user sees them while they are adding expenses.

### FR 17 — Over-Budget Confirmation

This is handled in `expense_controller.py` inside `add_expense`. Before
saving a new expense, the controller calls `_over_limit_view`. That
function looks up the budget for the expense's category and month and
calls `evaluate_budget` with `extra_amount` set to the proposed amount.
If the result would be `exceeded` and the form field `confirm_over` is
not `1`, it returns the `over_limit_confirm.html` page instead of
saving. That page shows the user exactly how much they have already
spent, what the new expense is, and what the new total would be compared
to the limit. If they click Cancel they go back and nothing is saved. If
they click "Save anyway" the same form is submitted again with
`confirm_over=1`, which makes the check pass and saves the expense.

### FR 14 and FR 18 — Spending Analytics and Monthly Report

`report_service.build_report` takes the current user and a date range.
It queries all personal expenses (where `group_id` is NULL) for that
user within the range. It sums the total spending, groups amounts by
category, finds the top category and identifies which budget months
overlap the range. For each overlapping budget it calculates how much
was spent in that category that month and what percentage of the limit
that represents. The result is a dictionary with all these values ready
to be passed to the template. The reports page renders this into KPI
cards at the top (total spending, budget used percentage, top category)
and two Chart.js charts — a pie chart for category distribution and a
bar chart comparing spending against budget limits.

### FR 19 and FR 20 — PDF and CSV Export

Both formats receive the same report dictionary from
`report_service.build_report` so they always show the same data as the
page. The CSV export uses Python's built-in `csv` module. It writes a
header row, one row per expense, then a total row at the bottom. The PDF
export uses the `fpdf2` library. It creates a page with sections for the
summary, spending by category, budget comparison and the full expense
list. The controller at `/reports/export` reads the `format` query
parameter, calls the right export function, and returns a `Response`
object with the correct MIME type and a `Content-Disposition` header
that triggers a download in the browser.

### MVC Separation

- **Models** (`budget.py`, `expense.py`, `user.py`) only define the
  database schema and relationships. No HTTP logic.
- **Services** (`alert_service.py`, `report_service.py`,
  `export_service.py`) contain business logic and calculations. They
  do not know anything about HTTP requests or responses.
- **Controllers** (`budget_controller.py`, `report_controller.py`)
  handle HTTP: they read the request, call services and models, then
  pass data to templates. They contain no business calculations.
- **Views** (Jinja2 templates) only render HTML. They contain no
  queries and no calculations.

---

## The Tests

I wrote 14 pytest tests in `tests/test_budgets_and_reports.py`. Each
test spins up the Flask app with an isolated in-memory SQLite database
(via the `tmp_path` fixture in `conftest.py`) so tests never share state.

| Test | What it proves |
|------|---------------|
| `test_create_budget` | A new budget row is created and confirmed in the flash message |
| `test_update_existing_budget_upserts` | Submitting the same category/month twice updates the limit and leaves exactly one row in the database |
| `test_reject_invalid_budget_input` | A negative limit is rejected with an error message and nothing is saved (NFR 4) |
| `test_warning_alert_at_80_percent` | After spending 80% of a 100 EGP limit the budgets page shows "Approaching limit" |
| `test_exceeded_alert_and_deduplication` | Spending over 100% triggers both the 80 and 100 events, and adding more spending does not create duplicate events |
| `test_over_limit_requires_confirmation` | Adding an expense that exceeds the limit returns the confirmation page and does not save the expense |
| `test_over_limit_confirmed_saves` | Resubmitting with `confirm_over=1` saves the expense normally |
| `test_report_aggregates_totals_and_categories` | The reports page shows the correct total and categories |
| `test_report_no_data_message` | An empty period shows "No data available" instead of empty charts |
| `test_report_invalid_range_rejected` | A from-date after the to-date is rejected with a flash message |
| `test_csv_export` | The CSV response has the correct MIME type and contains the expense data |
| `test_pdf_export` | The PDF response has the correct MIME type and starts with `%PDF` |
| `test_unsupported_format_rejected` | An unknown format like `docx` is rejected with a flash message |
| `test_anonymous_cannot_view_budgets_or_reports` | Unauthenticated users are redirected away from /budgets and /reports (security) |

To run all tests: `python -m pytest tests -q`

---

## Questions the TA Will Likely Ask

### About the overall design

**Q: What is MVC and how did you apply it in your slice?**

MVC stands for Model-View-Controller. The Model is the data layer —
Budget and BudgetAlertEvent define what gets stored in the database.
The View is the HTML template — budgets.html and reports.html just
render data they receive. The Controller is the Flask blueprint — it
takes the HTTP request, asks the model or service for data, and passes
it to the view. I also have a service layer for business logic like
threshold calculations and report aggregation because that logic does
not belong in the controller either.

**Q: Why did you separate alert_service and report_service into their own files instead of putting the logic in the controllers?**

Controllers should only coordinate, not calculate. If I put the
threshold calculation or the report aggregation inside the controller,
it becomes impossible to test that logic without sending an HTTP
request. By putting it in a service I can call it directly in a unit
test with just a budget object or a user object, which is what my tests
do.

**Q: What is a Blueprint in Flask?**

A Blueprint is Flask's way of organising routes into separate modules.
Instead of registering every route on the main app object, you register
them on a Blueprint and then register that Blueprint on the app. I used
`budget_bp` for the budgets routes and `report_bp` for the reports
routes. It keeps the code modular so each team member's work does not
collide with others.

---

### About the Budget model

**Q: Why is there a UniqueConstraint on the Budget table?**

The business rule is that a user can have at most one budget per
category per month. Without the constraint, submitting the form twice
would create two rows for the same category and month, and the system
would not know which one to use. The constraint enforces this at the
database level so it is impossible to violate it even if there is a bug
in the controller.

**Q: How does spent_amount work?**

It is a method on the Budget model. It queries the Expense table and
sums all expenses where the user ID matches, the category matches, the
group_id is NULL (meaning personal, not shared), and the date falls
within the budget's month. The month boundary is calculated by
`_next_month` which adds one month to `month_start`.

**Q: Why is group_id NULL for personal expenses?**

This is a design decision from the SDD. The Expenses table stores both
personal and shared expenses. A NULL group_id means the expense belongs
only to the user who added it. A non-NULL group_id means it is part of a
shared group bill. My budget and report features only count personal
expenses (group_id IS NULL) so a shared dinner split does not
accidentally count against one user's food budget.

---

### About the alert system

**Q: What is deduplication and why does your system need it?**

Deduplication means making sure the same event is only recorded once.
Without it, every time the user visits the budgets page or adds a new
expense after already exceeding a threshold, the system would create
another alert event row. The SRS says alerts should be shown once when
the threshold is crossed. I implement this by checking whether a
BudgetAlertEvent row already exists for that budget and threshold before
inserting a new one. The UniqueConstraint acts as a backup guarantee at
the database level.

**Q: How does the extra_amount parameter in evaluate_budget work?**

This is for FR 17. When the user submits an expense, I need to know if
*adding* that expense would exceed the budget — but I cannot add it to
the database first and then check, because that would commit data before
asking for confirmation. So `evaluate_budget` accepts an optional
`extra_amount` that it adds to the already-spent total before computing
the ratio. The expense has not been saved yet; I am just simulating what
the ratio would be if it were.

---

### About the reports

**Q: How does the report service ensure users only see their own data?**

Every query in `report_service.py` filters by `Expense.user_id ==
user.id`. There is no way a user can pass another user's ID because the
user object comes from Flask-Login's `current_user`, which is set by
the session on login. The session is signed with the app's secret key so
it cannot be tampered with.

**Q: Why does the report use group_id IS NULL?**

For the same reason as the budget — in Phase 4 only personal expenses
are implemented. The shared group feature (FR 8–11) is a different team
member's slice. When that lands, the report service will be extended to
also include the user's authorized share of group expenses.

**Q: What happens if the user picks a date range with no expenses?**

`build_report` returns a dictionary with an empty `expenses` list and a
total of 0. The controller passes `no_data=True` to the template, which
renders an info alert saying "No data available for the selected period"
instead of empty charts. This is tested in `test_report_no_data_message`.

---

### About the export

**Q: How does the PDF export work?**

I used a library called `fpdf2`. I create an FPDF object, add a page,
set the font, then write cells for each piece of data — the summary,
category totals, budget comparison and the full expense list. The
`output()` method returns the PDF as bytes, which the controller wraps
in a Flask `Response` with `Content-Disposition: attachment` so the
browser downloads it instead of trying to display it.

**Q: Why did you use fpdf2 instead of something else?**

It is a pure Python library with no system dependencies, which means it
works in any environment without installing extra tools. It is also
lightweight. The alternative would be something like WeasyPrint or
ReportLab, but those have heavier dependencies. fpdf2 is enough for a
structured text report.

**Q: How is the CSV structured?**

It has a header row with Title, Category, Date, Amount and Notes. Then
one row per expense. Then an empty row followed by a total row at the
bottom. I used Python's built-in `csv` module so commas inside field
values are automatically quoted and escaped.

---

### About testing

**Q: How do your tests avoid affecting the real database?**

The `conftest.py` file has an `app` fixture that uses pytest's
`tmp_path` to create a temporary folder for each test run. The
SQLite database URI is overridden to point to a file in that temporary
folder. After the test finishes pytest deletes the folder. Each test
gets a completely fresh database with no data from other tests.

**Q: Why do you test for exactly two alert events in the deduplication test?**

The test adds an expense of 120 against a limit of 100, which crosses
both the 80% and 100% thresholds at once. It then adds another expense
of 50. Without deduplication there would be four events (two for the
first expense, two more for the second). With deduplication there are
exactly two — one for 80% and one for 100% — because the second insert
attempt finds the row already exists and skips it.

**Q: What does the anonymous access test prove?**

It proves that the `@login_required` decorator is working. An
unauthenticated GET to `/budgets` or `/reports` should return a 302
redirect to the login page, not the page content. If I had forgotten to
add `@login_required` to a route, this test would catch it.

---

### Questions about the project overall (you should know your teammates' work too)

**Q: How does authentication work?**

A teammate built it. Flask-Login manages the session. Passwords are
hashed with bcrypt before being stored — the plaintext password never
touches the database. On login the controller retrieves the user by
email and calls `check_password` which runs `bcrypt.check_password_hash`
to compare the submitted password against the stored hash.

**Q: What database does the project use?**

SQLite for development (the database is a single file called
`expense_tracker.db` in the `src` folder). Flask-SQLAlchemy is the ORM.
The connection URI is in `config.py` and can be overridden via the
`SQLALCHEMY_DATABASE_URI` environment variable for production.

**Q: What is the tech stack?**

Python 3, Flask 3, Flask-SQLAlchemy, Flask-Bcrypt, Flask-Login, fpdf2,
Bootstrap 5 for the UI, Chart.js for the charts, and SQLite as the
database.

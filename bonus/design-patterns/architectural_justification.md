# Architectural Justification & Trade-offs (Bonus 1A/1D)
**Abdelrahman Sayed — 202300978**

---

## 1. Flask Blueprints Organisation

### What we have
The app registers four blueprints in `app.py`:

| Blueprint     | Module                            | Owns                              |
|---------------|-----------------------------------|-----------------------------------|
| `auth_bp`     | `controllers/auth_controller.py`  | register, login, logout, profile  |
| `expense_bp`  | `controllers/expense_controller.py` | personal expense CRUD           |
| `budget_bp`   | `controllers/budget_controller.py`| monthly budget CRUD, alerts       |
| `report_bp`   | `controllers/report_controller.py`| analytics dashboard, PDF/CSV export |

### Why Blueprints
Each team member owns a vertical slice (their FR set). Blueprints make
that physical — you can read, test and review one controller without
touching the others. The app factory (`create_app`) registers them all
in one place so wiring is visible and explicit.

### Trade-offs

| Pro | Con |
|-----|-----|
| Each controller is independently importable and testable | Routes are spread across files — finding a URL requires knowing which blueprint owns it |
| Team members don't conflict on the same file | Circular imports are possible if blueprints import from each other (we avoid this by going through `services/`) |
| Adding a new feature slice = new blueprint, zero changes to existing ones | Slightly more boilerplate than a single `routes.py` for small apps |

---

## 2. Singleton Pattern — BudgetAlertConfig

### Justification
Alert thresholds (80 %, 100 %) are read on every budget evaluation.
A Singleton avoids creating a new config object per request and gives
one place to change the numbers without a grep-and-replace across files.

### Trade-offs

| Pro | Con |
|-----|-----|
| One object in memory, consistent values everywhere | Global state — harder to test in isolation (solved with `_reset()`) |
| Easy to change thresholds at one point | If you need per-user thresholds later, Singleton is not the right fit |
| Zero dependency injection needed for simple use | |

### Alternatives considered
- **Module-level constants** (what the code currently does with `WARNING_THRESHOLD = 80`):
  Simple but cannot be changed at runtime and are not encapsulated.
- **App config (`app.config`)**: requires Flask app context, can't be used
  outside request handling. Singleton works in tests too.

---

## 3. Strategy Pattern — AlertStrategy

### Justification
The SRS defines fixed thresholds (FR 13 at 80 %, FR 16 at 100 %) but
real users might want stricter or more relaxed alerts. Hard-coding the
rule inside `alert_service.evaluate_budget` violates Open/Closed — you
can't extend it without editing it.

The Strategy pattern wraps the rule in a class. `StandardAlertStrategy`
reproduces the current behaviour identically so nothing breaks. Other
strategies can be passed in without touching the service function.

### Trade-offs

| Pro | Con |
|-----|-----|
| Adding a new alert rule = new class, nothing else changes | Extra files and classes for what is currently 2 lines of if/else |
| Each strategy is independently testable | Callers need to know which strategy to pick |
| `StandardAlertStrategy` matches SRS exactly, no behaviour change | Small overhead of a method call vs. inline comparison |

### Alternatives considered
- **Parametric thresholds** (pass `warn_pct`, `exceed_pct` as arguments):
  Simpler for two levels but doesn't scale if the logic itself changes
  (e.g. a time-of-month weighting rule).
- **Database-stored thresholds per user**: flexible but needs a migration
  and a DB read on every evaluation.

---

## 4. Adapter Pattern — ReportExportAdapter

### Justification
`export_service` exposes `export_csv()` and `export_pdf()` with different
function names. The report controller branches on format with if/else and
calls the right one. Every new format (e.g. XLSX) requires editing the
controller — a violation of Open/Closed.

The Adapter wraps each function behind a common `export()` interface.
`EXPORT_ADAPTERS` maps format strings to adapters; the controller does a
single dict lookup and calls the same method regardless of format.

### Trade-offs

| Pro | Con |
|-----|-----|
| New format = new adapter class + one dict entry | For only two formats the original if/else is simpler to read |
| Controller is fully decoupled from function names | Adds an extra layer of indirection |
| Adapter objects carry `mimetype` and `filename()` — no duplicated strings | |

### Alternatives considered
- **Keep the if/else**: Fine for two formats. Gets messy at four or five.
- **Function dict** `{'csv': export_csv, 'pdf': export_pdf}`: Removes the
  if/else but doesn't unify `mimetype` and `filename` logic, so those
  would still need separate dicts or conditionals.

---

## Summary

| Pattern   | Problem solved                          | Where in code             |
|-----------|-----------------------------------------|---------------------------|
| Singleton | Single shared threshold config          | `patterns/singleton.py`   |
| Strategy  | Swappable alert-evaluation rules        | `patterns/strategy.py`    |
| Adapter   | Uniform interface over CSV/PDF exports  | `patterns/adapter.py`     |
| Blueprints | Decoupled vertical feature slices      | `app.py` + `controllers/` |

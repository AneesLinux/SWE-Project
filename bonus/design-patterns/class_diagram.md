# UML Class Diagram — Design Patterns (Bonus 1A/1D)
**Abdelrahman Sayed — 202300978**

The three patterns live in `src/patterns/` and integrate with the
budgets/reports slice (FR 12-20).

---

## Singleton — BudgetAlertConfig

```
+---------------------------+
|     BudgetAlertConfig     |
+---------------------------+
| - _instance: BudgetAlertConfig  (class-level, starts None)
| + warning_threshold: int  = 80
| + exceeded_threshold: int = 100
+---------------------------+
| + get_instance() : BudgetAlertConfig   <<classmethod>>
| + _reset()                             <<classmethod, test only>>
+---------------------------+

Note: get_instance() checks _instance is None before creating.
      All callers share the same object.
```

**Relationship to existing code:**
`alert_service.py` reads `WARNING_THRESHOLD` and `EXCEEDED_THRESHOLD`.
Instead of magic numbers those constants can be pulled from
`BudgetAlertConfig.get_instance()` as a single source of truth.

---

## Strategy — AlertStrategy hierarchy

```
        +------------------+
        |   AlertStrategy  |   <<abstract>>
        +------------------+
        | + evaluate(ratio: float) : str  <<abstract>>
        +------------------+
               /|\
     __________|__________
    |           |          |
+----------+ +--------+ +----------+
| Standard | | Strict | | Lenient  |
+----------+ +--------+ +----------+
| warn 80% | |warn 60%| | warn 90% |
| exc 100% | | exc 90%| | exc 110% |
+----------+ +--------+ +----------+
| +evaluate | +evaluate| +evaluate |
+----------+ +--------+ +----------+
```

**Relationship to existing code:**
`alert_service.evaluate_budget()` currently hard-codes the 80/100 rule
inline. The Strategy pattern extracts that logic into swappable classes.
`StandardAlertStrategy` reproduces the identical behaviour so nothing
breaks; other strategies can be passed in optionally.

---

## Adapter — ReportExportAdapter hierarchy

```
        +--------------------+
        |  BaseExportAdapter |   <<abstract>>
        +--------------------+
        | + mimetype: str
        | + export(report, username) : bytes  <<abstract>>
        | + filename(from, to) : str          <<abstract>>
        +--------------------+
                /|\
        _________|_________
       |                   |
+---------------+   +---------------+
| CsvExport     |   | PdfExport     |
| Adapter       |   | Adapter       |
+---------------+   +---------------+
| mimetype=     |   | mimetype=     |
|  'text/csv'   |   | 'appl../pdf'  |
+---------------+   +---------------+
| +export()     |   | +export()     |  delegates to export_service
| +filename()   |   | +filename()   |
+---------------+   +---------------+

EXPORT_ADAPTERS dict  {'csv': CsvExportAdapter(), 'pdf': PdfExportAdapter()}
```

**Relationship to existing code:**
`report_controller.export_report()` currently branches on `fmt` with
if/else and calls `export_service.export_csv` or `export_service.export_pdf`
directly. The Adapter wraps those calls behind one interface so the
controller only needs `adapter.export(report, username)`.

---

## Cross-pattern dependency overview

```
alert_service  ──uses──>  BudgetAlertConfig (Singleton)
                    ──accepts──>  AlertStrategy   (Strategy)

report_controller  ──uses──>  EXPORT_ADAPTERS  (Adapter registry)
                                   |
                     CsvExportAdapter  PdfExportAdapter
                           |                 |
                     export_service.export_csv/pdf
```

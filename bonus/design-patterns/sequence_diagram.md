# UML Sequence Diagrams — Design Patterns (Bonus 1A/1D)
**Abdelrahman Sayed — 202300978**

---

## Sequence 1 — Singleton: loading alert thresholds

Shows how `alert_service` retrieves thresholds through `BudgetAlertConfig`
instead of using raw numbers.

```
alert_service          BudgetAlertConfig
     |                        |
     |  get_instance()        |
     |----------------------->|
     |                        |  _instance is None?
     |                        |  YES -> create BudgetAlertConfig()
     |                        |  store in _instance
     |   return _instance     |
     |<-----------------------|
     |                        |
     |  cfg.warning_threshold |
     |  (reads 80)            |
     |                        |
     |  get_instance()        |   <-- second caller, same request
     |----------------------->|
     |                        |  _instance is NOT None
     |   return same object   |   <-- no new object created
     |<-----------------------|
     |                        |
```

---

## Sequence 2 — Strategy: evaluating a budget alert

Shows the report controller asking `alert_service` to evaluate a budget,
where `alert_service` delegates the threshold check to a Strategy object.

```
BudgetController    alert_service      StandardAlertStrategy    Budget (model)
      |                   |                     |                    |
      | evaluate_budget(b)|                     |                    |
      |------------------>|                     |                    |
      |                   | b.spent_amount()    |                    |
      |                   |-------------------------------------------->|
      |                   |   returns 85.0      |                    |
      |                   |<--------------------------------------------|
      |                   |                     |                    |
      |                   | strategy.evaluate(  |                    |
      |                   |   ratio=0.85)       |                    |
      |                   |-------------------->|                    |
      |                   |                     | 0.85 >= 0.80?      |
      |                   |                     | YES -> 'warning'   |
      |                   |   return 'warning'  |                    |
      |                   |<--------------------|                    |
      |                   |                     |                    |
      | return state dict |                     |                    |
      |<------------------|                     |                    |
      |  {state:'warning',|                     |                    |
      |   percent: 85 ...}|                     |                    |
```

---

## Sequence 3 — Adapter: exporting a report

Shows the report controller using the Adapter registry to export without
knowing which format function to call.

```
ReportController     EXPORT_ADAPTERS     CsvExportAdapter     export_service
      |                    |                    |                    |
      | fmt = 'csv'        |                    |                    |
      |                    |                    |                    |
      | .get('csv')        |                    |                    |
      |------------------->|                    |                    |
      |  returns CsvExportAdapter instance      |                    |
      |<-------------------|                    |                    |
      |                    |                    |                    |
      | adapter.export(    |                    |                    |
      |   report, user)    |                    |                    |
      |------------------------------------------->|                |
      |                    |                    | export_service.    |
      |                    |                    | export_csv(report, |
      |                    |                    |   username)        |
      |                    |                    |------------------->|
      |                    |                    |  return CSV bytes  |
      |                    |                    |<-------------------|
      |   return bytes     |                    |                    |
      |<-------------------------------------------|                |
      |                    |                    |                    |
      | adapter.mimetype   |                    |                    |
      | -> 'text/csv'      |                    |                    |
      |                    |                    |                    |
      | adapter.filename() |                    |                    |
      | -> 'report_...csv' |                    |                    |
      |                    |                    |                    |
      | return Response(   |                    |                    |
      |   bytes, mimetype) |                    |                    |
```

---

## Notes

- Swapping `StandardAlertStrategy` for `StrictAlertStrategy` in Sequence 2
  only changes the object on the right side — `alert_service` and
  `BudgetController` are untouched.
- Adding a new export format in Sequence 3 means adding a new Adapter class
  and one entry in `EXPORT_ADAPTERS`. The controller code stays the same.

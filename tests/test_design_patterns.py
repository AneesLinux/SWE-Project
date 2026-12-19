"""Unit tests for the three design patterns (bonus task 1D).

Tests cover:
- Singleton: BudgetAlertConfig always returns same instance
- Adapter: CsvExportAdapter and PdfExportAdapter produce correct output
- Strategy: StandardAlertStrategy, StrictAlertStrategy, LenientAlertStrategy
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))


# ---- Singleton tests ----

def test_singleton_returns_same_instance():
    from patterns.singleton import BudgetAlertConfig
    BudgetAlertConfig._reset()
    a = BudgetAlertConfig.get_instance()
    b = BudgetAlertConfig.get_instance()
    assert a is b  # must be the exact same object


def test_singleton_default_thresholds():
    from patterns.singleton import BudgetAlertConfig
    BudgetAlertConfig._reset()
    cfg = BudgetAlertConfig.get_instance()
    assert cfg.warning_threshold == 80
    assert cfg.exceeded_threshold == 100


def test_singleton_change_persists_across_calls():
    from patterns.singleton import BudgetAlertConfig
    BudgetAlertConfig._reset()
    cfg = BudgetAlertConfig.get_instance()
    cfg.warning_threshold = 70  # change it
    cfg2 = BudgetAlertConfig.get_instance()
    assert cfg2.warning_threshold == 70  # still changed
    BudgetAlertConfig._reset()  # cleanup


# ---- Strategy tests ----

def test_standard_strategy_ok():
    from patterns.strategy import StandardAlertStrategy
    s = StandardAlertStrategy()
    assert s.evaluate(0.50) == 'ok'


def test_standard_strategy_warning():
    from patterns.strategy import StandardAlertStrategy
    s = StandardAlertStrategy()
    assert s.evaluate(0.80) == 'warning'
    assert s.evaluate(0.95) == 'warning'


def test_standard_strategy_exceeded():
    from patterns.strategy import StandardAlertStrategy
    s = StandardAlertStrategy()
    assert s.evaluate(1.00) == 'exceeded'
    assert s.evaluate(1.50) == 'exceeded'


def test_strict_strategy_warns_earlier():
    from patterns.strategy import StrictAlertStrategy
    s = StrictAlertStrategy()
    # 70% is ok on standard but warning on strict
    assert s.evaluate(0.70) == 'warning'
    assert s.evaluate(0.50) == 'ok'


def test_strict_strategy_exceeded():
    from patterns.strategy import StrictAlertStrategy
    s = StrictAlertStrategy()
    assert s.evaluate(0.90) == 'exceeded'


def test_lenient_strategy_ok_at_85():
    from patterns.strategy import LenientAlertStrategy
    s = LenientAlertStrategy()
    # 85% would be warning on standard but ok on lenient
    assert s.evaluate(0.85) == 'ok'


def test_lenient_strategy_exceeded_above_110():
    from patterns.strategy import LenientAlertStrategy
    s = LenientAlertStrategy()
    assert s.evaluate(1.10) == 'exceeded'
    assert s.evaluate(0.95) == 'warning'


# ---- Adapter tests ----

def test_adapter_registry_has_csv_and_pdf():
    from patterns.adapter import EXPORT_ADAPTERS
    assert 'csv' in EXPORT_ADAPTERS
    assert 'pdf' in EXPORT_ADAPTERS


def test_csv_adapter_mimetype_and_filename():
    from patterns.adapter import CsvExportAdapter
    a = CsvExportAdapter()
    assert a.mimetype == 'text/csv'
    assert a.filename('2026-01-01', '2026-01-31') == 'report_2026-01-01_2026-01-31.csv'


def test_pdf_adapter_mimetype_and_filename():
    from patterns.adapter import PdfExportAdapter
    a = PdfExportAdapter()
    assert a.mimetype == 'application/pdf'
    assert a.filename('2026-01-01', '2026-01-31') == 'report_2026-01-01_2026-01-31.pdf'


def test_csv_adapter_export_produces_bytes(app, user, client):
    """CsvExportAdapter.export() returns bytes with expense data in them."""
    from patterns.adapter import CsvExportAdapter
    from datetime import date

    # add an expense first
    client.post('/expenses/add', data={
        'title': 'Adapter test meal',
        'amount': '75',
        'category': 'Food',
        'date': date.today().isoformat(),
    })

    with app.app_context():
        from services.report_service import build_report, parse_range
        from models.user import User
        u = User.query.filter_by(email='t@x.com').first()
        rng = parse_range(None, None)
        report = build_report(u, *rng)

    adapter = CsvExportAdapter()
    result = adapter.export(report, 'tester')
    assert isinstance(result, bytes)
    assert b'Adapter test meal' in result


def test_pdf_adapter_export_produces_pdf_bytes(app, user, client):
    """PdfExportAdapter.export() returns a valid PDF binary."""
    from patterns.adapter import PdfExportAdapter
    from datetime import date

    client.post('/expenses/add', data={
        'title': 'PDF adapter test',
        'amount': '50',
        'category': 'Transport',
        'date': date.today().isoformat(),
    })

    with app.app_context():
        from services.report_service import build_report, parse_range
        from models.user import User
        u = User.query.filter_by(email='t@x.com').first()
        rng = parse_range(None, None)
        report = build_report(u, *rng)

    adapter = PdfExportAdapter()
    result = adapter.export(report, 'tester')
    assert isinstance(result, bytes)
    assert result.startswith(b'%PDF')

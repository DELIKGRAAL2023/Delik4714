import pytest
from datetime import date, datetime, timezone
from decimal import Decimal
from app import api
from app.support.errors import DomainError


def code(expected, operation):
    with pytest.raises(DomainError) as caught:
        operation()
    assert caught.value.code == expected

from app.domain.reporting import TransactionRecord
from app.support.types import money

def test_progression_report_currency_and_snapshot():
    service = api.create()
    stamp = datetime(2030, 5, 1, tzinfo=timezone.utc)
    first = TransactionRecord("T1", "C", "M", money("10"), "APPROVED", stamp)
    service.record(first)
    old = service.build("EUR")
    code("DUPLICATE_TRANSACTION", lambda: service.record(first))
    service.record(TransactionRecord("T2", "C", "M", money("7", "USD"), "APPROVED", stamp))
    assert service.build("USD").approved_total == money("7", "USD")
    assert service.build("EUR").approved_total == old.approved_total == money("10")
    assert len(old.rows) == 1

from app.domain.builders import ReportBuilder
from app.domain.reporting import Report

def test_progression_false_builder_error_preserves_records():
    calls = []
    class Once(ReportBuilder):
        def __bool__(self): return False
        def build(self, records, currency):
            calls.append((records, currency))
            if len(calls) == 1: raise DomainError("TEMPORARY")
            return Report("CONTROL", currency, ())
    service = api.create(builder=Once())
    item = TransactionRecord("T", "C", "M", money("1"), "APPROVED", datetime(2030,5,1,tzinfo=timezone.utc))
    service.record(item)
    code("TEMPORARY", lambda: service.build("EUR"))
    assert len(calls) == 1
    assert service.build("EUR").title == "CONTROL"
    assert calls == [((item,), "EUR"), ((item,), "EUR")]

from app.domain.builders import MerchantSummaryReportBuilder

def test_progression_summary_filters_after_grouping():
    stamp = datetime(2030,5,1,tzinfo=timezone.utc)
    records = [TransactionRecord("A1", "C", "M1", money("10"), "APPROVED", stamp),
               TransactionRecord("A2", "C", "M1", money("20"), "APPROVED", stamp),
               TransactionRecord("B1", "C", "M2", money("7"), "APPROVED", stamp),
               TransactionRecord("D1", "C", "M2", money("50"), "DECLINED", stamp)]
    result = MerchantSummaryReportBuilder(2).build(records, "EUR")
    assert len(result.rows) == 1 and result.rows[0].count == 2
    assert result.approved_total == money("30")
    assert MerchantSummaryReportBuilder(3).build(records, "EUR").approved_total == money("0")
    assert MerchantSummaryReportBuilder().build(records, "EUR").approved_total == money("37")
    service = api.create(builder=MerchantSummaryReportBuilder(2))
    for record in records: service.record(record)
    assert service.build("EUR").approved_total == money("30") and len(records) == 4
    for bad in (0, -1, True, 1.5):
        code("INVALID_CONFIG", lambda bad=bad: MerchantSummaryReportBuilder(bad))

from app.domain.builders import HighValueReportBuilder
from app.domain.reporting import TransactionRecord
from app.support.types import money

def test_progression_extra_lab06():
    stamp = datetime(2030, 1, 1, tzinfo=timezone.utc)
    rows = [TransactionRecord("T1", "C", "M", money("10"), "APPROVED", stamp),
            TransactionRecord("T2", "C", "M", money("30"), "APPROVED", stamp),
            TransactionRecord("T3", "C", "M", money("50"), "DECLINED", stamp)]
    result = HighValueReportBuilder(money("20")).build(rows, "EUR")
    assert len(result.rows) == 1 and result.approved_total == money("30")
    code("CURRENCY_MISMATCH", lambda: HighValueReportBuilder(money("20")).build(rows, "USD"))

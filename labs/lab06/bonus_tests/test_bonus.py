import pytest
from decimal import Decimal
from datetime import date, datetime, timezone, timedelta
from app import api
from app.support.errors import DomainError
from app.support.types import Repository, CheckResult, Money, money


def error(code, operation):
    with pytest.raises(DomainError) as caught:
        operation()
    assert caught.value.code == code


def invoke(service, method, *args, **kwargs):
    return api.call(service, method, *args, **kwargs)

def test_largest_row_and_tie():
    from app.domain.reporting import Report
    from app.support.types import ReportRow
    first=ReportRow("M1",1,money("10"),None)
    second=ReportRow("M2",1,money("10"),None)
    assert Report("R","EUR",(first,second)).largest_row() is first
    assert Report("R","EUR",()).largest_row() is None

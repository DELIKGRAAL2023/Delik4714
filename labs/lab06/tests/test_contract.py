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

STAMP=datetime(2030,5,1,tzinfo=timezone.utc)

def record(key="T1",amount="10",status="APPROVED",merchant="M1",code="EUR"):
    return api.make(key,"C1",merchant,money(amount,code),status,STAMP)

def prepared(mode=None):
    service=api.create() if mode is None else api.create(mode=mode)
    for item in (record(),record("T2","20","DECLINED"),record("T3","5"),record("T4","99",code="USD")):
        invoke(service,"record",item)
    return service

def test_history_ignores_declines_in_total_and_other_currency():
    service=prepared()
    report=invoke(service,"build","EUR")
    assert report.title=="История операций"
    assert [row.key for row in report.rows]==["T1","T2","T3"]
    assert report.approved_total==money("15")
    assert report.rows[1].amount==money("20")
    assert invoke(service,"build","EUR")==report

def test_new_repository_empty_with_explicit_currency():
    invoke(prepared(),"build","EUR")
    report=invoke(api.create(),"build","USD")
    assert report.rows==() and report.approved_total==money("0","USD")

from app.domain.reporting import TransactionRecord,Report
from app.support.types import ReportRow

def test_record_invariants():
    error("INVALID_AMOUNT",lambda:record(amount="0"))
    error("INVALID_STATUS",lambda:record(status="PENDING"))
    item=record()
    with pytest.raises((AttributeError,TypeError)):item.status="DECLINED"

def test_report_copies_rows_and_checks_currency():
    row=ReportRow("T",1,money("10"),"APPROVED")
    rows=[row]
    report=Report("R","EUR",rows)
    rows.clear()
    assert report.rows==(row,)
    error("CURRENCY_MISMATCH",lambda:Report("R","USD",[row]))

def test_duplicate_record_is_not_new_spending():
    service=prepared()
    error("DUPLICATE_TRANSACTION",lambda:service.record(record()))
    assert service.build("EUR").approved_total==money("15")

from app.domain.builders import ReportBuilder,TransactionHistoryReportBuilder,DeclinedTransactionsReportBuilder

def test_abc_is_abstract():
    with pytest.raises(TypeError):ReportBuilder()

def test_two_builders_preserve_shape_and_order():
    records=(record(),record("T2","20","DECLINED"),record("T3","5"),record("T4","9",code="USD"))
    history=TransactionHistoryReportBuilder().build(records,"EUR")
    declined=DeclinedTransactionsReportBuilder().build(records,"EUR")
    assert len(history.rows)==3 and history.approved_total==money("15")
    assert declined.title=="Отклонённые операции"
    assert tuple(row.key for row in declined.rows)==("T2",)
    assert declined.approved_total==money("0")
    assert DeclinedTransactionsReportBuilder().build((),"USD").rows==()

from app.services.reporting_service import ReportingService

def test_builder_is_used_and_results_do_not_accumulate():
    calls=[]
    class Control(ReportBuilder):
        def build(self,records,currency):
            calls.append(records)
            return Report("Контроль",currency,())
    repo=Repository("transaction_id","DUPLICATE_TRANSACTION")
    item=repo.add(record())
    assert ReportingService(repo,Control()).build("EUR").title=="Контроль"
    assert calls==[(item,)]
    service=ReportingService(repo,TransactionHistoryReportBuilder())
    assert service.build("EUR")==service.build("EUR")
    assert len(service.build("EUR").rows)==1
    assert repo.all()==(item,)

def test_builder_errors_do_not_change_records():
    class Broken(ReportBuilder):
        def build(self,*args):raise DomainError("BUILD_FAILED")
    class Wrong(ReportBuilder):
        def build(self,*args):return []
    repo=Repository("transaction_id")
    item=repo.add(record())
    error("BUILD_FAILED",lambda:ReportingService(repo,Broken()).build("EUR"))
    error("INVALID_REPORT",lambda:ReportingService(repo,Wrong()).build("EUR"))
    assert repo.all()==(item,)

from app.domain.builders import MerchantSummaryReportBuilder

def test_merchant_summary_uses_only_successes_and_sorts():
    records=(record("T1","7",merchant="M2"),record("T2","10"),record("T3","5"),
             record("T4","100","DECLINED"),record("T5","99",code="USD"))
    result=MerchantSummaryReportBuilder().build(records,"EUR")
    assert result.title=="Итоги по магазинам"
    assert tuple((r.key,r.count,r.amount,r.status) for r in result.rows)==(("M1",2,money("15"),None),("M2",1,money("7"),None))
    assert result.approved_total==money("22")
    assert MerchantSummaryReportBuilder().build((record(status="DECLINED"),),"EUR").rows==()

def test_summary_registered():
    service=api.create(mode="merchant_summary")
    service.record(record())
    result=service.build("EUR")
    assert result.title=="Итоги по магазинам" and result.rows[0].key=="M1"

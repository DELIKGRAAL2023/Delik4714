from app.domain.reporting import TransactionRecord,Report
from app.domain.builders import TransactionHistoryReportBuilder,DeclinedTransactionsReportBuilder
from app.support.types import validate_report,currency,select_records,record_row,total_money


class ReportingService:
    def __init__(self,repository,builder):
        self._repository=repository
        self._builder=builder

    def record(self,record):
        return self._repository.add(record)

    def build(self,code):
        currency(code)
        result=self._builder.build(self._repository.all(),code)
        return validate_report(result,code)

def make_entity(*args, **kwargs):
    return TransactionRecord(*args, **kwargs)


def invoke(service, method, *args, **kwargs):
    return getattr(service, method)(*args, **kwargs)


def view(entity):
    return {'transaction_id': entity.transaction_id, 'customer_id': entity.customer_id, 'merchant_id': entity.merchant_id, 'amount': entity.amount, 'status': entity.status, 'timestamp': entity.timestamp}

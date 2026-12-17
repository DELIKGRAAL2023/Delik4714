from app.support.errors import DomainError
from app.support.money import Money
from abc import ABC,abstractmethod
from app.domain.reporting import Report
from app.support.types import select_records,record_row,merchant_rows


class ReportBuilder(ABC):
    @abstractmethod
    def build(self,records,currency):
        raise NotImplementedError


class TransactionHistoryReportBuilder(ReportBuilder):
    def build(self,records,currency):
        rows=tuple(record_row(record) for record in select_records(records,currency))
        return Report("История операций",currency,rows)


class DeclinedTransactionsReportBuilder(ReportBuilder):
    def build(self,records,currency):
        rows=tuple(record_row(record) for record in select_records(records,currency,"DECLINED"))
        return Report("Отклонённые операции",currency,rows)


class MerchantSummaryReportBuilder(ReportBuilder):
    def __init__(self, minimum_count=1):
        if type(minimum_count) is not int or minimum_count < 1:
            raise DomainError("INVALID_CONFIG")
        self.minimum_count = minimum_count

    def build(self, records, currency):
        rows = merchant_rows(records, currency)
        rows = tuple(
            row for row in rows
            if row.count >= self.minimum_count
        )
        return Report("Итоги по магазинам", currency, rows)

class HighValueReportBuilder(ReportBuilder):

    def __init__(self, minimum):
        if (
            not isinstance(minimum, Money)
            or minimum.amount <= 0
        ):
            raise DomainError("INVALID_CONFIG")

        self._minimum = minimum

    def build(self, records, currency):
        if self._minimum.currency != currency:
            raise DomainError("CURRENCY_MISMATCH")

        approved = select_records(
            records,
            currency,
            "APPROVED"
        )

        rows = tuple(
            record_row(record)
            for record in approved
            if record.amount.amount >= self._minimum.amount
        )

        return Report(
            "Крупные операции",
            currency,
            rows
        )
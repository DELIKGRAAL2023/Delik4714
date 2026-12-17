from app.services.reporting_service import ReportingService
from app.support.types import Repository, choice
from app.domain.builders import (
    TransactionHistoryReportBuilder,
    DeclinedTransactionsReportBuilder,
    MerchantSummaryReportBuilder,
)


def build_service(repository=None, builder=None, mode="history"):
    choices = {
        "history": TransactionHistoryReportBuilder,
        "declined": DeclinedTransactionsReportBuilder,
        "merchant_summary": MerchantSummaryReportBuilder,
    }

    choice(mode, choices, "INVALID_CONFIG")
    builder = choices[mode]() if builder is None else builder

    return ReportingService(
        repository if repository is not None
        else Repository("transaction_id", "DUPLICATE_TRANSACTION"),
        builder
    )
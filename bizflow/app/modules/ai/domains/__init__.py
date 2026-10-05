"""Package initializer loading all operational domain tools into registry."""

from app.modules.ai.domains.analytics import GetBusinessMetricsReportTool
from app.modules.ai.domains.audit import SearchAuditLogsTool
from app.modules.ai.domains.billing import GetBillingSummaryTool
from app.modules.ai.domains.catalog import SearchCatalogProductsTool
from app.modules.ai.domains.crm import PrepareCustomerCreateTool, SearchCustomersTool
from app.modules.ai.domains.finance import GetOutstandingInvoicesSummaryTool
from app.modules.ai.domains.integrations import ListIntegrationsTool
from app.modules.ai.domains.inventory import CheckStockLevelsTool
from app.modules.ai.domains.marketplace import ListMarketplaceProductsTool
from app.modules.ai.domains.payments import ListPaymentTransactionsTool
from app.modules.ai.domains.purchasing import (
    ListPurchaseOrdersTool,
    PreparePurchaseOrderTool,
)
from app.modules.ai.domains.sales import CreateSalesOrderTool, GetSalesPerformanceSummaryTool

__all__ = [
    "CheckStockLevelsTool",
    "CreateSalesOrderTool",
    "GetBillingSummaryTool",
    "GetBusinessMetricsReportTool",
    "GetOutstandingInvoicesSummaryTool",
    "GetSalesPerformanceSummaryTool",
    "ListIntegrationsTool",
    "ListMarketplaceProductsTool",
    "ListPaymentTransactionsTool",
    "ListPurchaseOrdersTool",
    "PrepareCustomerCreateTool",
    "PreparePurchaseOrderTool",
    "SearchAuditLogsTool",
    "SearchCatalogProductsTool",
    "SearchCustomersTool",
]

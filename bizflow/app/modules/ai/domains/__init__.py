"""Package initializer loading all operational domain tools into registry."""

from app.modules.ai.domains.analytics import GetBusinessMetricsReportTool
from app.modules.ai.domains.audit import SearchAuditLogsTool
from app.modules.ai.domains.catalog import SearchCatalogProductsTool
from app.modules.ai.domains.crm import CreateCustomerTool, SearchCustomersTool
from app.modules.ai.domains.finance import GetOutstandingInvoicesSummaryTool
from app.modules.ai.domains.inventory import CheckStockLevelsTool
from app.modules.ai.domains.purchasing import CreatePurchaseOrderTool
from app.modules.ai.domains.sales import CreateSalesOrderTool, GetSalesPerformanceSummaryTool

__all__ = [
    "SearchCustomersTool",
    "CreateCustomerTool",
    "GetSalesPerformanceSummaryTool",
    "CreateSalesOrderTool",
    "CheckStockLevelsTool",
    "CreatePurchaseOrderTool",
    "SearchCatalogProductsTool",
    "GetBusinessMetricsReportTool",
    "SearchAuditLogsTool",
    "GetOutstandingInvoicesSummaryTool",
]

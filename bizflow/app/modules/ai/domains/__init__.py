"""Package initializer loading all operational domain tools into registry."""

from app.modules.ai.tools.domains.crm import SearchCustomersTool, CreateCustomerTool
from app.modules.ai.tools.domains.sales import GetSalesPerformanceSummaryTool, CreateSalesOrderTool
from app.modules.ai.tools.domains.inventory import CheckStockLevelsTool
from app.modules.ai.tools.domains.purchasing import CreatePurchaseOrderTool
from app.modules.ai.tools.domains.catalog import SearchCatalogProductsTool
from app.modules.ai.tools.domains.analytics import GetBusinessMetricsReportTool
from app.modules.ai.tools.domains.audit import SearchAuditLogsTool
from app.modules.ai.tools.domains.finance import GetOutstandingInvoicesSummaryTool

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
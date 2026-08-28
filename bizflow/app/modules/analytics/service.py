"""Analytics module business logic layer.

Implements analytics operations with tenant data-integrity checks and
data aggregation.

Authorization is NOT this service's responsibility. By the time any
method here runs, Access.require_permission() has already confirmed
the actor is entitled to perform the requested operation at the
requested organization scope — that decision is made once, at the API
boundary, in app.core.dependencies.

What this service still does — and must keep doing — is DOMAIN
validation: confirming that a specific resource (report, dashboard,
widget, schedule, export) actually belongs to the organization the
caller is scoped to. That is tenant-data-integrity, not authorization:
it stops one org's request from touching another org's row by ID
collision or client error, but it never asks "is this actor allowed
to do this" — Access already answered that.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any, Optional, Tuple
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ResourceNotFoundError, ValidationError
from app.core.logging import get_logger
from app.modules.analytics.models import (
    AnalyticsReport,
    ReportSchedule,
    ReportExport,
    AnalyticsDashboard,
    DashboardWidget,
)
from app.modules.analytics.repository import (
    AnalyticsReportRepository,
    ReportScheduleRepository,
    ReportExportRepository,
    AnalyticsDashboardRepository,
    DashboardWidgetRepository,
)
from app.modules.analytics.enums import (
    ReportStatus,
    ReportFormat,
    ReportFrequency,
    WidgetType,
)
from app.modules.sales.repository import SalesOrderRepository
from app.modules.inventory.repository import StockBalanceRepository
from app.modules.crm.repository import CustomerRepository
from app.modules.finance.repository import ReceivableRepository, PayableRepository
from app.modules.catalog.repository import ProductRepository

logger = get_logger(__name__)


class AnalyticsService:
    """Analytics service with tenant data-integrity checks and data aggregation."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize analytics service."""
        self._session = session
        self._report_repo = AnalyticsReportRepository(session)
        self._schedule_repo = ReportScheduleRepository(session)
        self._export_repo = ReportExportRepository(session)
        self._dashboard_repo = AnalyticsDashboardRepository(session)
        self._widget_repo = DashboardWidgetRepository(session)

        # Domain repositories for data aggregation
        self._sales_repo = SalesOrderRepository(session)
        self._stock_repo = StockBalanceRepository(session)
        self._customer_repo = CustomerRepository(session)
        self._receivable_repo = ReceivableRepository(session)
        self._payable_repo = PayableRepository(session)
        self._product_repo = ProductRepository(session)

    # ===== Domain Validation (tenant data integrity — NOT authorization) =====

    @staticmethod
    def _ensure_belongs_to_organization(resource_organization_id: UUID, organization_id: UUID) -> None:
        """Confirm a resource belongs to the caller's organization scope.

        This is a domain/data-integrity check, not an authorization
        decision — the actor's right to act at this organization scope
        was already established by Access.require_permission() at the
        API boundary. This only guards against cross-tenant resource
        access (e.g. a report_id from another org supplied by mistake
        or malice).
        """
        if resource_organization_id != organization_id:
            raise ResourceNotFoundError("Resource not found in this organization")

    # ===== Analytics Data =====

    async def get_sales_analytics(
        self,
        organization_id: UUID,
        user_id: UUID,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        period: str = "month",
    ) -> dict[str, Any]:
        """Get sales analytics."""
        # Set date range
        if not end_date:
            end_date = datetime.utcnow()
        if not start_date:
            if period == "today":
                start_date = end_date.replace(hour=0, minute=0, second=0, microsecond=0)
            elif period == "yesterday":
                start_date = (end_date - timedelta(days=1)).replace(
                    hour=0, minute=0, second=0, microsecond=0
                )
                end_date = start_date + timedelta(days=1)
            elif period == "week":
                start_date = end_date - timedelta(days=7)
            elif period == "month":
                start_date = end_date - timedelta(days=30)
            elif period == "quarter":
                start_date = end_date - timedelta(days=90)
            elif period == "year":
                start_date = end_date - timedelta(days=365)
            else:
                start_date = end_date - timedelta(days=30)

        # Get orders in date range
        orders, total_orders = await self._sales_repo.get_by_organization(
            organization_id=organization_id,
            limit=1000,
            start_date=start_date,
            end_date=end_date,
        )

        # Calculate metrics
        total_revenue = sum(o.total for o in orders if o.total)
        avg_order_value = total_revenue / len(orders) if orders else Decimal(0)

        # Get top products
        product_sales = {}
        for order in orders:
            for item in order.items:
                product_id = str(item.product_id)
                if product_id not in product_sales:
                    product_sales[product_id] = {
                        "product_id": item.product_id,
                        "quantity": 0,
                        "revenue": Decimal(0),
                    }
                product_sales[product_id]["quantity"] += item.quantity
                product_sales[product_id]["revenue"] += item.total

        top_products = sorted(
            product_sales.values(),
            key=lambda x: x["revenue"],
            reverse=True,
        )[:10]

        # Get top customers
        customer_sales = {}
        for order in orders:
            customer_id = str(order.customer_id)
            if customer_id not in customer_sales:
                customer_sales[customer_id] = {
                    "customer_id": order.customer_id,
                    "order_count": 0,
                    "revenue": Decimal(0),
                }
            customer_sales[customer_id]["order_count"] += 1
            customer_sales[customer_id]["revenue"] += order.total

        top_customers = sorted(
            customer_sales.values(),
            key=lambda x: x["revenue"],
            reverse=True,
        )[:10]

        # Orders by status
        status_counts = {}
        for order in orders:
            status = order.status.value if hasattr(order.status, 'value') else str(order.status)
            status_counts[status] = status_counts.get(status, 0) + 1

        return {
            "total_orders": len(orders),
            "total_revenue": float(total_revenue),
            "average_order_value": float(avg_order_value),
            "orders_by_status": [{"status": k, "count": v} for k, v in status_counts.items()],
            "top_products": [
                {
                    "product_id": str(p["product_id"]),
                    "quantity": p["quantity"],
                    "revenue": float(p["revenue"]),
                }
                for p in top_products
            ],
            "top_customers": [
                {
                    "customer_id": str(c["customer_id"]),
                    "order_count": c["order_count"],
                    "revenue": float(c["revenue"]),
                }
                for c in top_customers
            ],
            "period_start": start_date.isoformat(),
            "period_end": end_date.isoformat(),
        }

    async def get_inventory_analytics(
        self,
        organization_id: UUID,
        user_id: UUID,
        warehouse_id: Optional[UUID] = None,
    ) -> dict[str, Any]:
        """Get inventory analytics."""
        # Get stock balances
        if warehouse_id:
            balances, total = await self._stock_repo.get_by_warehouse(
                warehouse_id=warehouse_id,
                limit=1000,
            )
        else:
            balances, total = await self._stock_repo.get_by_organization(
                organization_id=organization_id,
                limit=1000,
            )

        # Calculate metrics
        total_products = len(balances)
        total_stock_value = Decimal(0)
        low_stock = 0
        out_of_stock = 0
        overstocked = 0

        for balance in balances:
            if balance.quantity_on_hand:
                # Estimate stock value (simplified)
                total_stock_value += balance.quantity_on_hand * Decimal(10)  # Placeholder

            if balance.is_low_stock():
                low_stock += 1
            if balance.is_out_of_stock():
                out_of_stock += 1
            if balance.is_overstocked():
                overstocked += 1

        return {
            "total_products": total_products,
            "total_stock_value": float(total_stock_value),
            "low_stock_items": low_stock,
            "out_of_stock_items": out_of_stock,
            "overstocked_items": overstocked,
            "stock_turnover_rate": 0.0,  # Would need historical data
            "days_of_inventory": 0.0,
            "top_moving_products": [],
            "slow_moving_products": [],
            "period_start": datetime.utcnow().isoformat(),
            "period_end": datetime.utcnow().isoformat(),
        }

    async def get_customer_analytics(
        self,
        organization_id: UUID,
        user_id: UUID,
        period: str = "month",
    ) -> dict[str, Any]:
        """Get customer analytics."""
        end_date = datetime.utcnow()
        if period == "month":
            start_date = end_date - timedelta(days=30)
        elif period == "quarter":
            start_date = end_date - timedelta(days=90)
        elif period == "year":
            start_date = end_date - timedelta(days=365)
        else:
            start_date = end_date - timedelta(days=30)

        # Get customers
        customers, total = await self._customer_repo.get_by_organization(
            organization_id=organization_id,
            limit=1000,
        )

        # Get orders for date range
        orders, _ = await self._sales_repo.get_by_organization(
            organization_id=organization_id,
            limit=1000,
            start_date=start_date,
            end_date=end_date,
        )

        # Calculate metrics
        active_customers = len(set(o.customer_id for o in orders))
        total_revenue = sum(o.total for o in orders if o.total)

        return {
            "total_customers": len(customers),
            "new_customers": 0,  # Would need customer creation date
            "active_customers": active_customers,
            "churned_customers": 0,
            "customer_lifetime_value": float(total_revenue / len(customers) if customers else 0),
            "average_order_value": float(total_revenue / len(orders) if orders else 0),
            "customer_segments": [],
            "top_customers": [],
            "period_start": start_date.isoformat(),
            "period_end": end_date.isoformat(),
        }

    async def get_financial_analytics(
        self,
        organization_id: UUID,
        user_id: UUID,
        period: str = "month",
    ) -> dict[str, Any]:
        """Get financial analytics."""
        end_date = datetime.utcnow()
        if period == "month":
            start_date = end_date - timedelta(days=30)
        elif period == "quarter":
            start_date = end_date - timedelta(days=90)
        elif period == "year":
            start_date = end_date - timedelta(days=365)
        else:
            start_date = end_date - timedelta(days=30)

        # Get receivables
        receivables, _ = await self._receivable_repo.get_by_organization(
            organization_id=organization_id,
            limit=1000,
        )

        # Get payables
        payables, _ = await self._payable_repo.get_by_organization(
            organization_id=organization_id,
            limit=1000,
        )

        total_receivable = sum(r.balance for r in receivables)
        total_payable = sum(p.balance for p in payables)

        # Get sales for revenue
        orders, _ = await self._sales_repo.get_by_organization(
            organization_id=organization_id,
            limit=1000,
            start_date=start_date,
            end_date=end_date,
        )

        total_revenue = sum(o.total for o in orders if o.total)

        return {
            "total_revenue": float(total_revenue),
            "total_expenses": 0.0,  # Would need expense tracking
            "net_profit": float(total_revenue),
            "profit_margin": 0.0,
            "accounts_receivable": float(total_receivable),
            "accounts_payable": float(total_payable),
            "revenue_by_month": [],
            "expense_by_category": [],
            "period_start": start_date.isoformat(),
            "period_end": end_date.isoformat(),
        }

    # ===== Report Operations =====

    async def create_report(
        self,
        organization_id: UUID,
        user_id: UUID,
        name: str,
        report_type: str,
        config: dict[str, Any],
        **kwargs: Any,
    ) -> AnalyticsReport:
        """Create a new report."""
        report = await self._report_repo.create(
            organization_id=organization_id,
            name=name,
            type=report_type,
            config=config,
            **kwargs,
        )

        logger.info(
            "analytics_report_created",
            report_id=str(report.id),
            organization_id=str(organization_id),
            user_id=str(user_id),
        )

        return report

    async def get_report(
        self,
        report_id: UUID,
        user_id: UUID,
        organization_id: UUID,
    ) -> AnalyticsReport:
        """Get a report by ID."""
        report = await self._report_repo.get_by_id_or_raise(report_id)
        self._ensure_belongs_to_organization(report.organization_id, organization_id)
        return report

    async def get_reports(
        self,
        organization_id: UUID,
        user_id: UUID,
        limit: int = 100,
        offset: int = 0,
        **filters: Any,
    ) -> Tuple[list[AnalyticsReport], int]:
        """Get reports with filters."""
        return await self._report_repo.get_by_organization(
            organization_id=organization_id,
            limit=limit,
            offset=offset,
            **filters,
        )

    async def update_report(
        self,
        report_id: UUID,
        organization_id: UUID,
        user_id: UUID,
        updates: dict[str, Any],
    ) -> AnalyticsReport:
        """Update a report."""
        report = await self._report_repo.get_by_id_or_raise(report_id)
        self._ensure_belongs_to_organization(report.organization_id, organization_id)

        report = await self._report_repo.update(report, **updates)

        logger.info(
            "analytics_report_updated",
            report_id=str(report.id),
            user_id=str(user_id),
        )

        return report

    async def delete_report(
        self,
        report_id: UUID,
        organization_id: UUID,
        user_id: UUID,
    ) -> None:
        """Delete a report."""
        report = await self._report_repo.get_by_id_or_raise(report_id)
        self._ensure_belongs_to_organization(report.organization_id, organization_id)

        await self._report_repo.delete(report)

        logger.info(
            "analytics_report_deleted",
            report_id=str(report_id),
            user_id=str(user_id),
        )

    async def generate_report(
        self,
        report_id: UUID,
        user_id: UUID | None,
        organization_id: UUID,
    ) -> AnalyticsReport:
        """Generate a report.

        `user_id` may be None when invoked from `process_schedules`,
        a system-initiated background job that runs outside the HTTP
        request/Access boundary entirely (there is no actor to
        authorize) rather than as a proxy for skipping authorization.
        """
        report = await self._report_repo.get_by_id_or_raise(report_id)
        self._ensure_belongs_to_organization(report.organization_id, organization_id)

        # Generate report data based on type
        if report.type == "sales":
            data = await self.get_sales_analytics(
                organization_id=report.organization_id,
                user_id=user_id,
                **report.config,
            )
        elif report.type == "inventory":
            data = await self.get_inventory_analytics(
                organization_id=report.organization_id,
                user_id=user_id,
                **report.config,
            )
        elif report.type == "customer":
            data = await self.get_customer_analytics(
                organization_id=report.organization_id,
                user_id=user_id,
                **report.config,
            )
        elif report.type == "financial":
            data = await self.get_financial_analytics(
                organization_id=report.organization_id,
                user_id=user_id,
                **report.config,
            )
        else:
            data = {"message": "Report type not implemented"}

        report.complete(data)
        await self._session.flush()

        logger.info(
            "analytics_report_generated",
            report_id=str(report.id),
            user_id=str(user_id) if user_id else None,
        )

        return report

    # ===== Dashboard Operations =====

    async def create_dashboard(
        self,
        organization_id: UUID,
        user_id: UUID,
        name: str,
        **kwargs: Any,
    ) -> AnalyticsDashboard:
        """Create a new dashboard."""
        # If this is default, clear other defaults
        if kwargs.get("is_default"):
            default = await self._dashboard_repo.get_default(organization_id)
            if default:
                await self._dashboard_repo.update(default, is_default=False)

        dashboard = await self._dashboard_repo.create(
            organization_id=organization_id,
            name=name,
            **kwargs,
        )

        logger.info(
            "analytics_dashboard_created",
            dashboard_id=str(dashboard.id),
            user_id=str(user_id),
        )

        return dashboard

    async def get_dashboard(
        self,
        dashboard_id: UUID,
        user_id: UUID,
        organization_id: UUID,
    ) -> AnalyticsDashboard:
        """Get a dashboard by ID."""
        dashboard = await self._dashboard_repo.get_by_id_or_raise(dashboard_id)
        self._ensure_belongs_to_organization(dashboard.organization_id, organization_id)
        return dashboard

    async def get_dashboards(
        self,
        organization_id: UUID,
        user_id: UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> Tuple[list[AnalyticsDashboard], int]:
        """Get dashboards."""
        return await self._dashboard_repo.get_by_organization(
            organization_id=organization_id,
            limit=limit,
            offset=offset,
        )

    async def update_dashboard(
        self,
        dashboard_id: UUID,
        organization_id: UUID,
        user_id: UUID,
        updates: dict[str, Any],
    ) -> AnalyticsDashboard:
        """Update a dashboard."""
        dashboard = await self._dashboard_repo.get_by_id_or_raise(dashboard_id)
        self._ensure_belongs_to_organization(dashboard.organization_id, organization_id)

        dashboard = await self._dashboard_repo.update(dashboard, **updates)

        logger.info(
            "analytics_dashboard_updated",
            dashboard_id=str(dashboard.id),
            user_id=str(user_id),
        )

        return dashboard

    async def delete_dashboard(
        self,
        dashboard_id: UUID,
        organization_id: UUID,
        user_id: UUID,
    ) -> None:
        """Delete a dashboard."""
        dashboard = await self._dashboard_repo.get_by_id_or_raise(dashboard_id)
        self._ensure_belongs_to_organization(dashboard.organization_id, organization_id)

        await self._dashboard_repo.delete(dashboard)

        logger.info(
            "analytics_dashboard_deleted",
            dashboard_id=str(dashboard_id),
            user_id=str(user_id),
        )

    async def add_widget(
        self,
        dashboard_id: UUID,
        organization_id: UUID,
        user_id: UUID,
        widget_type: WidgetType,
        title: str,
        config: dict[str, Any],
        **kwargs: Any,
    ) -> DashboardWidget:
        """Add a widget to a dashboard."""
        dashboard = await self._dashboard_repo.get_by_id_or_raise(dashboard_id)
        self._ensure_belongs_to_organization(dashboard.organization_id, organization_id)

        widget = await self._widget_repo.create(
            dashboard_id=dashboard_id,
            type=widget_type,
            title=title,
            config=config,
            **kwargs,
        )

        logger.info(
            "dashboard_widget_added",
            widget_id=str(widget.id),
            dashboard_id=str(dashboard_id),
            user_id=str(user_id),
        )

        return widget

    async def update_widget(
        self,
        widget_id: UUID,
        organization_id: UUID,
        user_id: UUID,
        updates: dict[str, Any],
    ) -> DashboardWidget:
        """Update a widget."""
        widget = await self._widget_repo.get_by_id_or_raise(widget_id)

        dashboard = await self._dashboard_repo.get_by_id(widget.dashboard_id)
        if dashboard:
            self._ensure_belongs_to_organization(dashboard.organization_id, organization_id)

        widget = await self._widget_repo.update(widget, **updates)

        logger.info(
            "dashboard_widget_updated",
            widget_id=str(widget.id),
            user_id=str(user_id),
        )

        return widget

    async def delete_widget(
        self,
        widget_id: UUID,
        organization_id: UUID,
        user_id: UUID,
    ) -> None:
        """Delete a widget from a dashboard."""
        widget = await self._widget_repo.get_by_id_or_raise(widget_id)

        dashboard = await self._dashboard_repo.get_by_id(widget.dashboard_id)
        if dashboard:
            self._ensure_belongs_to_organization(dashboard.organization_id, organization_id)

        await self._widget_repo.delete(widget)

        logger.info(
            "dashboard_widget_deleted",
            widget_id=str(widget_id),
            user_id=str(user_id),
        )

    async def reorder_widgets(
        self,
        dashboard_id: UUID,
        organization_id: UUID,
        user_id: UUID,
        widget_order: list[UUID],
    ) -> None:
        """Reorder widgets in a dashboard."""
        dashboard = await self._dashboard_repo.get_by_id_or_raise(dashboard_id)
        self._ensure_belongs_to_organization(dashboard.organization_id, organization_id)

        await self._widget_repo.reorder(dashboard_id, widget_order)

        logger.info(
            "dashboard_widgets_reordered",
            dashboard_id=str(dashboard_id),
            user_id=str(user_id),
        )

    # ===== Schedule Operations =====

    async def create_schedule(
        self,
        report_id: UUID,
        organization_id: UUID,
        user_id: UUID,
        frequency: ReportFrequency,
        recipients: list[str],
        **kwargs: Any,
    ) -> ReportSchedule:
        """Create a report schedule."""
        report = await self._report_repo.get_by_id_or_raise(report_id)
        self._ensure_belongs_to_organization(report.organization_id, organization_id)

        schedule = await self._schedule_repo.create(
            report_id=report_id,
            frequency=frequency,
            recipients=recipients,
            **kwargs,
        )

        logger.info(
            "report_schedule_created",
            schedule_id=str(schedule.id),
            report_id=str(report_id),
            user_id=str(user_id),
        )

        return schedule

    async def update_schedule(
        self,
        schedule_id: UUID,
        organization_id: UUID,
        user_id: UUID,
        updates: dict[str, Any],
    ) -> ReportSchedule:
        """Update a report schedule."""
        schedule = await self._schedule_repo.get_by_id_or_raise(schedule_id)
        report = await self._report_repo.get_by_id(schedule.report_id)
        if report:
            self._ensure_belongs_to_organization(report.organization_id, organization_id)

        schedule = await self._schedule_repo.update(schedule, **updates)

        logger.info(
            "report_schedule_updated",
            schedule_id=str(schedule.id),
            user_id=str(user_id),
        )

        return schedule

    async def delete_schedule(
        self,
        schedule_id: UUID,
        organization_id: UUID,
        user_id: UUID,
    ) -> None:
        """Delete a report schedule."""
        schedule = await self._schedule_repo.get_by_id_or_raise(schedule_id)
        report = await self._report_repo.get_by_id(schedule.report_id)
        if report:
            self._ensure_belongs_to_organization(report.organization_id, organization_id)

        await self._schedule_repo.delete(schedule)

        logger.info(
            "report_schedule_deleted",
            schedule_id=str(schedule_id),
            user_id=str(user_id),
        )

    async def process_schedules(self) -> int:
        """Process pending report schedules.

        System-initiated background job — runs outside the HTTP
        request/Access boundary, so there is no actor to authorize.
        """
        schedules = await self._schedule_repo.get_pending_schedules()
        processed = 0

        for schedule in schedules:
            try:
                # Generate the report
                report = await self._report_repo.get_by_id(schedule.report_id)
                if report:
                    # Generate report data
                    await self.generate_report(report.id, None, report.organization_id)

                    # Update schedule
                    schedule.last_run_at = datetime.utcnow()
                    schedule.next_run_at = schedule.calculate_next_run()
                    await self._session.flush()
                    processed += 1
            except Exception as e:
                logger.error(
                    "schedule_processing_failed",
                    schedule_id=str(schedule.id),
                    error=str(e),
                )

        return processed

    # ===== Export Operations =====

    async def export_report(
        self,
        report_id: UUID,
        organization_id: UUID,
        user_id: UUID,
        format: ReportFormat,
    ) -> ReportExport:
        """Export a report in the specified format."""
        report = await self._report_repo.get_by_id_or_raise(report_id)
        self._ensure_belongs_to_organization(report.organization_id, organization_id)

        file_key = f"reports/{report.organization_id}/{report.id}/report.{format.value}"

        export = await self._export_repo.create(
            report_id=report.id,
            format=format,
            file_key=file_key,
            expires_at=datetime.utcnow() + timedelta(days=7),
        )

        export.url = f"/api/v1/analytics/exports/{export.id}/download"

        await self._session.flush()

        logger.info(
            "analytics_report_exported",
            export_id=str(export.id),
            report_id=str(report_id),
            user_id=str(user_id),
        )

        return export

    async def download_export(
        self,
        export_id: UUID,
        organization_id: UUID,
        user_id: UUID,
    ) -> ReportExport:
        """Fetch an export for download."""
        export = await self._export_repo.get_by_id_or_raise(export_id)
        report = await self._report_repo.get_by_id(export.report_id)
        if report:
            self._ensure_belongs_to_organization(report.organization_id, organization_id)

        # Record download
        export.record_download()
        await self._session.flush()

        logger.info(
            "analytics_export_downloaded",
            export_id=str(export_id),
            user_id=str(user_id),
        )

        return export
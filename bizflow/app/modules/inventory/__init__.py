"""Inventory module — stock balances, movements, transfers, and reservations.

This module provides comprehensive inventory management including:
- Real-time stock balance tracking
- Inventory movements (inbound, outbound, adjustments)
- Stock reservations for orders
- Warehouse transfers
- Low stock alerts
- Inventory reconciliation
"""

from app.modules.inventory.models import (
    StockBalance,
    InventoryMovement,
    InventoryMovementItem,
    StockReservation,
    StockTransfer,
    StockTransferItem,
    InventoryCount,
    InventoryCountItem,
    LowStockAlert,
)
from app.modules.inventory.routes import router
from app.modules.inventory.service import InventoryService
from app.modules.inventory.repository import (
    StockBalanceRepository,
    InventoryMovementRepository,
    StockReservationRepository,
    StockTransferRepository,
    InventoryCountRepository,
    LowStockAlertRepository,
)
from app.modules.inventory.schemas import (
    StockBalanceResponse,
    InventoryMovementCreateRequest,
    InventoryMovementResponse,
    StockReservationCreateRequest,
    StockReservationResponse,
    StockTransferCreateRequest,
    StockTransferResponse,
    InventoryCountCreateRequest,
    InventoryCountResponse,
    LowStockAlertResponse,
    StockAdjustmentRequest,
    StockTransferConfirmRequest,
)

__all__ = [
    # Models
    "StockBalance",
    "InventoryMovement",
    "InventoryMovementItem",
    "StockReservation",
    "StockTransfer",
    "StockTransferItem",
    "InventoryCount",
    "InventoryCountItem",
    "LowStockAlert",
    # Routes
    "router",
    # Services
    "InventoryService",
    # Repositories
    "StockBalanceRepository",
    "InventoryMovementRepository",
    "StockReservationRepository",
    "StockTransferRepository",
    "InventoryCountRepository",
    "LowStockAlertRepository",
    # Schemas
    "StockBalanceResponse",
    "InventoryMovementCreateRequest",
    "InventoryMovementResponse",
    "StockReservationCreateRequest",
    "StockReservationResponse",
    "StockTransferCreateRequest",
    "StockTransferResponse",
    "InventoryCountCreateRequest",
    "InventoryCountResponse",
    "LowStockAlertResponse",
    "StockAdjustmentRequest",
    "StockTransferConfirmRequest",
]
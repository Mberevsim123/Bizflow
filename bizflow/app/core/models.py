"""Import all SQLAlchemy models for metadata registration."""

from app.modules.organization import models as organization_models
from app.modules.identity import models as identity_models
from app.modules.access import models as access_models
from app.modules.catalog import models as catalog_models
from app.modules.inventory import models as inventory_models
from app.modules.crm import models as crm_models
from app.modules.sales import models as sales_models
from app.modules.purchasing import models as purchasing_models
from app.modules.finance import models as finance_models
from app.modules.billing import models as billing_models
from app.modules.audit import models as audit_models
from app.modules.ai import models as ai_models
from app.modules.analytics import models as analytics_models
from app.modules.integrations import models as integrations_models

__all__ = [
    "organization_models",
    "identity_models",
    "access_models",
    "catalog_models",
    "inventory_models",
    "crm_models",
    "sales_models",
    "purchasing_models",
    "finance_models",
    "billing_models",
    "audit_models",
    "ai_models",
    "analytics_models",
    "integrations_models",
]
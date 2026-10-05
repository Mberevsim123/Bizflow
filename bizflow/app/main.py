"""FastAPI application entry point.

Configures the application, middleware, exception handlers, and routes.
"""
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

# Try to import settings with error handling
try:
    from app.core.config import settings
except Exception as e:
    print(f"ERROR: Failed to load configuration: {e}")
    print("Please ensure .env file exists with required variables.")
    raise

from app.common.responses import ErrorResponse
from app.core.database import AsyncSessionLocal
from app.core.exceptions import BizFlowError, bizflow_error_to_http
from app.core.logging import configure_logging, get_logger
from app.infrastructure.cache import close_redis
from app.modules.access.models import ScopeType
from app.modules.access.permissions import register_all_permissions
from app.modules.access.routes import register_scope_validator
from app.modules.access.service import AccessService
from app.modules.ai.chat_routes import chat_router
from app.modules.ai.routes import router as ai_system_router
from app.modules.ai.tools import register_read_tools
from app.modules.payments.providers import register_configured_payment_providers

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler.

    Handles startup, scope validator registration, and shutdown events.
    """
    # Startup
    try:
        configure_logging()
        logger.info("logging_configured")
    except Exception as e:
        print(f"WARNING: Failed to configure logging: {e}")

    # Register all in-memory permissions
    try:
        register_all_permissions()
        logger.info("permissions_registered")
    except Exception as e:
        logger.warning("Failed to register permissions in-memory", error=str(e))

    try:
        register_configured_payment_providers(settings)
    except Exception as e:
        logger.warning("Failed to register payment providers", error=str(e))

    # Bootstrap and synchronize database permission catalog
    try:
        async with AsyncSessionLocal() as session:
            access_service = AccessService(session)
            created, updated = await access_service.bootstrap_permissions()
            synced_roles = await access_service.sync_managed_organization_role_templates()
            await session.commit()
            logger.info(
                "permissions_db_bootstrapped",
                created=created,
                updated=updated,
                synced_roles=synced_roles,
            )
    except Exception as e:
        logger.warning("Failed to bootstrap database permissions", error=str(e))

    # Register AI tools (Domain Read + Document Intelligence RAG Tools)
    try:
        register_read_tools()
        logger.info("ai_tools_registered")
    except Exception as e:
        logger.warning("Failed to register AI tools", error=str(e))

    # Register Granular Scope Ownership Validators
    try:
        async def validate_branch_scope(scope_type: ScopeType, scope_id, organization_id) -> bool:
            async with AsyncSessionLocal() as session:
                from app.modules.organization.repository import BranchRepository
                repo = BranchRepository(session)
                branch = await repo.get_by_id(scope_id)
                return branch is not None and branch.organization_id == organization_id

        async def validate_warehouse_scope(scope_type: ScopeType, scope_id, organization_id) -> bool:
            async with AsyncSessionLocal() as session:
                from app.modules.organization.repository import WarehouseRepository
                repo = WarehouseRepository(session)
                warehouse = await repo.get_by_id(scope_id)
                return warehouse is not None and warehouse.organization_id == organization_id

        register_scope_validator(ScopeType.BRANCH, validate_branch_scope)
        register_scope_validator(ScopeType.WAREHOUSE, validate_warehouse_scope)
        logger.info("scope_validators_registered")
    except Exception as e:
        logger.warning("Failed to register scope validators", error=str(e))

    logger.info(
        "application_startup",
        app_name=settings.app_name,
        environment=settings.app_env,
        version="0.1.0",
    )

    yield

    # Shutdown
    try:
        await close_redis()
        logger.info("redis_connection_closed")
    except Exception as e:
        logger.warning("Failed to close Redis connection", error=str(e))

    logger.info("application_shutdown")


def create_application() -> FastAPI:
    """Create and configure the FastAPI application.

    Returns:
        Configured FastAPI application instance.
    """
    app = FastAPI(
        title=settings.app_name,
        description="Production-grade multi-tenant business management SaaS platform",
        version="0.1.0",
        docs_url="/docs" if not settings.is_production else None,
        redoc_url="/redoc" if not settings.is_production else None,
        openapi_url="/openapi.json" if not settings.is_production else None,
        lifespan=lifespan,
    )

    # Determine allowed origins explicitly
    allowed_origins = getattr(settings, "effective_cors_origins", [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://192.168.1.222:3000",
    ])

    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Exception handlers
    @app.exception_handler(BizFlowError)
    async def bizflow_exception_handler(request: Request, exc: BizFlowError):
        """Handle all BizFlowError subclasses."""
        http_exc = bizflow_error_to_http(exc)
        return JSONResponse(
            status_code=http_exc.status_code,
            content=ErrorResponse(
                error=exc.__class__.__name__,
                message=exc.message,
                details=exc.details,
            ).model_dump(),
        )

    @app.exception_handler(Exception)
    async def generic_exception_handler(request: Request, exc: Exception):
        """Handle unexpected exceptions."""
        logger.exception("unhandled_exception", path=request.url.path)
        detail = (
            str(exc) if settings.is_development else "An unexpected error occurred"
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=ErrorResponse(
                error="InternalServerError",
                message=detail,
            ).model_dump(),
        )

    # Health check endpoint
    @app.get("/health", tags=["Health"])
    async def health_check():
        """Health check endpoint."""
        return {
            "status": "healthy",
            "version": "0.1.0",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "checks": {
                "database": "pending",
                "redis": "pending",
            },
        }

    # Helper function to include routers safely
    def include_router_safe(module_name: str, router_name: str):
        """Safely include a router with graceful failure."""
        try:
            import importlib
            module = importlib.import_module(module_name)
            router = getattr(module, router_name)
            app.include_router(router, prefix=settings.app_api_v1_prefix)
            logger.info("router_included", module=module_name)
        except ImportError as e:
            logger.warning("failed_to_import_router", module=module_name, error=str(e))
        except AttributeError as e:
            logger.warning("router_not_found", module=module_name, router=router_name, error=str(e))

    # Core Module Routers
    include_router_safe("app.modules.identity.routes", "router")
    include_router_safe("app.modules.organization.routes", "router")
    include_router_safe("app.modules.access.routes", "router")
    include_router_safe("app.modules.catalog.routes", "router")
    include_router_safe("app.modules.inventory.routes", "router")
    include_router_safe("app.modules.crm.routes", "router")
    include_router_safe("app.modules.sales.routes", "router")
    include_router_safe("app.modules.purchasing.routes", "router")
    include_router_safe("app.modules.finance.routes", "router")
    include_router_safe("app.modules.audit.routes", "router")
    include_router_safe("app.modules.analytics.routes", "router")
    include_router_safe("app.modules.billing.routes", "router")
    include_router_safe("app.modules.payments.routes", "router")
    include_router_safe("app.modules.integrations.routes", "router")
    include_router_safe("app.modules.marketplace.routes", "router")
    include_router_safe("app.modules.reliability.routes", "router")

    # Explicit AI Module Routers Inclusion
    app.include_router(chat_router, prefix=settings.app_api_v1_prefix)
    app.include_router(ai_system_router, prefix=settings.app_api_v1_prefix)
    logger.info("ai_routers_included", prefix=settings.app_api_v1_prefix)

    return app


app = create_application()

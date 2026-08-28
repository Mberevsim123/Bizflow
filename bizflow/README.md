# BizFlow

BizFlow is a production-grade, multi-tenant business management SaaS platform built as a modular monolith.

## Overview

BizFlow provides comprehensive business management capabilities including:

- **Identity & Access Management**: Secure authentication with JWT, RBAC authorization
- **Organization Management**: Multi-tenant architecture with organizations, branches, warehouses
- **Catalog**: Product and category management with pricing
- **CRM**: Customer and supplier relationship management
- **Inventory**: Real-time stock tracking with concurrency-safe operations
- **Sales**: Order processing, invoicing, and sales workflows
- **Purchasing**: Purchase orders and goods receipt management
- **Finance**: Payment processing, expenses, and financial records
- **Analytics**: Business metrics and reporting
- **AI Assistant**: Provider-independent AI integration
- **Billing**: SaaS subscription and usage management
- **Integrations**: Third-party provider abstractions

## Architecture

BizFlow follows a **modular monolith** architecture:

- Each module represents a clear business/domain boundary
- Modules communicate through explicit service interfaces
- Individual modules can be extracted into microservices as the platform grows
- No premature microservice complexity

See [docs/architecture.md](docs/architecture.md) for detailed architecture documentation.

## Technology Stack

- **Python 3.12+**
- **FastAPI** - Modern async web framework
- **Pydantic v2** - Data validation
- **SQLAlchemy 2.x** - ORM with async support
- **PostgreSQL** - Primary database
- **Alembic** - Database migrations
- **Redis** - Caching and background job coordination
- **Celery** - Background job processing
- **pytest** - Testing framework
- **JWT** - Authentication tokens

## Quick Start

### Prerequisites

- Python 3.12+
- PostgreSQL 15+
- Redis 7+

### Setup

1. Clone the repository
2. Create a virtual environment:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # Linux/Mac
   # or: .venv\Scripts\activate  # Windows
   ```

---
inclusion: always
---

# Artanis Project Overview

Artanis is an enterprise web application platform built as a standardized in-house tech stack for Busana Apparel Group. It combines a Python async backend with a React frontend using a modular subsystem architecture. All application logic is defined as Enterprise Core Framework (ECF).

## Project Structure

- `src/artanis/` — Core platform: server, config, subsystems, helpers
- `ecf/tbl/` — ORM entities (SQLModel/SQLAlchemy), auto-loaded on startup
- `ecf/bo/` — Business objects
- `ecf/api/` — API service implementations
- `ecf/mvc/` — MVC controller implementations
- `ecf/core/` — Shared service base classes, utilities, exceptions, startup hook
- `ecf/res/` — Resource files: XML menu/view definitions, JSON config, reference data
- `frontend/` — TanStack Start (React 19) app with file-based routing
- `templates/` — OpenAPI template project
- `env/conf/` — Runtime config (`artanis.properties`)
- `env/log/` — Log files — first place to check for errors

Business logic lives in `ecf/` (top-level project). The artanis platform, templates, and frontend are supporting platform layers.

## Backend Startup Sequence (`src/artanis/entrypoint.py`)

1. Load config → initialize Redis pool
2. Apply patches (`patch.py` — SQLModel integration)
3. Configure DI container (`component/`)
4. Configure database (asyncpg/PostgreSQL, auto-migrations via `setup_all()`)
5. Load ECF modules: `ecf.tbl.*` (ORM entities), `ecf.bo.*` (business objects)
6. Run `ecf.core.entrypoint:do_startup()` for app-specific init

## Subsystems (`src/artanis/subsys/`)

Each subsystem runs as an independent ASGI service managed by `SupervisorSubsystem`:

- `restapi.py` — FastAPI REST endpoints
- `interactive.py` — Server-rendered MVC
- `websocket.py` — WebSocket real-time
- `eventbus.py` — Event pub/sub (TaskIQ + Redis)
- `scheduler.py` — Cron-like scheduled tasks
- `auth.py` — LDAP3 authentication

## Data Flow

```
HTTP/WebSocket → Subsystem → ECF api/mvc Service → SQLAlchemy ORM (ecf/tbl/)
Background tasks → artanis.taskiq.broker (task_broker) → Redis queue
Events → EventBus → Redis pub/sub
```

## Key Reference Files

- `ecf/tbl/efusrs.py` — User/auth entity
- `ecf/core/entrypoint.py` — App startup hook
- `src/artanis/server.py` — Subsystem orchestration
- `src/artanis/config.py` — Configuration singleton
- `src/artanis/taskiq/broker.py` — Task and event brokers
- `ecf/core/apisvc.py` / `ecf/core/mvcsvc.py` — Service base classes

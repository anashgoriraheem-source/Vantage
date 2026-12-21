# Backend Architecture (Phase 1)

## Layers & dependency direction

| Layer | Package | May depend on | Must not |
|---|---|---|---|
| Presentation | `app/api/v1` (routes, schemas) | services, schemas | ORM/session internals |
| Application | `app/services` | domain, schemas, core config | HTTP Request/Response types (except DI provider) |
| Domain | `app/domain` (enums, exceptions, protocols) | stdlib only | FastAPI, SQLAlchemy |
| Infrastructure | `app/database`, `app/core`, `app/models`, `app/utils` | SQLAlchemy, pydantic-settings | route handlers |

`app/main.py` (factory) wires middleware → handlers → router → services →
SQLAlchemy engine/session factory → health checker. `create_app(settings)`
allows tests to inject isolated settings; module-level `app` serves uvicorn.

## Request lifecycle

RequestID middleware (outermost) → size limit → security headers → CORS/TrustedHost →
router → service → checker/session → schema → JSON. Errors funnel through
registered handlers into `{success:false,error:{code,message,details},timestamp,request_id}`.

## Database lifecycle

Engine/session factory created in factory, stored on `app.state`, disposed in
lifespan shutdown. One session per `get_db` request (rollback on exception,
always close). DDL only via Alembic (`backend/migrations`); app never calls
`create_all`. Health probe runs `SELECT 1`, logs exception *type only*.

## Error strategy

`AppError` (client-safe) · `DomainError`→422/404 · validation→422 sanitised ·
`SQLAlchemyError`→503 generic · HTTP→mapped codes · unexpected→500 generic +
`logger.exception` server-side. No stack traces/credentials to clients.

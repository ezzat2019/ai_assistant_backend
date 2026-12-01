# Project Structure (Starter Template)

This repository is organized as a reusable FastAPI starter. Add domain logic under `app/services` and expose it via `app/api/routes`.

```text
app/
  main.py                 # FastAPI entrypoint
  api/
    router.py             # mounts all route modules
    deps/                 # FastAPI dependencies (DB, auth, locale)
    routes/               # HTTP endpoints only (thin)
  core/
    config.py             # env settings
    database.py           # SQLAlchemy engine + SessionLocal
    pagination.py         # reusable list pagination
    exception_handlers.py
  models/                 # ORM models (sqlacodegen output lives here)
  schemas/                # Pydantic request/response models
  services/               # business logic (functions + classes)
  utils/                  # small shared helpers

scripts/
  generate_models.py      # DO NOT edit casually — regenerates app/models

sql/migrations/           # SQL migrations until Alembic is added
docs/                     # feature docs
tests/                    # integration tests (Postgres)
lang/                     # i18n catalogs
babel_conf.py             # fastapi-babel CLI config (project root)
```

## Layering rules

| Layer | Responsibility | Avoid |
|-------|----------------|-------|
| `routes` | HTTP status codes, request parsing, Depends | Business rules / SQL details |
| `services` | Auth, sessions, chat logic, email | FastAPI Request objects |
| `deps` | Reusable Depends helpers | Fat business logic |
| `models` | ORM mapping | Hand-editing AUTO-GENERATED files |
| `schemas` | API contracts | DB sessions |
| `core` | Cross-cutting infrastructure | Feature-specific logic |

## Import style

Prefer absolute imports from the `app` package:

```python
from app.api.deps import get_current_user, get_db
from app.core.pagination import paginate
from app.services.refresh_token import rotate_refresh_token
```

## Regenerating models

```bash
PYTHONPATH=. .venv/bin/python scripts/generate_models.py
```

All ORM modules under `app/models/` are produced by this script and marked `# AUTO-GENERATED FILE - DO NOT EDIT`. Do not hand-edit them — change the DB schema + migrations, then regenerate.

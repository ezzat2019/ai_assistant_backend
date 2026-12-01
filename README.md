# AI Assistant Backend (Base Starter)

FastAPI + SQLAlchemy + Postgres starter with production-style auth (JWT access, opaque refresh sessions, password reset OTP).

## Quick start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# edit .env with your DB + JWT_SECRET_KEY

# apply SQL migrations
psql -h 127.0.0.1 -U postgres -d ai_assistant_db -f sql/migrations/001_user_sessions_refresh_tokens.sql
psql -h 127.0.0.1 -U postgres -d ai_assistant_db -f sql/migrations/002_password_reset_tokens.sql

# regenerate ORM models after schema changes
PYTHONPATH=. python scripts/generate_models.py

uvicorn app.main:app --reload
```

API docs: `http://127.0.0.1:8000/docs`

## Tests

```bash
PYTHONPATH=. pytest tests/ -v
```

## Docs

- `docs/PROJECT_STRUCTURE.md`
- `docs/refresh_token_management.md`
- `docs/password_reset.md`

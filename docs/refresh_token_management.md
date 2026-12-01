# Refresh Token & Session Management

Production-ready refresh-token design for this FastAPI backend. Implements opaque refresh tokens, SHA-256 storage, rotation, reuse detection, and per-device sessions (OAuth 2.0 Security BCP / RFC 9700 + OWASP session guidance).

## Architecture Overview

```
Client
  │
  ├─ POST /auth/login ──────────────► create user_session + refresh_tokens(hash)
  │                                   return access JWT + opaque refresh
  │
  ├─ POST /auth/refresh-token ──────► FOR UPDATE → rotate → new pair
  │                                   reuse of old token → revoke whole session
  │
  ├─ Authorization: Bearer <access> ► short-lived JWT (15m)
  │
  └─ logout / logout-all / logout-device / change-password
```

| Token | Format | Stored? | Lifetime |
|-------|--------|---------|----------|
| Access | JWT HS256 | No (stateless) | `ACCESS_TOKEN_EXPIRE_MINUTES` (default 15) |
| Refresh | Opaque `secrets.token_urlsafe(48)` | SHA-256 hash only | Bound by token `expires_at` + session idle/absolute |

## Database Schema

### `user_sessions`
- One row per device/login
- `idle_expires_at` slides on successful refresh
- `absolute_expires_at` fixed at creation
- `revoked_at` / `revoke_reason` for logout, reuse, expiry, password change

### `refresh_tokens`
- `token_hash` CHAR(64) UNIQUE (SHA-256 hex)
- `parent_id` / `replaced_by_id` for rotation chain + reuse detection
- `used_at` marks consumption
- FK `session_id` → `user_sessions` CASCADE

```
users 1──< user_sessions 1──< refresh_tokens
```

## Token Lifecycle

1. **Login**: create session + first refresh hash; return access + raw refresh.
2. **API calls**: send access JWT only.
3. **Refresh**: send raw refresh; server hashes, locks row (`FOR UPDATE`), validates session, marks old token used, inserts child token, returns new pair.
4. **Reuse**: presenting an already-`used_at` token revokes the entire session.
5. **Logout**: revoke that session only.
6. **Logout all / password change**: revoke every active session for the user.

## Rotation Flow

1. `SELECT refresh_tokens … WHERE token_hash=:h FOR UPDATE`
2. Load/lock parent `user_sessions` `FOR UPDATE`
3. Reject if missing / expired / session revoked / idle / absolute expired
4. If `used_at IS NOT NULL` → reuse → revoke session → 401
5. Insert new refresh row (`parent_id=old.id`)
6. Set `old.used_at`, `old.replaced_by_id=new.id`
7. Touch session (`last_used_at`, slide `idle_expires_at`)
8. Commit; return new access + new refresh

## Reuse Detection Flow

Attacker (or race loser) replays previous refresh:

1. Token row found with `used_at` set
2. Session revoked with `revoke_reason=refresh_token_reuse`
3. All further refreshes for that session fail
4. Other devices/sessions remain valid

## Expiration Settings

Env vars (optional; defaults shown):

```bash
ACCESS_TOKEN_EXPIRE_MINUTES=15
SESSION_IDLE_DAYS=7
SESSION_ABSOLUTE_DAYS=30
REFRESH_TOKEN_EXPIRE_DAYS=30
```

Configured in `app/core/config.py`.

## API Endpoints

### `POST /auth/login`
Request:
```json
{ "email": "a@b.com", "password": "secret", "device_name": "iPhone 15" }
```
Response:
```json
{ "access_token": "...", "refresh_token": "...", "token_type": "bearer" }
```

### `POST /auth/refresh-token`
```json
{ "refresh_token": "..." }
```
→ new access + refresh pair.

### `POST /auth/logout`
Body refresh token → revoke current session only.

### `POST /auth/logout-all` (Bearer access)
Revoke all sessions for current user.

### `POST /auth/logout-device/{session_id}` (Bearer access)
Revoke one of the current user's sessions.

### `GET /auth/sessions` (Bearer access)
Lists active sessions (no hashes/tokens).

### `PUT /auth/change-password` (Bearer access)
Updates password and revokes all sessions in one transaction.

## Migrations

No Alembic in this repo. Apply:

```bash
psql -h 127.0.0.1 -U postgres -d ai_assistant_db \
  -f sql/migrations/001_user_sessions_refresh_tokens.sql
```

Notes:
- Empty legacy `refresh_tokens` was dropped/recreated safely.
- If another environment had JWT-jti rows, the script renames the table to `refresh_tokens_legacy_jwt` instead of destroying data; users must re-login.

## Flutter Integration

### Secure Storage
Store refresh token in `flutter_secure_storage` (Keychain / Keystore). Store access token in memory (or short-lived secure storage).

### Single-Flight Refresh
Only one refresh request at a time:

```dart
Completer<String>? _refreshCompleter;

Future<String> refreshAccessToken() async {
  if (_refreshCompleter != null) return _refreshCompleter!.future;
  _refreshCompleter = Completer<String>();
  try {
    final refresh = await storage.read(key: 'refresh_token');
    final res = await api.post('/auth/refresh-token', body: {'refresh_token': refresh});
    await storage.write(key: 'refresh_token', value: res.refreshToken);
    accessToken = res.accessToken;
    _refreshCompleter!.complete(accessToken);
    return accessToken;
  } catch (e) {
    _refreshCompleter!.completeError(e);
    rethrow;
  } finally {
    _refreshCompleter = null;
  }
}
```

Attach interceptor: on 401 access → single-flight refresh → retry once.

## Web Clients

Prefer `HttpOnly` + `Secure` + `SameSite` cookies for refresh if you move off JSON body storage. Current API returns tokens in JSON for mobile-first clients; do not put refresh tokens in `localStorage` on web.

## Reuse in a New Project

Copy these pieces:

1. `sql/migrations/001_user_sessions_refresh_tokens.sql`
2. `app/models/user_sessions.py`, `app/models/refresh_tokens.py`
3. `app/core/config.py`, `app/services/refresh_token.py`
4. Access-only `app/services/jwt.py`
5. Auth schemas + router endpoints
6. This document

Wire `Users.user_sessions` relationship and mount `/auth` routes.

## Running Tests

Requires live PostgreSQL (for `FOR UPDATE`):

```bash
.venv/bin/pytest tests/test_refresh_token_management.py -v
```

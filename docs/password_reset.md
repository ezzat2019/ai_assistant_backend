# Forgot / Reset Password

Completes the authentication cycle alongside register, login, refresh, and change-password.

## Flow (Flutter-friendly OTP)

1. `POST /auth/forgot-password` with `{ "email": "user@example.com" }`
2. User receives a 6-digit code (email)
3. `POST /auth/reset-password` with email + code + new password
4. Server updates the password hash and **revokes all sessions**

Unknown emails still get HTTP 200 with the same generic message (no account enumeration).

## Endpoints

### Forgot password

```http
POST /auth/forgot-password
Content-Type: application/json

{ "email": "user@example.com" }
```

```json
{
  "message": "If the email exists, a reset code has been sent",
  "debug_code": "123456"
}
```

`debug_code` appears **only** when `APP_ENV` is `development` / `test` / `local`. Never rely on it in production builds.

### Reset password

```http
POST /auth/reset-password
Content-Type: application/json

{
  "email": "user@example.com",
  "code": "123456",
  "new_password": "newpass123",
  "confirm_password": "newpass123"
}
```

Success → `{ "message": "Password reset successfully" }`  
Failure → `400` with a generic invalid/expired code message.

## Security

| Control | Behavior |
|---------|----------|
| Storage | OTP stored as HMAC-SHA256 (`PASSWORD_RESET_PEPPER` or `JWT_SECRET_KEY`) |
| Expiry | `PASSWORD_RESET_EXPIRE_MINUTES` (default 15) |
| Attempts | `PASSWORD_RESET_MAX_ATTEMPTS` (default 5), then code invalidated |
| Resend cooldown | `PASSWORD_RESET_RESEND_COOLDOWN_SECONDS` (default 60) |
| Rotation | New request marks previous unused codes as used |
| Sessions | Successful reset revokes all `user_sessions` (`password_reset`) |
| Locking | Reset uses `SELECT … FOR UPDATE` on the active token row |

## Email delivery

- If `SMTP_HOST` is set: send via SMTP (`SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`, `SMTP_USE_TLS`)
- Otherwise: message is appended to the in-process `app.services.email.outbox` and logged (dev/test)

## Migration

```bash
psql -h 127.0.0.1 -U postgres -d ai_assistant_db \
  -f sql/migrations/002_password_reset_tokens.sql
```

## Flutter notes

1. Call forgot-password → navigate to OTP screen
2. In local/dev, you may read `debug_code` from the JSON if email is not wired yet
3. On reset success, clear Secure Storage tokens and force login
4. Do not keep the old refresh token; all sessions were revoked

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi_babel import _


def _translate_validation_msg(error: dict) -> str:
    err_type = error.get("type", "")
    loc = error.get("loc", ())

    if err_type == "missing":
        return _("Field required")

    if "email" in loc and err_type in {"value_error", "value_error.email"}:
        return _("Invalid email address")

    if err_type == "string_too_short":
        return _("Value is too short")

    if err_type == "string_too_long":
        return _("Value is too long")

    if err_type == "string_type":
        return _("Value must be a string")

    # Fallback: keep original pydantic message if no translation exists
    return error.get("msg", _("Validation error"))


async def request_validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    details = []
    for error in exc.errors():
        item = dict(error)
        item["msg"] = _translate_validation_msg(error)
        # ctx may contain non-JSON-serializable objects
        if "ctx" in item:
            item["ctx"] = {
                key: str(value) for key, value in item["ctx"].items()
            }
        details.append(item)

    return JSONResponse(status_code=422, content={"detail": details})

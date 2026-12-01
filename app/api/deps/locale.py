from fastapi import Header


def get_accept_language(
    accept_language: str | None = Header(
        default="en",
        alias="Accept-Language",
        description="Response language: en or ar",
    ),
) -> str:
    """
    Shared Accept-Language dependency for Swagger + request docs.

    BabelMiddleware already applies the locale for `_()` translations;
    this dependency makes the header visible once for every endpoint.
    """
    return accept_language or "en"

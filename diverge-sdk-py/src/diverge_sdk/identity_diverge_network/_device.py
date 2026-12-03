"""A request to an issuer's device or token endpoint, and its answer."""

from __future__ import annotations

from typing import Any, Generic, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from ._http import ask, json_of, success, text
from .error import AccountError

__all__: list[str] = []

T = TypeVar("T", bound=BaseModel)


class Answer(Generic[T]):
    """What an endpoint answered: `answered`, or a refusal -- its error
    `code`, and what the issuer said of it."""

    __slots__ = ("answered", "code", "description")

    def __init__(self, answered: T | None, code: str | None = None, description: str | None = None) -> None:
        self.answered = answered
        self.code = code
        self.description = description


async def post(http: httpx.AsyncClient, url: str, form: list[tuple[str, str]], kind: type[T]) -> Answer[T]:
    """POST `form` to `url`, form-encoded, asking for JSON, and read the
    answer. The rules:

    1. **JSON is asked for.** GitHub answers a form unless it is.
    2. **A refusal is a body with an `error`**, whatever the status: RFC
       6749 §5.2 has a refusal answered `400`, and GitHub answers one
       `200`, so the status says nothing and the body is read.
    3. Any other body with a success status is `kind`; one that is not
       `kind`, and any other body with another status, is `answer`, with
       the status and the body.
    """
    response = await ask(http, "POST", url, headers={"accept": "application/json"}, data=dict(form))
    status = response.status_code
    body = response.content

    def unread() -> AccountError:
        return AccountError("answer", url=url, status=status, body=text(body))

    try:
        value: Any = json_of(body)
    except ValueError:
        raise unread() from None
    # Rule 2.
    if isinstance(value, dict):
        fields: dict[str, Any] = value  # pyright: ignore[reportUnknownVariableType]
        code = fields.get("error")
        if isinstance(code, str):
            description = fields.get("error_description")
            return Answer(None, code, description if isinstance(description, str) else None)
    # Rule 3.
    if not success(status):
        raise unread()
    try:
        return Answer(kind.model_validate(value))
    except ValidationError:
        raise unread() from None

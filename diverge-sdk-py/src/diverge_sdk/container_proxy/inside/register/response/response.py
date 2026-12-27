"""What `POST /register` answers with: the dependencies the program wants
beside it, each one a tool container the caller deploys."""

from __future__ import annotations

from pydantic import Field

from diverge_sdk._model import Model, is_empty
from diverge_sdk.shared.containers.dependencies.template import Template

__all__ = ["Response"]


class Response(Model):
    """The body of a `2xx` to `POST /register`.

    Fixed for the container's life, as the arguments are: registration
    happens once, and this is what the program says it needs, once. An
    empty answer - `{}` is one - is a program that needs nothing. The
    proxy carries them to the provider on its `Begun`, and the provider
    asks the caller to deploy each dependency; see `Template` for what a
    dependency is, and for what the image can say of one and what it
    cannot."""

    dependencies: list[Template] = Field(default_factory=list[Template], exclude_if=is_empty)
    """The dependencies, in the order the program names them. A tool
    container's are ignored."""

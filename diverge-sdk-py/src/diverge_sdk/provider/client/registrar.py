"""What a container declares at registration, served by the caller."""

from __future__ import annotations

from typing import Protocol

from diverge_sdk.shared.containers.dependencies.template import Template
from diverge_sdk.shared.containers.registration.response import frame as registration

__all__ = ["Registrar"]


class Registrar(Protocol):
    """The caller's answer to a provider asking it to register an agent
    container: deploy the dependencies its program declared.

    Each dependency is a tool container the caller runs - a
    `containers.tools.run` from the template's image, limits and
    arguments, on a provider the caller chooses - and serves to the
    container under the template's id among the MCP servers it answers the
    container's tool calls with. The provider asks once per run, before the
    id, and only when the container declared at least one; the run goes on
    to its id on `Ok` and ends on `Err`, the container stopped, with the
    error carried to the caller as the caller's policy."""

    async def register(self, id: str, dependencies: list[Template]) -> registration.Frame:
        """Run every dependency for the container running under `id` on
        the provider that asks (the id its run will answer, told first so
        the caller can serve the container's paths into the dependencies)
        or say why not."""
        ...

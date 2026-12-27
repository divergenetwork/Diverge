"""Registering a container with its caller: what its program declared
at registration, asked of the caller.

An agent container's program answers its registration with the tools
it depends on - each a
`dependencies.Template`; a tool
container's declares none. The proxy carries them on the begin's
`Begun`; the provider, when there is at least one, opens one channel
on the run scope with `request.Request` - the list verbatim, with
the run's id - and the caller answers with one `response.Frame`:
deployed, or an error in its own words; then the channel finishes, and
only then does the provider send the id. The run ends, the container
stopped, on anything but a deploy. A program that declares none is
never asked about, and its id follows at once.

What the caller does with the ask is its own: it deploys each
dependency, and answers. The provider carries and does not read any of
it. Later activations of the same container take no new registration."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        request as request,
        response as response,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ('request', 'response', ))

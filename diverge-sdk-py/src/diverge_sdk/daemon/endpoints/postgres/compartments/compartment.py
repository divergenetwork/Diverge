"""One compartment, as a request names it and the daemon answers it."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field, TypeAdapter

from diverge_sdk._model import Model, Strict
from diverge_sdk.container_proxy.inside.postgres import Database
from diverge_sdk.daemon.endpoints.postgres.container import Container

__all__ = [
    "Compartment",
    "COMPARTMENT",
    "Instance",
    "Template",
    "TemplateVariant",
    "Image",
    "ImageVariant",
    "Kind",
    "Database",
]

Kind = Literal["agent", "standalone_tool", "dependency_tool"]
"""What kind of container a compartment is of: the family of the
container that first reached it. Snake case on the wire: `"agent"`,
`"standalone_tool"`, `"dependency_tool"`. It is not the `type` of an
image's document, which is `agent` or `tool`: an `image` compartment
of a tool's image is one compartment, whichever of the two tool
families reached it first, and both reach it."""


class Instance(Strict):
    """One container's own: see `Container`. A dependency tool's owner is
    an agent, never `"template"`: a template-scoped tool has none."""

    instance: Container

    def database(self) -> Database:
        """Which of a container's three databases this is."""
        return "instance"


class Template(Model):
    """The members of a `template` compartment."""

    kind: Kind
    """What the template makes: see `Kind`."""
    template: str
    """The template, by id."""


class TemplateVariant(Strict):
    """Every container's made from one template."""

    template: Template

    def database(self) -> Database:
        """Which of a container's three databases this is."""
        return "template"


class Image(Model):
    """The members of an `image` compartment."""

    digest: str
    """The image, by digest."""


class ImageVariant(Strict):
    """Every container's of one image."""

    image: Image

    def database(self) -> Database:
        """Which of a container's three databases this is."""
        return "image"


Compartment = Annotated[Instance | TemplateVariant | ImageVariant, Field(union_mode="left_to_right")]
"""One compartment of the database: what a container's connection
reaches when its driver names `instance`, `template` or `image`.
Externally tagged on the wire, snake case, the member naming which of
the three it is:

- `{"instance":{"agent":{...}}}`, `{"instance":{"tool":{...}}}` or
  `{"instance":{"dependency":{"template":...,"owner":{"agent":{...}}}}}`:
  one container's own, see `Container`.
- `{"template":{"kind":...,"template":...}}`: every container's made
  from one template, the template by id.
- `{"image":{"digest":...}}`: every container's of one image, the image
  by digest.

# Whose each is

| container | `instance` | `template` | `image` |
|---|---|---|---|
| an agent | the agent | its agent template | its image |
| a standalone tool | the tool | its tool template | its image |
| a dependency tool, scope `instance` | the agent and the dependency template | the dependency template | its image |
| a dependency tool, scope `template` | none: the connection is refused | the dependency template | its image |

A request names an agent either way, by name or by template and index;
the daemon answers the form that always names, template and index. A
filter and a grant match the answered form alone. Each variant's
`database` says which of a container's three databases it is."""

COMPARTMENT: TypeAdapter[Instance | TemplateVariant | ImageVariant] = TypeAdapter(Compartment)

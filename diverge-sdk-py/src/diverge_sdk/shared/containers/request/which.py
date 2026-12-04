"""Which record of its template a container is."""

from __future__ import annotations

from typing import Annotated

from pydantic import Field, TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.daemon.key.owner import Owner

__all__ = ["Which", "WHICH", "Index", "OwnerVariant"]


class Index(Strict):
    """An agent's or a standalone tool's: its number among all the
    records the caller ever made from the template."""

    index: Annotated[int, Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)]


class OwnerVariant(Strict):
    """A dependency tool's: whose it is."""

    owner: Owner


Which = Index | OwnerVariant
"""Which of the records made from its template a container is: the
caller's word, beside the template's id, for which one this is (an
agent's or a standalone tool's index, a dependency tool's owner).
Externally tagged, snake case, and laid flat beside `template` wherever
it is carried: `"index":3`, or `"owner":"template"`, or
`"owner":{"agent":{"template":...,"index":...}}`."""

WHICH: TypeAdapter[Index | OwnerVariant] = TypeAdapter(Which)

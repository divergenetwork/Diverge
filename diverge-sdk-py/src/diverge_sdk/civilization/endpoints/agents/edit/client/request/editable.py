"""The agent as a patch sees it."""

from __future__ import annotations

from typing import Annotated

from pydantic import AfterValidator, Field

from diverge_sdk._model import Strict, by_key

from .listing import Listing

__all__ = ["Editable"]


class Editable(Strict):
    """The members of an agent an edit may change, as one JSON document:
    what a patch is applied to, and what its result must be again: every
    member present, a member the patch takes away read as absent or empty,
    and no member this type does not have.

    The agent's own, and nothing of its template: nothing the template
    says is in this document, and no patch reaches it: the image, the
    limits and the arguments are the agent's for its life.

    # The tools

    `tools` is the one member a create does not name: an agent is made
    with none, and given them by an edit. It is an object, keyed by tool
    template, so that one tool is added by one `add` and taken by one
    `remove`, each naming its own key and reading nothing of the rest:
    `{"op":"add","path":"/tools/<id>","value":{}}`,
    `{"op":"remove","path":"/tools/<id>"}`. It is the one member that
    changes while the agent's container runs, whatever the agent is
    doing: see `agents.edit` for how each change is made.

    # What is not here

    The template, the index, who made the agent and when: none of them
    changes after the create. Nor is what the agent's program declares:
    the tools it has as dependencies are its registration's to say."""

    name: str | None = None
    """The name, unique among the caller's agents; another's is the edit's
    `in_use`. `None`, the agent has no name, and is reached once and for
    all only."""
    tools: Annotated[dict[str, Listing], AfterValidator(by_key)] = Field(default_factory=dict[str, Listing])
    """The tools the agent's record lists, each keyed by the id of the
    tool template it is made from, its value `{}`. See `Listing`. One
    tool to a template. Written with its keys sorted, as the Rust's map
    is."""

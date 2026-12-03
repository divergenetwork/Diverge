"""One dependency tool, named by its template and whose it is."""

from __future__ import annotations

from diverge_sdk._model import Model

from .owner import Owner

__all__ = ["Dependency"]


class Dependency(Model):
    """One dependency tool of the caller's: its template, by id, and
    whose it is (the one agent, or nobody: see `Owner`). A tool is whose
    its image's `scope` says. The pair names the tool, which the
    `dependency_tools` list reports one item for: a template that is
    none, and an owner the template has no tool under, are each the
    request's `not_found`, and so, for an operation on the tool's
    container, is a tool that does not run. One JSON object:
    `{"template":...,"owner":...}`."""

    template: str
    """The dependency template, by id: the hash of its canonical bytes,
    as the `dependency_tools` list reports it."""
    owner: Owner
    """Whose the tool is: see `Owner`."""

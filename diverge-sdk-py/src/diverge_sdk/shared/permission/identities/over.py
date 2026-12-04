"""What is done to identities on the host."""

from __future__ import annotations

from typing import Literal

__all__ = ["Over"]

Over = Literal["get", "list", "login"]
"""The actions over identities on the host, which a grant reaches as far as
its `within` says. Snake case on the wire: `"get"`, `"list"`, `"login"`.

- `get`: Get one, as `identities.get` does.
- `list`: List them, as `identities.list` does; the list sends what the grant reaches.
- `login`: Sign one in again, replacing it, as `identities.login` does for one already on the host."""

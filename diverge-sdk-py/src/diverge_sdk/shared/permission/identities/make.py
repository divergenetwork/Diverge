"""What brings an identity onto the host."""

from __future__ import annotations

from typing import Literal

__all__ = ["Make"]

Make = Literal["login"]
"""The actions over identities that make one where there was none, which a
grant holds or does not and judges by nothing else. Snake case on the
wire: `"login"`.

- `login`: Sign in an identity not on the host yet, as `identities.login` does."""

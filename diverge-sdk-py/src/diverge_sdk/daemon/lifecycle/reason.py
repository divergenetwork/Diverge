"""Why a run ended unexpectedly."""

from __future__ import annotations

from typing import Literal

__all__ = ["Reason"]

Reason = Literal[
    "provider_lost",
    "provider_disabled",
    "provider_edited",
    "daemon_stopped",
    "daemon_died",
    "exited",
    "failed",
    "mount_lost",
]
"""Why a run ended without anyone asking it to, as its `Undeployed`
says. Exactly one per unexpected end; an expected end carries none.
Snake case on the wire.

- `provider_lost`: the connection to the provider the run was deployed
  on ended.
- `provider_disabled`: the provider was disabled, and its connection
  closed.
- `provider_edited`: the provider's record was edited, and its
  connection closed.
- `daemon_stopped`: the daemon stopped.
- `daemon_died`: the daemon ended without stopping, so the run's end was
  kept at its next start, and stamped then.
- `exited`: the container exited on its own.
- `failed`: the run's stream failed; the `error` item kept before this
  one says how.
- `mount_lost`: a FUSE mount of the run's lost its serve, so the run was
  ended."""

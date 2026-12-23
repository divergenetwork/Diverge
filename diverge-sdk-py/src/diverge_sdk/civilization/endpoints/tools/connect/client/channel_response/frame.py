"""What a client's channel response frame carries on a connect's
message channel.

A message's answer: its fate, or, watched, what the agent's log took of
it. The answer an `agents.message` (`civilization.endpoints.agents.message`)
gives on its scope, since the exchange is the same one carried over a
connect: see `civilization.endpoints.agents.message.server.response.Frame`.
Named here rather than copied: the path says this channel's answer
lives here, and it does."""

from __future__ import annotations

from diverge_sdk.civilization.endpoints.agents.message.server.response import Frame, decode, encode

__all__ = ["Frame", "encode", "decode"]

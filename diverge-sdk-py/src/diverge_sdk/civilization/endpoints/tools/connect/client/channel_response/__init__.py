"""What the holder of a connect answers a message with.

`Frame` is the answer to a `Message` (`server.channel_request.Message`)
the civilization sends over the connect: what an `agents.message`
(`civilization.endpoints.agents.message`) answers, frame for frame, then the
channel's finish. A `MessageCancel` is answered by a bare finish and has
no frame here."""

from .frame import *  # noqa: F403

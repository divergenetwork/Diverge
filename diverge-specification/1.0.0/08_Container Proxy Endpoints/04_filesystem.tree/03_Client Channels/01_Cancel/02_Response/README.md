---
summary: 'The sequence of channel responses that answers the channel, what ends it, and what a finish with nothing before it means.'
---

The server sends no frame on the channel. The answer to the cancel is
the response finish of the scope.

- **Nothing on the channel.** The server sends no channel response and
  no channel response finish on the channel. The response finish of
  the scope states, as [Scopes](../../../../../03_Frames/03_Scopes/) provides, that no
  frame bearing the scope follows on any channel.
- **After the cancel.** The server sends no response on the scope after
  it receives the cancel. A response the server sent before it received
  the cancel may reach the client after the client sent the cancel.
- **The sequence.** Zero or more responses that the server sent before
  receiving the cancel; the response finish; nothing after it.

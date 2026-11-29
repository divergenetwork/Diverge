---
summary: 'The server sends nothing on the channel; the response finish of the scope is the answer.'
---

The server sends no frame on the channel.

- **Nothing on the channel.** The server sends no channel response
  and no channel response finish on the channel. The response finish
  of the scope states, as [Scopes](../../../../../03_Frames/03_Scopes/) provides, that no
  frame bearing the scope follows on any channel.
- **After the request.** The server sends no further response on the
  scope after it has received the request, except responses already
  in flight, and sends the response finish of the scope.

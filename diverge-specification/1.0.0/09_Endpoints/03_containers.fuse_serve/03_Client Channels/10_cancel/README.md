---
summary: 'Tag 9: the client ends the FUSE serve; the server stops the FUSE serve it holds on the proxy of the container, answers every ask still open, sends the response finish on the scope, and sends nothing on the cancel channel itself.'
---

The client opens this channel to end the FUSE serve. The server serves no
ask opened after the cancel, stops the [filesystem.fuse_serve](../../../../08_Container%20Proxy%20Endpoints/07_filesystem.fuse_serve/)
scope it holds on the proxy of the container, answers every ask still
open as the proxy answers it, and sends the response finish on the
scope. The server releases nothing: the container is the runner's.

- **The request.** The tag byte `9` and nothing after it.
  [Request](01_Request/) states its form.
- **The response.** Nothing. [Response](02_Response/)
  states what the server sends instead.
- **Once.** A second cancel on one scope changes nothing.

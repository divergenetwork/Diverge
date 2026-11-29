---
summary: 'The payload is the tag byte 1 followed by the request as JSON: the arguments, as the image defines them, and the id of the template the container is made from; no secret rides it.'
files:
  frame: diverge-sdk-rs/src/container_proxy/outside/endpoints/tools/begin/client/request/frame.rs
---

```text
[1][request JSON …]
```

- **`arguments`.** A JSON value: the `arguments` of the
  [containers.tools.run](../../../09_Endpoints/02_containers.tools.run/01_Request/)
  request that made the container, verbatim. What the value may be,
  the image's `/.diverge/DIVERGE.md` defines, as
  [Document](../../../10_Shared/02_Document/) states.
- **`template`.** A string: the `template` of the
  [containers.tools.run](../../../09_Endpoints/02_containers.tools.run/01_Request/)
  request that made the container, verbatim: the id of the template
  the container is made from, which the server hands to the
  container's program with the arguments and reads for nothing
  else.
- **No secret.** The request carries no secret. Which secrets the
  container's program takes is its own answer, carried in the
  `secrets` of `Begun`; their values follow on a
  [secrets](../03_Client%20Channels/08_Secrets/)
  channel, the first of them before the run's id.
- **Once, and first.** The client sends this request before any other
  request on the connection, and never again on it.
- **Malformed.** A payload that does not decode as stated is answered
  by a response finish that no response precedes.

The request is defined by `diverge-sdk-rs/src/container_proxy/outside/endpoints/tools/begin/client/request/frame.rs`:

```rust
{{ frame }}
```

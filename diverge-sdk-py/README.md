# diverge-sdk

The Diverge SDK for Python: the mirror of the Rust SDK `diverge-sdk`
and the TypeScript SDK `@diverge/sdk`, module for module, name for name
and byte for byte on the wire.

```
pip install diverge-sdk
```

Python 3.11 or later, asyncio throughout.

- `wire`: one WebSocket, nine-byte frames, scopes and channels, credits
  and cancels, the handshake for either end, the client half that dials
  and the server half that listens.
- `shared`: what more than one endpoint is made of.
- `daemon`: the daemon protocol, every endpoint.
- `provider`: the provider protocol, every endpoint.
- `container_proxy`: `outside`, the scopes a provider opens into a
  container's proxy, and `inside`, what a program in the container uses
  to register, serve and call MCP, reach its daemon and find its
  database.
- `identities`, `identity_diverge_network`, `file_lock`, `process`,
  `postgres_supervisor`: what a host has. A Python program takes turns
  at the same identity files as the Rust daemon, provider and CLI on the
  same root, under the same operating-system locks.

MCP's own shapes are the official `mcp-types` models, used where the
Rust uses rmcp and never renamed.

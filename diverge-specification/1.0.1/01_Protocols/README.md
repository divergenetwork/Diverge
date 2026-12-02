---
summary: 'The protocols of this specification at revision 1.0.1: the Diverge Provider Protocol, spoken between a caller and a provider’s server, and the external interface of the container proxy, spoken between a provider’s server and the proxy inside a container.'
---

This part of the specification defines protocols. A protocol is what
two programs send each other on one connection, and what each does on
receiving it. Every section of this part defines a layer of a
protocol, or the forms that the layers carry, and no section of this
part defines anything else.

Two protocols are defined.

- **The Diverge Provider Protocol** is spoken on a connection between
  a caller and a provider's server. The caller is the client and the
  provider's server is the server.
- **The external interface of the container proxy** is spoken on the
  connection a provider's server opens to the proxy inside a
  container it runs. The provider's server is the client and the
  proxy is the server.

The two protocols share the WebSocket layer and the Frames layer.
Every other layer governs exactly one of the two, as the table
states.

| Section | Governs |
|---------|---------|
| [Overview](01_Overview/) | this part: its subject, its layers, and what binds |
| [WebSocket](02_WebSocket/) | both protocols |
| [Frames](03_Frames/) | both protocols |
| [Authorization](04_Authorization/) | the Diverge Provider Protocol |
| [Sealing](05_Sealing/) | the Diverge Provider Protocol |
| [Capabilities](06_Capabilities/) | the Diverge Provider Protocol |
| [Container Proxy](07_Container%20Proxy/) | the external interface of the container proxy |
| [Container Proxy Endpoints](08_Container%20Proxy%20Endpoints/) | the external interface of the container proxy |
| [Endpoints](09_Endpoints/) | the Diverge Provider Protocol |
| [Shared](10_Shared/) | the endpoints of either protocol that link a section of it |

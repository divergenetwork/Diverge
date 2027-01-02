---
summary: 'The payload is the tag byte 10 followed by the head of one HTTP request as JSON: method, path and headers.'
files:
  frame: diverge-sdk-rs/src/container_proxy/outside/endpoints/api/client/request/frame.rs
  api_request: diverge-sdk-rs/src/shared/containers/api/request.rs
  frontend_request: diverge-sdk-rs/src/shared/containers/frontend/request.rs
---

```text
[10][request JSON …]
```

- **`method`.** A string: the request's method, as HTTP writes it.
- **`path`.** A string: the request's path and query, as the request
  line of an HTTP/1.1 request carries them.
- **`headers`.** An array of two-element arrays of strings, each a
  header name and its value, in the order the request carries them. A
  name may occur more than once. Absent, the request carries no
  header.
- **The path rule.** `path` is the string `/api`, or a string that
  begins with `/api/` or with `/api?`. The part of `path`
  before the first `?` contains no `\` character, and `path` contains
  no `#` character and no control character, which is a character of
  `U+0000` to `U+001F` or `U+007F`. No segment of the part before the first `?` is `.` or
  `..`. For this rule alone, and without regard to case, the sequence
  `%2e` is read as `.`, the sequences `%2f` and `%5c` are read as `/`,
  and a segment is the text between two consecutive `/` characters or
  after the last.
- **The path is not rewritten.** A path that satisfies the path rule
  reaches the program as the request carries it. A sequence `%2e`,
  `%2f` or `%5c` in it is not decoded.
- **Malformed.** A payload that does not decode as stated is answered
  by a response finish that no response precedes.

The request is defined by `diverge-sdk-rs/src/container_proxy/outside/endpoints/api/client/request/frame.rs`:

```rust
{{ frame }}
```

by `diverge-sdk-rs/src/shared/containers/api/request.rs`:

```rust
{{ api_request }}
```

and by `diverge-sdk-rs/src/shared/containers/frontend/request.rs`, whose head an API request carries:

```rust
{{ frontend_request }}
```

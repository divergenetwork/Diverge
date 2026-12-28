---
summary: 'An agent’s program declares, in the answer to its registration, zero or more tool templates: each one tool the caller deploys for it, stated as an image, what it is given beyond what the image needs, its arguments, its authorizer and its exposures, and named by the SHA-256 of its canonical bytes; a tool template that a program declares and a tool template that a caller makes by a request are one template, and a registration states the whole of what its agent declares.'
files:
  dependencies: diverge-sdk-rs/src/shared/containers/dependencies/mod.rs
  template: diverge-sdk-rs/src/shared/containers/dependencies/template.rs
  expose: diverge-sdk-rs/src/civilization/expose/expose.rs
  door: diverge-sdk-rs/src/civilization/expose/door.rs
---

A **dependency** is one tool that the caller deploys for an agent
container because the agent's program declared it. The program
declares a dependency by a **tool template**, in the member
`dependencies` of the answer to its
[registration](../01_Registration/#the-answer). This section states
who declares, the form of a tool template, its id, the rules a
declaration is held to, and what a registration does to the tools an
agent declares.

## Who declares

- **An agent's program.** Only the program of an agent container has
  dependencies.
- **A tool's program has none.** The proxy of a tool container does
  not carry on a `dependencies` its program answered with. A tool
  container depends on nothing.
- **A dependency is a tool.** The image a tool template names is a
  tool image. A declaration of a template that names an agent image
  is the error of the registration.
- **Registered as every tool container is.** The container of a
  dependency is registered as [Registration](../01_Registration/)
  states, with the `arguments` its template states, the id of its
  template, and its `owner`.

## The tool template

A tool template is one JSON object.

| Member | Value | Required |
|--------|-------|----------|
| `image` | the image, as [The image](../01_Registration/#the-image) states one | yes |
| `extra_memory` | a whole number of bytes, at least `0` and at most `18446744073709551615` | yes |
| `extra_disk` | a whole number of bytes, at least `0` and at most `18446744073709551615` | yes |
| `arguments` | any JSON value | yes |
| `authorizer` | an authorizer, as [Authorizers](../03_Authorizers/#the-forms) states one | yes |
| `expose` | an array of exposures | no |

- **One kind of template.** There is exactly one kind of tool
  template. The tool template that a program declares and the tool
  template that a caller makes by a request of its own have the same
  members, the same canonical bytes and the same id, and they are one
  template.
- **A declaration makes the template.** A caller that holds no
  template of the id a program declares makes the template from the
  declaration. A caller that holds a template of that id leaves it as
  it is.
- **`image`.** The tool image the tool is a container of.
- **`extra_memory`.** What the container has beyond the `memory` the
  image's document states. The limit of the container is the sum of
  the two. The value `0` gives the container what the image states
  and no more. A sum greater than `18446744073709551615` is the error
  of the registration.
- **`extra_disk`.** What the container may write beyond the `disk`
  the image's document states, summed as `extra_memory` is.
- **`arguments`.** The arguments the tool's container is registered
  with, verbatim.
- **`authorizer`.** What decides which requests of the civilization
  the tool's program is served, as [Authorizers](../03_Authorizers/)
  states. A template that lacks the member is no tool template, and an
  answer that declares one is not the answer of a registration.
- **`expose`.** The doors of the tool that are reached at a public
  URL. The array is absent when it is empty.
- **The `door` of an exposure.** An exposure names the door `frontend`
  only where the document of the template's image states `frontend` as
  `true`, and names the door `api` only where that document states
  `api` as `true`. The civilization refuses the registration that
  declares a template of which an exposure names a door that the
  document does not state as `true`.
- **The `path` of an exposure.** An exposure names a `path` only where
  the `scope` that the document of the template's image states is
  `template`. The civilization refuses the registration that declares
  a template whose image's `scope` is `instance` and of which an
  exposure names a `path`. An exposure of such a template may name a
  `provider`.
- **No provider.** A tool template names no provider for the
  container. The container runs where the caller chooses at each
  start. The `provider` of an exposure is the provider that serves the
  URL, and states nothing of where the container runs.
- **What the template does not state.** How the container is kept
  running, how far it is shared, and the memory and the disk it
  needs, are stated by the document of the image the template names,
  in its `mode`, its `scope`, its `memory` and its `disk`. No tool
  template states any of them.
- **No name and no instructions.** A tool template has no member that
  names it and none that describes it.

## The id

- **The hash.** The id of a tool template is the lowercase
  hexadecimal SHA-256 of its canonical bytes: sixty-four characters.
- **The canonical bytes.** The canonical bytes are the template as
  compact JSON, with every absent member omitted, the `references` of
  its `image` omitted, and the keys of every object, at every depth,
  sorted. The `arguments`, the `authorizer` and every exposure are
  included.
- **One id, one template.** Two tool templates of one id are one
  template, whether a program declared them or a caller made them. An
  answer that declares one id twice is the error of the registration.
- **A member that differs makes another template.** A template that
  differs from another in its `arguments`, in its `authorizer`, or in
  any other member its
  canonical bytes include, has another id and is another template.
- **The template and the owner name the tool.** A **tool** is exactly
  one tool template under exactly one owner. The owner is the one
  agent the tool is for, where the document of the template's image
  states the `scope` `instance`, and is no agent, where it states the
  `scope` `template`, as
  [Mode and Scope](../../07_Tool/04_Mode%20and%20Scope/#the-scope)
  states. The same template under the same owner is the same tool,
  whichever agent declares it. It is joined, and it is not deployed
  again.
- **No name and no index.** A tool has no name and no index. Its
  template's id and its owner are the whole of what names it.

## The rules

Each of the following is the error of the registration where it is
not kept, and the container does not begin.

1. **A tool image.** The image a template names is a tool image, and
   its document is one the caller can read.
2. **Not twice.** No id is declared twice in one answer.
3. **The sums are within the limit.** Neither the sum of the image's
   `memory` and `extra_memory`, nor the sum of the image's `disk` and
   `extra_disk`, exceeds `18446744073709551615`.
4. **What is named exists.** Every provider that an exposure names is
   one the caller has when the agent registers.
5. **The authorizer keeps its rules.** The `authorizer` of every
   template declared keeps
   [The rules of naming](../03_Authorizers/#the-rules-of-naming).

- **No authorizer is asked.** A declared template is deployed as
  declared. The caller puts no question to the authorizer of the
  declaring program for it.

## The making of a tool

The caller makes a tool where a registration declares its template,
where a request of a client gives it to an agent, or where an
authorizer names it, and where it does not exist.

1. **The template admits it.** The template keeps the rules of
   `extra_memory`, of `extra_disk` and of
   [an exposure](#the-tool-template).
2. **No path is another tool's.** No exposure of the tool has the path
   of an exposure of another tool that exists, where both name the same
   provider or where either names none.
3. **A path is kept.** A tool has the paths of its exposures from its
   making until its deletion, whether or not an agent has it and
   whether or not it is named.

- **A tool that is not made.** A tool that does not keep these rules
  is not made. The registration, the request or the naming that would
  have made it is refused.
- **A tool that exists.** A tool that exists is held to none of these
  rules again.

## What a registration does

An agent **has** a tool in exactly two ways. The agent **declares**
the tool where the answer to the latest registration of that agent
declares the tool's template. The agent's record **lists** the tool
where the caller's record of that agent names the tool's template. No
answer to a registration lists a tool. The caller changes what a
record lists by a request of the civilization protocol, which this part
does not define.

- **A registration states the whole of what an agent declares.** The
  tools an agent declares are exactly the tools of the templates that
  the answer to its latest registration declares, each under the
  owner its image's `scope` gives it. No earlier answer adds to them.
- **Declared no more.** A tool whose template an earlier registration
  of the agent declared, and whose template the latest registration
  does not declare, is declared by that agent no more.
- **What a record lists stays.** A registration changes nothing of
  what the record of an agent lists. A tool that the agent declares
  no more and that its record lists remains the agent's, and the
  agent is served it as before.
- **Both ways is once.** An agent that declares a tool and whose
  record lists the same tool has that tool exactly once.
- **What makes a tool.** The first declaration or listing of a
  template under an owner makes the tool, and so does the first naming
  of a template alone as an [authorizer](../03_Authorizers/#the-forms).
  Nothing else makes one.
  No request names a tool to make it.
- **A tool is kept until it is deleted.** A tool that no agent
  declares and that no agent's record lists continues to exist. The
  caller keeps its compartment of the scope `instance` and the
  database of that compartment. The caller does not keep the tool's
  container running, whatever the `mode` its image states, and opens
  no exposure of the tool, except where the tool is
  [named](../03_Authorizers/#a-named-tool) as an authorizer.
- **Had again, it is the same tool.** A later declaration or listing
  of the same template under the same owner makes no tool where that
  tool exists. The agent has the tool that exists, and the tool's
  program finds in the compartment of the scope `instance` everything
  that the compartment held.
- **What deletes a tool.** A tool is deleted by a request that names
  it, by the deletion of the agent that owns it, and by the deletion
  of an agent that deletes the tool's template. The caller
  refuses the request while any agent has the tool, and while the tool
  is [named](../03_Authorizers/#a-named-tool) as an authorizer. A listing that
  fails after it made a tool removes that tool where no other agent
  has it. Nothing else deletes a tool.
  With a tool whose owner is an agent, the caller deletes the tool's
  compartment of the scope `instance`, and the database of that
  compartment, as
  [Postgres](../../05_Proxy/03_Postgres/#the-three-scopes) states the
  compartment.
- **The template stays.** The deletion of the last tool of a template
  deletes nothing of the template. A tool template is deleted by a
  request that names it, and the caller refuses that request while
  a tool of the template exists. A tool template is also deleted by
  the deletion of an agent, where the template names a tool of that
  agent's as its authorizer, as
  [Authorizers](../03_Authorizers/#the-deletion-of-an-agent-that-owns-a-named-tool)
  states. Nothing else deletes a tool template. The compartment of the scope
  `template` of a tool template is deleted with the template, and by
  nothing else.
- **The deletion of an agent.** The caller deletes, with an agent,
  every tool whose owner is that agent. Where such a tool is
  [named](../03_Authorizers/#a-named-tool) as an authorizer, the
  caller either refuses the deletion or deletes what names the tool
  too, as
  [Authorizers](../03_Authorizers/#the-deletion-of-an-agent-that-owns-a-named-tool)
  states. The caller deletes no other tool that the agent had.

The exchange is stated by `diverge-sdk-rs/src/shared/containers/dependencies/mod.rs`:

```rust
{{ dependencies }}
```

A tool template is defined by `diverge-sdk-rs/src/shared/containers/dependencies/template.rs`:

```rust
{{ template }}
```

An exposure is defined by `diverge-sdk-rs/src/civilization/expose/expose.rs`:

```rust
{{ expose }}
```

and by `diverge-sdk-rs/src/civilization/expose/door.rs`:

```rust
{{ door }}
```

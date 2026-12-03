"""A template: what an agent, or a tool, is made from, held by its hash.

A template is everything about an agent or a tool that is the same for
every one made from it and that its image does not say of itself: the
image, what a container of it is given beyond what the image needs, the
arguments, and, where the template names them, the provider it runs on
with the volumes it mounts there and its FUSE mounts. The shape is one,
`Template`, written once here; which of the two it is for is its `type`,
the first member, `"agent"` for an agent template and `"tool"` for a
tool template, so the two kinds never hash the same and a template's
text says what it is for. Each family makes, lists and deletes its own.
What an agent's or a tool's create names is added beside the template's,
and replaces none of it.

# The id is the template's hash

The lowercase hexadecimal SHA-256 of the template's `canonical` bytes:
its compact JSON, absent members omitted, the image's `references`
absent too (one image under different names is one template), no
whitespace, every object key sorted at every depth; see
`Template.hashed`. Sixty-four characters. The daemon computes it on a
create and answers it; a caller may compute it the same way and need
not.

# The arguments are shown only where asked, and allowed

A get and a list answer a template as a `Shown`: the template, its
`arguments` present only where the request said `"arguments": true`,
which takes the `arguments` action over the template beside the `get`
or the `list`."""

from diverge_sdk._lazy import submodules

from .template import *  # noqa: F403
from .shown import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())

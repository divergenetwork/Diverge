"""Image build request data. What a caller hands the civilization to build an
image: `Frame`, the provider, the Containerfile and the context; and
`Context`, the directory of a volume the build reads from."""

from .context import *  # noqa: F403
from .frame import *  # noqa: F403

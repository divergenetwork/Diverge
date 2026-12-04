"""What each ask's channel decodes to: the run's manifest, blob and prove
answers, an icon's and the document's whole, read as a caller reads
them, by `containers.client.unary` and `ChannelStream`. None has a
refusal: the OCI exchange has no error vocabulary, and a provider asked
for a digest the image does not reach, or for a proof under a platform
that names nothing, finishes the channel with nothing; every answer of
an icon's and the document's is the item."""

from diverge_sdk._lazy import submodules

from .icon import *  # noqa: F403
from .info_frame import *  # noqa: F403
from .oci_blob import *  # noqa: F403
from .oci_manifest import *  # noqa: F403
from .oci_prove import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())

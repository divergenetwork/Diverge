"""An image's icons: three files beside its document, by fixed names,
each read of the image and answered on the image's own scope.

An image keeps what it says of itself in the directory `.diverge` at
the root of its filesystem. Its document is one file of it. Its icons
are three more, each optional, each by a name that never changes (see
`Which`):

| file | is |
|------|----|
| `/.diverge/icon.svg` | an SVG image |
| `/.diverge/icon-512.png` | a PNG image, 512 pixels wide and 512 high |
| `/.diverge/icon-64.png` | a PNG image, 64 pixels wide and 64 high |

The rules:

1. **An icon is there when its file is.** No document names it, and
   none is read to find it.
2. **An icon is at most `info.MAX_BYTES`**, as every file of the
   directory is.
3. **An icon is what its name says.** A file that is not a valid SVG
   image, or not a valid PNG image of its name's size, is no icon:
   `valid` states what each is, and whoever reads the file out of an
   image checks it before it answers it.

On an `images::read` scope that holds the image, a caller opens one
channel per icon it wants, each carrying nothing, and the provider
answers each with one `response.Frame` and the finish.
"""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

from .which import *  # noqa: F403

if TYPE_CHECKING:
    from . import (
        response as response,
        valid as valid,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ('response', 'valid', ))

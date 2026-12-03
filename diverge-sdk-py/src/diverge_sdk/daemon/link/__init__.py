"""A link: one tab of one thing a daemon holds, written as a URI.

A program that wants a reader taken somewhere (to an agent's log, a
tool's frontend, a tool's console) writes a `Link` into what it says. A
client that draws the text makes the link something to press, and
pressing it opens that tab of that thing. The rules:

1. **The scheme is `diverge`.** A link is `diverge://`, then its parts,
   each separated from the next by one `/`: the family, what names the
   thing in it, and the tab. Nothing follows the tab.
2. **A link names no daemon.** It is read against the daemon it was
   shown from.
3. **A thing is named once and for all**, never by its name: by its
   template and its index, as its list item carries them. The forms,
   each a `Target`:

   | Link | The thing |
   |---|---|
   | `diverge://accounts/<issuer>/<subject>/<tab>` | an account |
   | `diverge://agents/<template>/<index>/<tab>` | an agent |
   | `diverge://standalone-tools/<template>/<index>/<tab>` | a standalone tool |
   | `diverge://connected-standalone-tools/<daemon>/<template>/<tool index>/<index>/<tab>` | a connected tool |
   | `diverge://dependency-tools/<template>/<tab>` | a dependency tool whose scope is `template` |
   | `diverge://dependency-tools/<template>/<agent template>/<agent index>/<tab>` | a dependency tool whose scope is `instance` |
4. **The tab is one of four**, a `Tab`: `logs`, `filesystem`, `console`,
   `frontend`. An account has `logs` alone; an agent `logs`,
   `filesystem` and `console`; a standalone tool and a dependency tool
   all four; a connected tool `logs` alone. A link to a tab its kind has
   not is no link.
5. **A part is written percent-encoded.** Every byte of its UTF-8 but
   the unreserved ones (letters, digits, `-`, `.`, `_`, `~`) is `%` and
   two hexadecimal digits, upper case. An index is in decimal, with no
   sign and no leading zero. Every link has one spelling, the one
   `str(link)` writes; `Link.from_str` reads either case of the
   hexadecimal digits and nothing else `str` would not write.
6. **A link promises nothing.** That the thing is there, that its image
   has a frontend, that the reader may read it: each is found when the
   link is pressed."""

from diverge_sdk._lazy import submodules

from .error import *  # noqa: F403
from .part import *  # noqa: F403
from .tab import *  # noqa: F403
from .target import *  # noqa: F403
from .link import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())

// A link: one tab of one thing a daemon holds, written as a URI.
//
// A program that wants a reader taken somewhere — to an agent's log,
// a tool's frontend, a tool's console — writes a link into what it
// says: a message, the body of a request, anything a client draws as
// text. A client that draws the text makes the link something to
// press, and pressing it opens that tab of that thing. The rules:
//
// 1. The scheme is `diverge`. A link is `diverge://`, then its parts,
//    each separated from the next by one `/`: the family, what names
//    the thing in it, and the tab. Nothing follows the tab.
// 2. A link names no daemon. It is read against the daemon it was
//    shown from: a link in a log, against the daemon the log is of; a
//    link in a request, against the daemon the request came from.
// 3. A thing is named once and for all, never by its name:
//
//    diverge://accounts/<issuer>/<subject>/<tab>
//    diverge://agents/<template>/<index>/<tab>
//    diverge://standalone-tools/<template>/<index>/<tab>
//    diverge://connected-standalone-tools/<daemon>/<template>/<tool index>/<index>/<tab>
//    diverge://dependency-tools/<template>/<tab>
//    diverge://dependency-tools/<template>/<agent template>/<agent index>/<tab>
//
//    A dependency tool whose scope is `template` is its template
//    alone; one whose scope is `instance` has the agent it is for
//    after it. No create holds a connected tool from a tool named
//    by its name; one held so from before has no link.
// 4. The tab is `logs`, `filesystem`, `console` or `frontend`. An
//    account has `logs` alone; an agent `logs`, `filesystem` and
//    `console`; a standalone tool and a dependency tool all four; a
//    connected tool `logs` alone. A link to a tab its kind has not is
//    no link.
// 5. A part is written percent-encoded: every byte of its UTF-8 but
//    letters, digits, `-`, `.`, `_` and `~` is `%` and two
//    hexadecimal digits, upper case. An index is in decimal, with no
//    sign and no leading zero. `format` writes the one spelling a
//    link has; `parse` reads either case of the hexadecimal digits
//    and nothing else `format` would not write.
// 6. A link promises nothing: that the thing is there, that its image
//    has a frontend, that the reader may read it, is each found when
//    the link is pressed.

export * from "./tab.js";
export * from "./target.js";
export * from "./link.js";

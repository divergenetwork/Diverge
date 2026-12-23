// Asking an agent something: a chat message, or a structured
// decision, by the request's `type`. Both go to the agent in one
// order, whichever kind each is: see "The order". Unwatched, the
// answer is the request's fate; watched, it is what the agent's log
// takes of it. One grant covers both: `message`, over agents.
//
// A message is what makes an agent active. It deploys the agent if
// its container is down, and with it every tool the agent is served —
// the tools its program declares and the tools its record lists, of
// either scope, lazy or eager, another civilization's among them — all
// started together and all waited for; a
// tool that cannot be deployed fails the start, naming the tool, and
// the message with it. A message for an agent that is up already
// first brings back any tool it is served that has gone down; one
// that cannot be brought back fails the message, and nothing is
// delivered. The agent holds its tools from its registration, while a
// message is on its way into it, and while it is active.
//
// # The order
//
// An agent takes what it is asked in the order the civilization received
// the requests. The rules:
//
// 1. **Per agent.** The order is each agent's own. Nothing is said
//    of two requests for two agents, and a request never waits on
//    one for another agent.
// 2. **By arrival.** A request's place is taken as the civilization reads
//    it, off whatever connection it came on: a client's socket, a
//    container's own connection, or a connect another civilization's tool
//    sends it over.
// 3. **Whoever sent it.** Two senders' requests for one agent are
//    taken in the order they arrived, as one sender's are. Two
//    requests one sender puts on one connection arrive in the order
//    it sent them. On two connections they arrive in whichever
//    order the network brings them: a sender that needs an order
//    across connections waits for each answer before it sends the
//    next.
// 4. **However it is named.** A request naming the agent by its
//    name and one naming it by its template and index are one
//    agent's, in one order.
// 5. **A request refused takes no place.** One that is forbidden,
//    names no agent, or is refused for its content holds nothing
//    back.
// 6. **A relayed request is ordered where it is served**: by the
//    civilization it is relayed to, as it arrives there.
// 7. **A name that changes hands.** A request written with a name
//    the agent was given only after a later request for it had been
//    looked up is not ordered against that later one. Template and
//    index never change, and are always ordered.
//
// # An agent of another civilization's
//
// A tool another civilization's agent lists is reached by that civilization
// over a `tools.connect` it holds for that agent, and the tool is
// told so: every call's `Caller` carries the account's `identity`
// and the `agent` the connect is for: one the account holds on the
// tool's civilization (see `accounts.agents`). A request with `account`
// asks that agent something. The rules:
//
// 1. **The tool's own container asks.** Any other requester naming
//    an `account` is `forbidden`.
// 2. **By its four members.** With `account`, `agent` names the
//    agent as the caller's `agent` does — `civilization_issuer`,
//    `civilization_subject`, `template` and `index` — and any other form is
//    the request's error. Without `account`, the four-member form is
//    the request's error.
// 3. **Over that agent's connect.** The request goes to the civilization
//    that holds a connect to the asking tool for that account's
//    agent, over that connect, and is served there as a request for
//    that agent is: the same checks of its content, the same order,
//    the same answers, frame for frame, watched or not. Where two
//    connects are held for the one agent, the one opened last takes
//    it. No grant is judged: the connect held for the agent is what
//    allows it. That civilization holds the connect for as long as the
//    agent lists the tool, so the request reaches an agent that is
//    not running, and starts it.
// 4. **No such connect** is `not_connected`: none is open on the
//    asking tool for that account's agent.
// 5. **The sender is the tool.** The agent's log names the tool as
//    the civilization that has the agent names it: by its template, and
//    the civilization it is on.
// 6. **A connect that ends** before the request's outcome is known
//    is the request's error. The request may have reached the
//    agent all the same: nothing takes one back.

export * as client from "./client/index.js";
export * as server from "./server/index.js";

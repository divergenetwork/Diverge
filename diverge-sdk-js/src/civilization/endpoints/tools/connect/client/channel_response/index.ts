// What the holder of a connect answers a message with.
//
// `Frame` is the answer to a `server.channel_request.Message` the
// civilization sends over the connect: what an `agents.message` answers,
// frame for frame, then the channel's finish. A
// `server.channel_request.MessageCancel` is answered by a bare finish
// and has no frame here.

export * from "./frame.js";

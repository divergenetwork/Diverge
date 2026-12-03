// What a client's channel request frame carries for a terminal: its
// input, as `shared.containers.terminal` states it — stdin, a resize,
// the cancel.

export { Input as Frame, InputError as FrameError, encode, decode, CANCELS } from "../../../../../../shared/containers/terminal/input.js";

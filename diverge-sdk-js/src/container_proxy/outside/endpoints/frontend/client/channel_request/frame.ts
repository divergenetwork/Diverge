// What a client's channel request frame carries for a frontend
// request: its input, as `shared.containers.frontend` states it — a
// piece of the body, its end, the cancel.

export { Input as Frame, InputError as FrameError, encode, decode, CANCELS } from "../../../../../../shared/containers/frontend/input.js";

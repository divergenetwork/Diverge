// What a client's channel request frame carries for an API request:
// its input, as `shared.containers.api` states it — a frontend
// request's.

export { Input as Frame, InputError as FrameError, encode, decode, CANCELS } from "../../../../../../shared/containers/frontend/input.js";

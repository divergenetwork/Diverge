// What a server's channel response frame carries on a container FUSE
// serve's filetree channel: the `volumes.fuse_serve` filetree frame,
// byte for byte — `0` a filetree frame, `1` an error — relayed from
// the container's proxy as it came. The tree is the container's: the
// snapshot is the directory the request named, less what the proxy
// leaves out of every tree, and the changes after it are every change
// in the subtree — the serve's own asks, and whatever the program
// does. A directory the proxy could not watch is in the snapshot with
// `changes` false, and no change under it is sent.

export { Frame, decode } from "../../../../../volumes/fuse_serve/server/channel_response/filetree.js";

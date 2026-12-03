// An image's icons: three files beside its document, by fixed names
// — `/.diverge/icon.svg`, `/.diverge/icon-512.png`,
// `/.diverge/icon-64.png` — each optional, each read of the image and
// answered on the image's own scope — `Which` of them, and `valid`,
// what each must be. No document names them. A
// provider answers one only where it is a valid image of the kind and
// the size its name says.

export * as response from "./response/index.js";
export * as valid from "./valid.js";
export * from "./which.js";

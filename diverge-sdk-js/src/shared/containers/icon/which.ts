// Which of an image's three icons.

import { z } from "zod";
import * as valid from "./valid.js";

/**
 * One of the three icons an image may ship, each a file of its
 * `/.diverge` by a fixed name: `svg`, `/.diverge/icon.svg`; `png512`,
 * the 512 by 512 PNG `/.diverge/icon-512.png`; `png64`, the 64 by 64
 * PNG `/.diverge/icon-64.png`.
 */
export const Which = z.enum(["svg", "png512", "png64"]);
export type Which = z.infer<typeof Which>;

/** All three, in the order of their channels. */
export const ALL: readonly Which[] = ["svg", "png512", "png64"];

/** The icon's file name in the image's `/.diverge`: exactly `icon.svg`, `icon-512.png` or `icon-64.png`. */
export function file(which: Which): string {
  switch (which) {
    case "svg":
      return "icon.svg";
    case "png512":
      return "icon-512.png";
    case "png64":
      return "icon-64.png";
  }
}

/** The icon whose file name `name` is, if it is one. */
export function of(name: string): Which | undefined {
  return ALL.find((which) => file(which) === name);
}

/**
 * Whether `bytes` are this icon: a valid SVG image, or a valid PNG
 * image of the size the icon is — resolving where they are, rejecting
 * with the `Invalid` where they are not. See `valid`.
 */
export async function validate(which: Which, bytes: Uint8Array): Promise<void> {
  switch (which) {
    case "svg":
      return valid.svg(bytes);
    case "png512":
      return valid.png(bytes, 512);
    case "png64":
      return valid.png(bytes, 64);
  }
}

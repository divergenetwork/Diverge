// A platform an image is for, as a string.

import { z } from "zod";

/**
 * The platform an OCI index entry, or an image's own config, states,
 * as the one string everything here names a platform by. The rules:
 *
 * 1. `os/architecture`, the two as the manifest states them, with one
 *    slash between: `linux/amd64`, `linux/arm64`.
 * 2. `/variant` after, where there is one: `linux/arm/v7`. A platform
 *    with no variant, or an empty one, has no third part.
 * 3. As stated, and compared whole. Nothing is normalized:
 *    `linux/arm64` and `linux/arm64/v8` are two platforms, because two
 *    manifests said two things.
 */
export function of(os: string, architecture: string, variant?: string | null): string {
  return variant ? `${os}/${architecture}/${variant}` : `${os}/${architecture}`;
}

/**
 * Whether `platform` is a platform string a request may carry: two
 * parts or three, each one or more of lowercase letters, digits, `.`,
 * `_` and `-`. What a manifest states is not held to this — a listing
 * reports whatever a manifest said — but what a caller asks for is, so
 * that a platform asked for is one a manifest could state.
 */
export function valid(platform: string): boolean {
  const parts = platform.split("/");
  return (parts.length === 2 || parts.length === 3) && parts.every((part) => /^[a-z0-9._-]+$/.test(part));
}

/**
 * A list of platforms that names at least one, for a member that is
 * required to. An empty list does not parse, and neither does one
 * naming a platform twice or one that is not `valid`: a list of the
 * platforms asked for, or held out, says each once.
 */
export const some = z.array(z.string()).superRefine((platforms, context) => {
  if (platforms.length === 0) {
    context.addIssue({ code: "custom", message: "no platform is named: at least one is required" });
    return;
  }
  platforms.forEach((platform, index) => {
    if (!valid(platform)) {
      context.addIssue({ code: "custom", message: `\`${platform}\` is not a platform: \`os/architecture\`, or \`os/architecture/variant\`` });
      return;
    }
    if (platforms.slice(0, index).includes(platform)) {
      context.addIssue({ code: "custom", message: `the platform \`${platform}\` is named twice` });
    }
  });
});

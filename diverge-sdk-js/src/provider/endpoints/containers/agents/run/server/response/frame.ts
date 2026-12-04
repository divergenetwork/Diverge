// What a server's response frame carries for an agent container run.

import { z } from "zod";
import { DecodeError, jsonOf, splitTag } from "../../../../../../../wire/decode.js";
import { json, tagged } from "../../../../../../../wire/encode.js";
import { Id } from "../../../../../../../shared/containers/response/id.js";
import { VolumeFuseServed } from "../../../../../../../shared/containers/response/volume_fuse_served.js";
import { VolumeHeld } from "../../../../../../../shared/containers/response/volume_held.js";
import { VolumeMode } from "../../../../../../../shared/containers/response/volume_mode.js";
import { VolumeMountUnsupported } from "../../../../../../../shared/containers/response/volume_mount_unsupported.js";
import { VolumeMounted } from "../../../../../../../shared/containers/response/volume_mounted.js";
import { Error } from "../../../../../../../shared/error.js";
import { AgenticLoopChunk } from "./chunk.js";

/**
 * A run's answer: the container's id, then the agent's conversation
 * for as long as the scope lives, each loop of it bracketed by the
 * proxy's own word that it began and that it ended — or the volume
 * that refused it, or a failure.
 *
 * A payload leads with one byte saying which — `0` `id`, `1`
 * `volume_held`, `2` `volume_mounted`, `3` `volume_fuse_served`,
 * `4` `volume_mount_unsupported`, `5` `volume_mode`, `6` `error`,
 * `7` `chunk`, `8` `active`, `9` `inactive`, `10` `unsupported`,
 * `11` `proof_failed` — and the rest is that variant's own JSON, or
 * nothing: the four bare words carry nothing after the byte.
 *
 * | the scope | means |
 * |-----------|-------|
 * | an id, then quiet, and stays open | the container is running, and no loop has run |
 * | an id, an active, then chunks, and stays open | the container is running, a loop is running, and the agent is speaking |
 * | …an active, chunks, an inactive, and stays open | that loop ran and ended; the agent is quiet until the next message |
 * | a volume held, then a finish | it never started: that volume is under a stat, a read, a write, a filetree, an edit or a delete |
 * | a volume mounted, then a finish | it never started: a running container has that volume, and the provider mounts a volume of its mode once |
 * | a volume FUSE served, then a finish | it never started: a FUSE serve has that volume, and the provider does not mount a volume of its mode beside one |
 * | a volume mount unsupported, then a finish | it never started: the provider does not mount a volume of that volume's mode |
 * | a volume mode, then a finish | it never started: that volume is not in the mode its mount names |
 * | unsupported, then a finish | it never started: the provider runs no containers |
 * | proof failed, then a finish | it never started: the caller supplied the image and did not prove it holds it |
 * | an error, then a finish | it never came up, or it is gone |
 * | a finish, with no error | the run is over — a cancel, or the container's own end |
 *
 * The conversation is this stream: an `enqueue` with no loop running
 * starts one, an enqueue while one runs joins the queue, and either
 * way what the agent says arrives here, chunk by chunk, in order. The
 * proxy marks the loop, and only the proxy can: `active` before a
 * loop's first chunk, `inactive` after its last, so a caller knows
 * whether the agent is busy from the stream alone.
 *
 * The tag is not decoration: a chunk is told apart by a `type`
 * inside it, while an `error` is an arbitrary JSON value — possibly an
 * object with a `type` member. The byte in front keeps a provider's
 * error from being read as a chunk, and keeps `active` and
 * `inactive` the proxy's alone.
 */
export const Frame = z.union([
  /** The container's id. Tag `0`. Arrives once, whenever the provider has it. */
  z.strictObject({ id: Id }),
  /** Refused: a volume it names is under a stat, a read, a write, a filetree, an edit or a delete. Tag `1`. The first and only response; the finish follows. */
  z.strictObject({ volume_held: VolumeHeld }),
  /** Refused: a running container has a volume it names, and the provider mounts a volume of that mode once. Tag `2`. */
  z.strictObject({ volume_mounted: VolumeMounted }),
  /** Refused: a FUSE serve has a volume it names, and the provider does not mount a volume of that mode beside one. Tag `3`. */
  z.strictObject({ volume_fuse_served: VolumeFuseServed }),
  /** Refused: the provider does not mount a volume of the named volume's mode. Tag `4`. */
  z.strictObject({ volume_mount_unsupported: VolumeMountUnsupported }),
  /** Refused: a volume it names is not in the mode its mount names; carries the mode it is in. Tag `5`. */
  z.strictObject({ volume_mode: VolumeMode }),
  /** A failure: the container never came up, or is gone. Tag `6`. The last response of its scope. */
  z.strictObject({ error: Error }),
  /** One chunk of the agent's conversation, within a loop. Tag `7`. */
  z.strictObject({ chunk: AgenticLoopChunk }),
  /** A loop began: the agent's server took the message and is working. Tag `8`, and nothing after it. */
  z.literal("active"),
  /** A loop ended, however it ended. Tag `9`, and nothing after it. */
  z.literal("inactive"),
  /** Refused: the provider runs no containers — its `containers` capability is `false`. Tag `10`. */
  z.literal("unsupported"),
  /** Refused: the provider took the image from the caller, and the caller did not prove it holds it. Tag `11`. */
  z.literal("proof_failed"),
]);
export type Frame = z.infer<typeof Frame>;

const ID = 0;
const VOLUME_HELD = 1;
const VOLUME_MOUNTED = 2;
const VOLUME_FUSE_SERVED = 3;
const VOLUME_MOUNT_UNSUPPORTED = 4;
const VOLUME_MODE = 5;
const ERROR = 6;
/** Tag of `chunk`: a provider relaying the proxy's begin stream writes it in front of each chunk's JSON. */
export const CHUNK = 7;
/** Tag of `active`. */
export const ACTIVE = 8;
/** Tag of `inactive`. */
export const INACTIVE = 9;
const UNSUPPORTED = 10;
const PROOF_FAILED = 11;

/** The tag, then the variant's JSON, or the tag alone for the four bare words. */
export function encode(frame: Frame): Uint8Array {
  switch (frame) {
    case "active":
      return tagged(ACTIVE);
    case "inactive":
      return tagged(INACTIVE);
    case "unsupported":
      return tagged(UNSUPPORTED);
    case "proof_failed":
      return tagged(PROOF_FAILED);
  }
  if ("id" in frame) return tagged(ID, json(Id, frame.id));
  if ("volume_held" in frame) return tagged(VOLUME_HELD, json(VolumeHeld, frame.volume_held));
  if ("volume_mounted" in frame) return tagged(VOLUME_MOUNTED, json(VolumeMounted, frame.volume_mounted));
  if ("volume_fuse_served" in frame) return tagged(VOLUME_FUSE_SERVED, json(VolumeFuseServed, frame.volume_fuse_served));
  if ("volume_mount_unsupported" in frame) return tagged(VOLUME_MOUNT_UNSUPPORTED, json(VolumeMountUnsupported, frame.volume_mount_unsupported));
  if ("volume_mode" in frame) return tagged(VOLUME_MODE, json(VolumeMode, frame.volume_mode));
  if ("error" in frame) return tagged(ERROR, json(Error, frame.error));
  return tagged(CHUNK, json(AgenticLoopChunk, frame.chunk));
}

/** The frame out of its payload, each variant's JSON parsed by its schema; a tag that names no variant is the `unexpected_tag` error. */
export function decode(bytes: Uint8Array): Frame {
  const [tag, rest] = splitTag(bytes);
  switch (tag) {
    case ID:
      return { id: Id.parse(jsonOf(rest)) };
    case VOLUME_HELD:
      return { volume_held: VolumeHeld.parse(jsonOf(rest)) };
    case VOLUME_MOUNTED:
      return { volume_mounted: VolumeMounted.parse(jsonOf(rest)) };
    case VOLUME_FUSE_SERVED:
      return { volume_fuse_served: VolumeFuseServed.parse(jsonOf(rest)) };
    case VOLUME_MOUNT_UNSUPPORTED:
      return { volume_mount_unsupported: VolumeMountUnsupported.parse(jsonOf(rest)) };
    case VOLUME_MODE:
      return { volume_mode: VolumeMode.parse(jsonOf(rest)) };
    case ERROR:
      return { error: Error.parse(jsonOf(rest)) };
    case CHUNK:
      return { chunk: AgenticLoopChunk.parse(jsonOf(rest)) };
    case ACTIVE:
      return "active";
    case INACTIVE:
      return "inactive";
    case UNSUPPORTED:
      return "unsupported";
    case PROOF_FAILED:
      return "proof_failed";
    default:
      throw new DecodeError("unexpected_tag", tag);
  }
}

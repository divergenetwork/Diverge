// Why a run ended unexpectedly.

import { z } from "zod";

/**
 * Why a run ended without anyone asking it to, as its `undeployed`
 * says: the connection the run was on ended, one of those the civilization
 * keeps to the run's provider, whether or not it has others to that
 * provider still; the provider was disabled, and every connection to
 * it closed; the provider's record was edited so that it no longer
 * admits the connection the run was on, and that connection closed;
 * the civilization stopped; the civilization ended without stopping and kept the
 * run's end at its next start; the container exited on its own; the
 * run's stream failed — the `error` kept before says how; or a FUSE
 * mount of the run's lost its serve: the connection the serve was on
 * ended — to the provider that holds the mounted volume, or to the
 * civilization the volume is on, at any hop; or, for another civilization's tool
 * alone, the civilization that runs it ended the connect it was reached by —
 * the tool detached there from the agent the connect was for, that
 * agent deleted there or its lease run out, or a civilization relaying the
 * connect lost the way — while the connection under it stayed.
 */
export const Reason = z.enum(["provider_lost", "provider_disabled", "provider_edited", "civilization_stopped", "civilization_died", "exited", "failed", "mount_lost", "connect_ended"]);
export type Reason = z.infer<typeof Reason>;

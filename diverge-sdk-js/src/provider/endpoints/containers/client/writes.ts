// The writes a scope has started and not yet been asked for.

/**
 * A write's content, as the caller supplies it: the whole of it at
 * once, or pieces in order as they come. A piece that throws is the
 * failure that ends them, carried to the provider as an error with the
 * thrown error's message.
 */
export type Content = Uint8Array | AsyncIterable<Uint8Array>;

/**
 * The content of every write this end has opened a `write_path`
 * channel for and the provider has not yet asked for, by write id.
 *
 * A write is two exchanges: the caller names the path on a channel of
 * its own, and the provider opens a channel back asking for the
 * content by the id the caller chose. This is where the content waits
 * between the two. Ids are minted here, unique among the writes
 * pending on the scope, and free again once the content has been
 * taken — a reused id after a write has finished is fine, since
 * nothing remembers.
 */
export class Writes {
  #next = 0;
  readonly #content = new Map<number, Content>();

  /** How many are pending. */
  get pending(): number {
    return this.#content.size;
  }

  /** Keep `content` until the provider asks for it, under a fresh id. */
  register(content: Content): number {
    let writeId = this.#next;
    while (this.#content.has(writeId)) {
      writeId = (writeId + 1) >>> 0;
    }
    this.#next = (writeId + 1) >>> 0;
    this.#content.set(writeId, content);
    return writeId;
  }

  /** The content under `writeId`, if the provider's ask names a write this end started; taken, so a second ask finds nothing. */
  take(writeId: number): Content | undefined {
    const content = this.#content.get(writeId);
    this.#content.delete(writeId);
    return content;
  }
}

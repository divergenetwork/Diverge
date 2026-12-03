// What an icon's file must be.
//
// One function per kind of file, used by whoever reads an icon out of
// an image, so that every party agrees on what an icon is. Each is
// called on a file already held to `info.MAX_BYTES`. Both are written
// out here — an XML reader and a PNG reader — with nothing but the
// globals a browser has: `TextDecoder` and `DecompressionStream`.

/** The namespace an SVG image's elements are in. */
const SVG = "http://www.w3.org/2000/svg";

/** The namespace the `xml` prefix is bound to, always. */
const XML = "http://www.w3.org/XML/1998/namespace";

/**
 * Why a file is not the icon its name says:
 *
 * - `utf8`: the file is not UTF-8, which an SVG icon is.
 * - `xml`: the file is not well-formed XML, or has a document type
 *   declaration; `message` says what.
 * - `root`: the outermost element is not `svg` in the SVG namespace.
 * - `script`: the image has a `script` element, or an attribute whose
 *   name begins with `on`.
 * - `png`: the file is not a PNG image that decodes; `message` says
 *   what.
 * - `size`: the PNG image is not of the size its name says: `width`
 *   and `height` are what it is.
 */
export type InvalidKind = "utf8" | "xml" | "root" | "script" | "png" | "size";

/** Why a file is not the icon its name says. */
export class Invalid extends Error {
  /** Which. */
  readonly kind: InvalidKind;
  /** The parser's or the decoder's message, for `xml` and `png`. */
  readonly detail: string | undefined;
  /** Its width in pixels, for `size`. */
  readonly width: number | undefined;
  /** Its height in pixels, for `size`. */
  readonly height: number | undefined;

  constructor(kind: InvalidKind, detail?: string, size?: { width: number; height: number }) {
    super(
      kind === "utf8"
        ? "the icon is not UTF-8"
        : kind === "xml"
          ? `the icon is not well-formed XML with no document type declaration: ${detail}`
          : kind === "root"
            ? "the icon's outermost element is not `svg` in the SVG namespace"
            : kind === "script"
              ? "the icon has a `script` element or an attribute whose name begins with `on`"
              : kind === "png"
                ? `the icon is not a PNG image: ${detail}`
                : `the icon is ${size?.width} by ${size?.height} pixels`,
    );
    this.name = "Invalid";
    this.kind = kind;
    this.detail = detail;
    this.width = size?.width;
    this.height = size?.height;
  }
}

// ---------------------------------------------------------------- SVG

/** A name's characters, as XML 1.0 fifth edition states them. */
const NAME_START = "A-Z_a-z\\u00C0-\\u00D6\\u00D8-\\u00F6\\u00F8-\\u02FF\\u0370-\\u037D\\u037F-\\u1FFF\\u200C-\\u200D\\u2070-\\u218F\\u2C00-\\u2FEF\\u3001-\\uD7FF\\uF900-\\uFDCF\\uFDF0-\\uFFFD\\u{10000}-\\u{EFFFF}";
const NAME_REST = `${NAME_START}\\-.0-9\\u00B7\\u0300-\\u036F\\u203F-\\u2040`;
/** A name with no colon: what each side of a qualified name is. */
const NCNAME = new RegExp(`^[${NAME_START}][${NAME_REST}]*`, "u");
/** A character XML allows in a document. */
const CHAR = /^[\t\n\r\u0020-\uD7FF\uE000-\uFFFD\u{10000}-\u{10FFFF}]*$/u;

/** A malformed document: the message is the reader's. */
class Malformed extends Error {}

/** What the reader reports of every element, for rules 3 and 4. */
interface Seen {
  readonly local: string;
  readonly namespace: string | undefined;
  readonly attributes: readonly string[];
}

/**
 * A reader of one XML document that knows only what rules 2 to 4
 * need: whether the text is well-formed, with namespaces, and no
 * document type declaration; and each element's local name, its
 * namespace, and its attributes' local names.
 */
class Reader {
  readonly #text: string;
  #at = 0;

  constructor(text: string) {
    this.#text = text;
  }

  /** Every element, in document order; the first is the root. */
  read(): Seen[] {
    if (!CHAR.test(this.#text)) {
      throw new Malformed("a character XML does not allow");
    }
    if (this.#text.startsWith("\uFEFF")) {
      this.#at = 1;
    }
    if (this.#starts("<?xml") && /[\s?]/.test(this.#text[this.#at + 5] ?? "")) {
      this.#declaration();
    }
    const seen: Seen[] = [];
    this.#misc();
    if (this.#starts("<!DOCTYPE")) {
      throw new Malformed("a document type declaration is not allowed");
    }
    if (!this.#starts("<") || this.#starts("<!") || this.#starts("<?")) {
      throw new Malformed("no root element");
    }
    this.#element(seen, new Map([["xml", XML]]));
    this.#misc();
    if (this.#at !== this.#text.length) {
      throw new Malformed(this.#starts("<!DOCTYPE") ? "a document type declaration is not allowed" : "content after the root element");
    }
    return seen;
  }

  #starts(prefix: string): boolean {
    return this.#text.startsWith(prefix, this.#at);
  }

  #space(): boolean {
    const start = this.#at;
    while (/[ \t\r\n]/.test(this.#text[this.#at] ?? "")) {
      this.#at++;
    }
    return this.#at > start;
  }

  #expect(literal: string): void {
    if (!this.#starts(literal)) {
      throw new Malformed(`expected \`${literal}\``);
    }
    this.#at += literal.length;
  }

  /** Everything up to `end`, which is consumed. */
  #until(end: string): string {
    const index = this.#text.indexOf(end, this.#at);
    if (index < 0) {
      throw new Malformed(`unterminated, \`${end}\` never comes`);
    }
    const out = this.#text.slice(this.#at, index);
    this.#at = index + end.length;
    return out;
  }

  #ncname(): string {
    const match = NCNAME.exec(this.#text.slice(this.#at, this.#at + 1024));
    if (match === null) {
      throw new Malformed("expected a name");
    }
    this.#at += match[0].length;
    return match[0];
  }

  /** A qualified name: a name, or a prefix, a colon and a name. */
  #qname(): string {
    const first = this.#ncname();
    if (this.#text[this.#at] === ":") {
      this.#at++;
      return `${first}:${this.#ncname()}`;
    }
    return first;
  }

  #declaration(): void {
    const body = this.#until("?>");
    if (!/^<\?xml\s+version\s*=\s*("1\.[0-9]+"|'1\.[0-9]+')(\s+encoding\s*=\s*("[A-Za-z][A-Za-z0-9._-]*"|'[A-Za-z][A-Za-z0-9._-]*'))?(\s+standalone\s*=\s*("(yes|no)"|'(yes|no)'))?\s*$/.test(body)) {
      throw new Malformed("a malformed XML declaration");
    }
  }

  /** Comments, processing instructions and white space. */
  #misc(): void {
    for (;;) {
      this.#space();
      if (this.#starts("<!--")) {
        this.#comment();
      } else if (this.#starts("<?")) {
        this.#instruction();
      } else {
        return;
      }
    }
  }

  #comment(): void {
    this.#at += 4;
    const body = this.#until("-->");
    if (body.includes("--") || body.endsWith("-")) {
      throw new Malformed("`--` inside a comment");
    }
  }

  #instruction(): void {
    this.#at += 2;
    const target = this.#ncname();
    if (target.toLowerCase() === "xml") {
      throw new Malformed("a processing instruction named `xml`");
    }
    if (this.#starts("?>")) {
      this.#at += 2;
      return;
    }
    if (!this.#space()) {
      throw new Malformed("a processing instruction's target runs into its content");
    }
    this.#until("?>");
  }

  /** A reference after its `&`, as the text it stands for. */
  #reference(): string {
    const body = this.#until(";");
    const named: Record<string, string> = { lt: "<", gt: ">", amp: "&", apos: "'", quot: '"' };
    const known = named[body];
    if (known !== undefined) {
      return known;
    }
    const code = /^#x[0-9a-fA-F]+$/.test(body) ? parseInt(body.slice(2), 16) : /^#[0-9]+$/.test(body) ? parseInt(body.slice(1), 10) : undefined;
    if (code === undefined) {
      throw new Malformed(`an unknown entity \`${body}\``);
    }
    if (code > 0x10ffff || !CHAR.test(String.fromCodePoint(code))) {
      throw new Malformed("a character reference to a character XML does not allow");
    }
    return String.fromCodePoint(code);
  }

  /** An attribute's value, quoted, its references resolved and its white space normalized. */
  #value(): string {
    const quote = this.#text[this.#at];
    if (quote !== '"' && quote !== "'") {
      throw new Malformed("an attribute value is not quoted");
    }
    this.#at++;
    let out = "";
    for (;;) {
      const c = this.#text[this.#at];
      if (c === undefined) {
        throw new Malformed("an attribute value never closes");
      }
      this.#at++;
      if (c === quote) {
        return out;
      }
      if (c === "<") {
        throw new Malformed("`<` inside an attribute value");
      }
      out += c === "&" ? this.#reference() : /[\t\n\r]/.test(c) ? " " : c;
    }
  }

  /** One element at `<`, and everything in it. */
  #element(seen: Seen[], outer: Map<string, string>): void {
    this.#expect("<");
    const qname = this.#qname();
    const raw: [string, string][] = [];
    let empty = false;
    for (;;) {
      const spaced = this.#space();
      if (this.#starts("/>")) {
        this.#at += 2;
        empty = true;
        break;
      }
      if (this.#starts(">")) {
        this.#at++;
        break;
      }
      if (!spaced) {
        throw new Malformed("attributes not separated by white space");
      }
      const name = this.#qname();
      this.#space();
      this.#expect("=");
      this.#space();
      const value = this.#value();
      if (raw.some(([other]) => other === name)) {
        throw new Malformed(`the attribute \`${name}\` twice`);
      }
      raw.push([name, value]);
    }
    // Namespace declarations first: they are in scope for the element
    // that makes them and for its attributes.
    const bindings = new Map(outer);
    for (const [name, value] of raw) {
      if (name === "xmlns") {
        if (value === XML || value === "http://www.w3.org/2000/xmlns/") {
          throw new Malformed("a reserved namespace bound as the default");
        }
        bindings.set("", value);
      } else if (name.startsWith("xmlns:")) {
        const prefix = name.slice(6);
        if (prefix === "xmlns" || (prefix === "xml") !== (value === XML) || value === "") {
          throw new Malformed(`the prefix \`${prefix}\` bound wrongly`);
        }
        bindings.set(prefix, value);
      }
    }
    const resolve = (prefix: string): string => {
      const uri = bindings.get(prefix);
      if (uri === undefined) {
        throw new Malformed(`the prefix \`${prefix}\` is bound to no namespace`);
      }
      return uri;
    };
    const colon = qname.indexOf(":");
    const local = colon < 0 ? qname : qname.slice(colon + 1);
    const defaulted = bindings.get("");
    const namespace = colon < 0 ? (defaulted === "" ? undefined : defaulted) : resolve(qname.slice(0, colon));
    const attributes: string[] = [];
    const expanded = new Set<string>();
    for (const [name] of raw) {
      if (name === "xmlns" || name.startsWith("xmlns:")) {
        continue;
      }
      const at = name.indexOf(":");
      const attributeLocal = at < 0 ? name : name.slice(at + 1);
      const key = `${at < 0 ? "" : resolve(name.slice(0, at))} ${attributeLocal}`;
      if (expanded.has(key)) {
        throw new Malformed(`the attribute \`${attributeLocal}\` twice in one namespace`);
      }
      expanded.add(key);
      attributes.push(attributeLocal);
    }
    seen.push({ local, namespace, attributes });
    if (empty) {
      return;
    }
    this.#content(seen, bindings);
    this.#expect("</");
    if (this.#qname() !== qname) {
      throw new Malformed(`\`${qname}\` closed by another name`);
    }
    this.#space();
    this.#expect(">");
  }

  /** An element's content, up to its end tag. */
  #content(seen: Seen[], bindings: Map<string, string>): void {
    for (;;) {
      if (this.#at >= this.#text.length) {
        throw new Malformed("an element never closes");
      }
      if (this.#starts("</")) {
        return;
      }
      if (this.#starts("<!--")) {
        this.#comment();
      } else if (this.#starts("<![CDATA[")) {
        this.#at += 9;
        this.#until("]]>");
      } else if (this.#starts("<?")) {
        this.#instruction();
      } else if (this.#starts("<!")) {
        throw new Malformed("a declaration inside an element");
      } else if (this.#starts("<")) {
        this.#element(seen, bindings);
      } else if (this.#starts("&")) {
        this.#at++;
        this.#reference();
      } else {
        if (this.#starts("]]>")) {
          throw new Malformed("`]]>` in text");
        }
        this.#at++;
      }
    }
  }
}

const UTF8 = new TextDecoder("utf-8", { fatal: true });

/**
 * Whether `bytes` are a valid SVG icon, rejecting with the `Invalid`
 * where they are not. The rules, in the order they are checked:
 *
 * 1. The bytes are UTF-8. Otherwise `utf8`.
 * 2. The text is one well-formed XML document, with no document type
 *    declaration: a `<!DOCTYPE` is refused, whatever it declares.
 *    Otherwise `xml`.
 * 3. The document's outermost element is named `svg` and is in the
 *    namespace `http://www.w3.org/2000/svg`. Otherwise `root`.
 * 4. No element of the document, in whatever namespace, is named
 *    `script`, compared without regard to ASCII case; and no
 *    attribute of any element has a name that begins with `on`,
 *    compared without regard to ASCII case. Otherwise `script`.
 *
 * Nothing else is checked: not what the image draws, and not what it
 * refers to. Asynchronous only to be called as `png` is.
 */
export async function svg(bytes: Uint8Array): Promise<void> {
  // Rule 1.
  let text: string;
  try {
    text = UTF8.decode(bytes);
  } catch {
    throw new Invalid("utf8");
  }
  // Rule 2.
  let seen: Seen[];
  try {
    seen = new Reader(text).read();
  } catch (error) {
    if (error instanceof Malformed) {
      throw new Invalid("xml", error.message);
    }
    throw error;
  }
  // Rule 3.
  const root = seen[0];
  if (root === undefined || root.local !== "svg" || root.namespace !== SVG) {
    throw new Invalid("root");
  }
  // Rule 4.
  for (const element of seen) {
    if (/^script$/i.test(element.local)) {
      throw new Invalid("script");
    }
    if (element.attributes.some((name) => /^on/i.test(name))) {
      throw new Invalid("script");
    }
  }
}

// ---------------------------------------------------------------- PNG

/** The eight bytes every PNG image begins with. */
const SIGNATURE = Uint8Array.of(0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a);

/** The CRC-32 table PNG's chunks are checked by. */
const CRC = (() => {
  const table = new Uint32Array(256);
  for (let n = 0; n < 256; n++) {
    let c = n;
    for (let k = 0; k < 8; k++) {
      c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
    }
    table[n] = c >>> 0;
  }
  return table;
})();

function crc32(bytes: Uint8Array): number {
  let c = 0xffffffff;
  for (const byte of bytes) {
    c = (CRC[(c ^ byte) & 0xff] as number) ^ (c >>> 8);
  }
  return (c ^ 0xffffffff) >>> 0;
}

/** One chunk: its type, its data, and where the next begins. */
interface Chunk {
  readonly type: string;
  readonly data: Uint8Array;
  readonly next: number;
}

/** The chunk at `at`, its CRC checked; a chunk cut short or of a wrong CRC is `png`. */
function chunk(bytes: Uint8Array, at: number): Chunk {
  if (bytes.length < at + 12) {
    throw new Invalid("png", "unexpected end of data");
  }
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  const length = view.getUint32(at, false);
  if (length > 0x7fffffff || bytes.length < at + 12 + length) {
    throw new Invalid("png", "unexpected end of data");
  }
  const typed = bytes.subarray(at + 4, at + 8 + length);
  if (crc32(typed) !== view.getUint32(at + 8 + length, false)) {
    throw new Invalid("png", "CRC error");
  }
  const type = String.fromCharCode(...typed.subarray(0, 4));
  if (!/^[A-Za-z]{4}$/.test(type)) {
    throw new Invalid("png", "invalid chunk type");
  }
  return { type, data: typed.subarray(4), next: at + 12 + length };
}

/** The bit depths each colour type allows, and its samples per pixel. */
const COLOUR: Record<number, { depths: readonly number[]; samples: number }> = {
  0: { depths: [1, 2, 4, 8, 16], samples: 1 },
  2: { depths: [8, 16], samples: 3 },
  3: { depths: [1, 2, 4, 8], samples: 1 },
  4: { depths: [8, 16], samples: 2 },
  6: { depths: [8, 16], samples: 4 },
};

/** The seven Adam7 passes: where each starts and how far it steps, across and down. */
const ADAM7: readonly (readonly [number, number, number, number])[] = [
  [0, 0, 8, 8],
  [4, 0, 8, 8],
  [0, 4, 4, 8],
  [2, 0, 4, 4],
  [0, 2, 2, 4],
  [1, 0, 2, 2],
  [0, 1, 1, 2],
];

/** The data `bytes`, zlib, inflated; a stream that does not inflate is `png`. */
async function inflate(bytes: Uint8Array): Promise<Uint8Array> {
  try {
    const stream = new Blob([bytes as Uint8Array<ArrayBuffer>]).stream().pipeThrough(new DecompressionStream("deflate"));
    return new Uint8Array(await new Response(stream).arrayBuffer());
  } catch (error) {
    throw new Invalid("png", `the image data does not inflate: ${error instanceof Error ? error.message : String(error)}`);
  }
}

/**
 * Whether `bytes` are a valid PNG icon of `side` pixels by `side`,
 * rejecting with the `Invalid` where they are not. The rules, in the
 * order they are checked:
 *
 * 1. The bytes begin as a PNG image does: its signature, and a first
 *    chunk that is its header. Otherwise `png`.
 * 2. The header's width and height are each exactly `side`.
 *    Otherwise `size`. This is read before any pixel is, so no image
 *    larger than the icon is ever decoded.
 * 3. The image decodes: every chunk up to the end of the image's
 *    first frame is well-formed, its checksum is right, and the
 *    image's data inflates to exactly the pixels the header states.
 *    Otherwise `png`.
 *
 * Nothing else is checked: not what the image shows, not its colour
 * type or bit depth, and not what follows its first frame.
 */
export async function png(bytes: Uint8Array, side: number): Promise<void> {
  // Rule 1.
  if (bytes.length < SIGNATURE.length || SIGNATURE.some((byte, index) => bytes[index] !== byte)) {
    throw new Invalid("png", "invalid PNG signature");
  }
  const header = chunk(bytes, SIGNATURE.length);
  if (header.type !== "IHDR" || header.data.length !== 13) {
    throw new Invalid("png", "the first chunk is not a header");
  }
  const view = new DataView(header.data.buffer, header.data.byteOffset, header.data.byteLength);
  const width = view.getUint32(0, false);
  const height = view.getUint32(4, false);
  const depth = header.data[8] as number;
  const colour = header.data[9] as number;
  const interlaced = header.data[12] as number;
  const kind = COLOUR[colour];
  if (width === 0 || height === 0 || width > 0x7fffffff || height > 0x7fffffff) {
    throw new Invalid("png", "invalid image dimensions");
  }
  if (kind === undefined || !kind.depths.includes(depth)) {
    throw new Invalid("png", "invalid colour type or bit depth");
  }
  if (header.data[10] !== 0 || header.data[11] !== 0 || interlaced > 1) {
    throw new Invalid("png", "invalid compression, filter or interlace method");
  }
  // Every chunk up to the first frame's data, as the header is read.
  let at = header.next;
  let palette = false;
  let current = chunk(bytes, at);
  while (current.type !== "IDAT") {
    if (current.type === "IEND") {
      throw new Invalid("png", "no image data");
    }
    if (current.type === "PLTE") {
      palette = true;
    }
    at = current.next;
    current = chunk(bytes, at);
  }
  if (colour === 3 && !palette) {
    throw new Invalid("png", "an indexed image with no palette");
  }
  // Rule 2.
  if (width !== side || height !== side) {
    throw new Invalid("size", undefined, { width, height });
  }
  // Rule 3: the first frame's data is every IDAT in one run.
  const pieces: Uint8Array[] = [];
  while (current.type === "IDAT") {
    pieces.push(current.data);
    if (current.next >= bytes.length) {
      break;
    }
    current = chunk(bytes, current.next);
  }
  const compressed = new Uint8Array(pieces.reduce((length, piece) => length + piece.length, 0));
  let offset = 0;
  for (const piece of pieces) {
    compressed.set(piece, offset);
    offset += piece.length;
  }
  const pixels = await inflate(compressed);
  // The rows the header states: one filter byte, then the row's bytes.
  const bits = depth * kind.samples;
  const rows: number[] = [];
  const passes = interlaced === 1 ? ADAM7 : [[0, 0, 1, 1] as const];
  for (const [x, y, dx, dy] of passes) {
    const across = Math.ceil((width - x) / dx);
    const down = Math.ceil((height - y) / dy);
    if (across <= 0 || down <= 0) {
      continue;
    }
    for (let row = 0; row < down; row++) {
      rows.push(1 + Math.ceil((across * bits) / 8));
    }
  }
  const expected = rows.reduce((total, row) => total + row, 0);
  if (pixels.length !== expected) {
    throw new Invalid("png", `the image data is ${pixels.length} bytes, not the ${expected} the header states`);
  }
  let row = 0;
  for (const length of rows) {
    if ((pixels[row] as number) > 4) {
      throw new Invalid("png", "an unknown filter method");
    }
    row += length;
  }
}

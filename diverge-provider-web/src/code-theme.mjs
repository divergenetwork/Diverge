// The colours of code blocks: the site's own palette, as a Shiki theme.
// Shiki writes them into the HTML at build time, so they cost no script.
//
// Every colour is one of the site's (Layout.astro), and every one reads
// at 7:1 or better on the block's raised ground, #22091d:
//
//   ink #fbeacd         everything not named below
//   pink #ffb2ff        keywords, attributes, macros, lifetimes
//   pale pink #febef4   strings, numbers, characters
//   muted #ccbba7       comments, in italic
//   type names          ink, in the code font's semibold
//
// The scopes are the ones Shiki's Rust grammar gives (checked token by
// token); the rest of the site's code is plain text, which takes ink.
const ink = "#fbeacd";
const pink = "#ffb2ff";
const palePink = "#febef4";
const muted = "#ccbba7";

export const codeTheme = {
  name: "diverge",
  type: "dark",
  colors: {
    "editor.background": "#22091d",
    "editor.foreground": ink,
  },
  tokenColors: [
    { settings: { foreground: ink } },
    {
      scope: ["comment", "punctuation.definition.comment"],
      settings: { foreground: muted, fontStyle: "italic" },
    },
    {
      scope: ["keyword", "storage", "variable.language"],
      settings: { foreground: pink },
    },
    // `::`, `->`, `=`, `&` and the like are keyword.operator: punctuation, so ink.
    { scope: ["keyword.operator"], settings: { foreground: ink } },
    {
      scope: ["string", "constant.numeric", "constant.character"],
      settings: { foreground: palePink },
    },
    {
      scope: ["entity.name.type", "constant.other.caps"],
      settings: { fontStyle: "bold" },
    },
    // Built-in number types (u8, usize) stay plain.
    { scope: ["entity.name.type.numeric"], settings: { fontStyle: "" } },
    {
      scope: [
        "meta.attribute",
        "meta.attribute entity.name.type",
        "entity.name.function.macro",
        "entity.name.type.lifetime",
        "punctuation.definition.lifetime",
      ],
      settings: { foreground: pink, fontStyle: "" },
    },
  ],
};

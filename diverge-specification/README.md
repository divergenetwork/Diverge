# Diverge Provider Protocol specification

The specification of the Diverge Provider Protocol, as Markdown.

## Layout

- Each version is a folder: `1.0.0/`, `1.0.1/`.
- Each section is a folder holding exactly one file, `README.md`, which is the section, and one folder for each section beneath it.
- A section's folder is named `NN_<title>`. `NN` is its place among its siblings, two digits from `01`, so that folders sort in reading order.

## Quoted files

A page that shows a file of the repository names it in its frontmatter, under `files:`, and places it in its body with `{{ name }}`:

````markdown
---
summary: '…'
files:
  credit: diverge-sdk-rs/src/wire/credit.rs
---

```rust
{{ credit }}
```
````

## Resolving a file

Each version's `README.md` states, in its frontmatter, the `repository` and the `commit`. A file named under `files:` is that path at that commit, in git's form `<commit>:<path>`:

```sh
git show <commit>:<path>
```

or the path in a checkout of `<commit>`. A released version's `commit` is a full SHA. While a version is being written, its `commit` may name a branch.

# Anti-slop installation provenance

Installed on 2026-10-13 from the local `install-anti-slop` skill's
`assets/anti-slop/` directory, using its `scripts/install.mjs` installer.

- Source repository: **unknown**; the supplied bundle does not identify it.
- Source commit: **unknown**; no upstream revision is claimed.
- Source bundle: `C:/Users/Administrator/.codex/skills/install-anti-slop/assets/anti-slop/`.
- Installed generic entry point: `tools/oxlint/anti-slop/index.ts`.
- Installed optional Effect entry point: `tools/oxlint/anti-slop/effect/index.ts`.
  It is not enabled because this project has no direct Effect dependency.
- Runtime dependencies: `oxlint` and `@oxlint/plugins`, both pinned to `1.87.0`.
- Intentional rule deviations: **none**. All 38 supplied files are copied unchanged.
  This record and `SNAPSHOT.sha256` are local additions. The parent
  `tools/oxlint/package.json` declares the plugin's ES module scope without
  changing the application's CommonJS-compatible scripts.

## Recoverable pristine snapshot

`SNAPSHOT.sha256` records the relative paths and SHA-256 of all 38 original files.
The repository's first commit adding `tools/oxlint/anti-slop/index.ts` retains the
complete pristine bundle. Find that immutable commit with:

```sh
git log --reverse --diff-filter=A --format=%H -- tools/oxlint/anti-slop/index.ts
```

Recover the original bytes from that commit, not from the currently edited tree.
`.gitattributes` disables text conversion for this directory so Git preserves
the copied bytes. The manifest identifies files; the installation commit stores
the recoverable source. Future updates must compare against that snapshot and
preserve local changes instead of replacing the vendor tree blindly.

The nested `vendor/eslint-stylistic/LICENSE` and `UPSTREAM.md` are preserved.
Their upstream commit identifies only the bundled Stylistic adaptation, not the
entire Anti-slop bundle. The supplied bundle contains no rule test suite.

# Changelog

## Unreleased

- Add standalone draw.io operations guidance: upstream XML references, exact
  shape lookup, Desktop/WSL discovery, source-retaining export, local file opening,
  scoped routing and troubleshooting.
- Add read-only Desktop discovery and explicit `--desktop` support, with tests.
- Make official drawio skill independence and conflicting-default handling
  explicit; do not adopt source deletion, blanket repair or automatic re-layout.

## 0.1.0

- Add reusable diagram orchestration, environment, architecture, and validation
  skills with a strict consumer/plugin boundary.
- Add opt-in MCP examples, read-only prerequisite diagnostics, structural and
  incremental-preservation checks, and foundation tests.
- Package Copilot/Claude and Cursor manifests; host integration remains subject
  to the smoke tests documented in the README.

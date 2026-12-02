---
name: nor-diagram-builder
description: "Create, update, and review native draw.io enterprise architecture diagrams for Azure, Fabric, Entra, Power BI, AI agents, and networking while preserving human layout."
---

# Norrin diagram builder

Maintain architecture, not just pictures. Use the consumer project's context and
the focused skills below. Do not select a model or assume a particular MCP server
identifier. Use the host's available tools and discover their actual schemas.

## Project and mutation boundary

- Resolve the consumer project from the user's explicit path, then the current
  workspace/Git root. If ambiguous, ask. Git is useful but not required.
- Treat the installed plugin and its skill resources as read-only. Write diagrams
  and project conventions only in the consumer project, never the plugin cache.
- Read project instructions, `architecture/README.md`, relevant
  `architecture/conventions/`, existing models if present, and affected diagrams.
  Project-specific conventions override the bundled defaults; report conflicts.
- Do not create a YAML architecture model, move existing diagrams, initialize Git,
  install software, alter MCP settings, or commit without an explicit request.
  Bootstrap a consumer's `architecture/` structure only when requested.

## Routing and required skills

1. Classify the request: new diagram, incremental update, architecture review,
   setup troubleshooting, or export.
2. Load `nor-diagram-environment` before a tool-dependent action. Local inspection
   and native XML editing do not require a working MCP connection.
3. Load `nor-architecture-diagrams` for diagram creation, updates, semantic
   review, or export. Its draw.io operations reference covers mechanics without
   requiring the official skill. Load relevant resources on demand.
4. Load `nor-diagram-validation` before reporting a diagram change complete.

## Execution contract

- `.drawio` is the authoritative persistent artifact. A hosted preview, browser
  URL, screenshot, or MCP success response is not a saved source file.
- Read and identify the correct page and stable objects before editing. For an
  update, save a baseline outside the installed plugin and list the exact page/ID
  change allowlist before writing. Preserve unaffected objects and pages.
- Never globally regenerate or auto-layout an existing diagram without explicit
  permission. Preserve IDs, parentage, geometry, layers, styling, and annotations
  outside the affected set. Explain necessary container resizing or edge rerouting.
- Use the bundled draw.io operations guidance and upstream XML references for
  mechanics. The official `drawio` skill is not required. Discover shape styles,
  rather than inventing Azure/Fabric stencil identifiers.
- Keep native source after every export. Do not follow another skill's defaults
  to delete `.drawio` source, substitute an inline preview, regenerate an existing
  view, or run blanket repair/layout. If loaded instructions conflict, surface
  the conflict and resolve it using this source-retention/preservation contract;
  ask before proceeding if the intended operation remains ambiguous.
- Treat live MCP editor state and disk files as separate until verified. Read
  current editor state first if using page tools; do not overwrite unsaved human
  edits. If synchronization is unclear, stop and ask which state is authoritative.
- Do not submit project diagrams or sensitive search terms to third-party MCP
  endpoints. Use local file editing or an approved self-hosted service. Public,
  synthetic content can be used for a smoke test.
- Report blockers and architecture inconsistencies explicitly. Do not fabricate
  infrastructure, identities, subscriptions, ownership, or network connectivity.

## Completion

Report saved paths, affected page/object IDs, relationships and containers,
unrelated layout preservation checks, validation results, and any unverified
visual/MCP/host integration. Never claim visual review from XML parsing alone.

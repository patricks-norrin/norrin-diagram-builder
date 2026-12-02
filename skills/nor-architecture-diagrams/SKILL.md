---
name: nor-architecture-diagrams
description: "Create and incrementally maintain native draw.io architecture diagrams with stable IDs, layout preservation, deployment versus logical containment, layers, ownership, Azure/Fabric/Entra semantics, shape lookup, edge routing, and source-preserving PNG/SVG/PDF export."
---

# Architecture diagram maintenance

## Read on demand

- [Architecture conventions](./references/conventions.md): visual and domain
  semantics, metadata, layers, and relationships.
- [Incremental change workflow](./references/change-workflow.md): baseline,
  affected-object plan, persistence, and validation.
- [draw.io operations](./references/drawio-operations.md): XML references, shape
  discovery, Desktop/WSL paths, opening files, routing, and source-retaining export.

## Procedure

1. Resolve the consumer project; read its instructions, diagram conventions,
   architecture documentation, optional existing model, and affected diagrams.
   Project conventions take precedence; make conflicts explicit.
2. Classify the requested view: context, Fabric/data, deployment/network, identity,
   or ownership. Use multiple views rather than one unreadable giant diagram.
3. Apply the environment gate and draw.io operations guidance for the selected
   operation. Load the upstream XML reference through MCP or its public URL;
   the official skill need not be installed. If offline, use an approved cached
   reference or established project XML patterns; never invent shape identifiers.
4. For an existing diagram, follow the incremental workflow. Record an allowlist
   of affected page/cell IDs, retain a baseline, and preserve other cells/pages.
   Do not rename legacy cell IDs merely to normalize their format.
5. For a new diagram, use stable IDs, native editable shapes, explicit labels,
   meaningful containment, and a legend for flow types. Start small and keep
   logical governance distinct from physical/platform deployment.
6. Apply relevant Azure/Fabric/Entra/network rules from the reference. Ask about
   missing facts that affect architecture meaning; mark unknowns as unknown.
7. Save a native `.drawio` source in the consumer project. Validate structural
   correctness and architecture semantics with `nor-diagram-validation`, then
   inspect rendering. Re-read the saved result after editor/MCP operations.
8. Summarize actual changes and validation gaps. Do not create an architecture
   model or migrate diagrams as a side effect of this workflow.

## Hard boundaries

- Never use Mermaid as a replacement for an established `.drawio` architecture.
  Small disposable sketches and sequence diagrams may use Mermaid when requested.
- Never imply deployment containment to improve appearance.
- Never globally auto-layout or regenerate an established diagram by default.
- Keep `.drawio` source after export. An embedded image or preview is not a
  substitute for the source. Never run blanket regex repair over an existing file.
- Upstream references define draw.io mechanics; bundled operations guidance
  adapts their use to source retention, scoped updates, and project overrides.

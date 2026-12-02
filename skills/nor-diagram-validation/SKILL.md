---
name: nor-diagram-validation
description: "Validate saved native draw.io XML, unique cell/page IDs, parents, relationship endpoints, geometry, and incremental-edit preservation against a baseline. Use before completing diagram changes; includes manual semantic and visual review gates."
---

# Diagram validation

## Structural and preservation checks

Run the bundled standard-library checker directly from this skill's installed
path. It reads files only and supports raw `mxGraphModel`, uncompressed `mxfile`,
and standard draw.io compressed pages.

```bash
python3 "<skill-directory>/scripts/validate_drawio.py" \
  "/consumer/architecture/diagrams/fabric.drawio"
python3 "<skill-directory>/scripts/validate_drawio.py" \
  "/consumer/architecture/diagrams/fabric.drawio" \
  --baseline "/session/before.drawio" \
  --allow-change "fabric-page:fabric.analytics.workspace"
```

`--allow-change PAGE_ID:CELL_ID` is repeatable and permits modification/removal
of exactly that existing cell on that page. For a bare `mxGraphModel` the page ID
is `model`. Split is at the first colon; use native page IDs without colons.
New cells are structurally validated and listed for review. New/deleted pages
are rejected with a baseline: use a separately reviewed creation workflow for
intentional page changes. Page attributes (including names), model/root
attributes, and existing cell order are also protected.

The checker emits JSON (`status`, `errors`, `changes`) and exits nonzero for
errors. It ignores XML indentation and attribute order when comparing cells,
but preserves geometry, styles, values, metadata, wrappers, and child order.
It is not a renderer or a full draw.io schema/architecture validator.

## Required manual checks

1. Verify artifact types, physical/platform parentage, domain/owner associations,
   relationship meaning and direction against known architecture and project
   conventions. Optional missing metadata is not automatically an error.
2. Inspect all additions/removals/allowlisted changes; a permissive allowlist
   does not establish that the architecture is correct.
3. Open/render the saved result in draw.io. Inspect clipping, overlap, edge
   crossings, container coverage, layer visibility and legend consistency.
4. Re-read/revalidate any source saved after browser/MCP routing or editing.
5. Review the diff, report inconsistencies and name any unverified gates.

Do not call XML parsing "visual validation" or infer a successful live MCP
connection from a static prerequisite check.

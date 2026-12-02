# Incremental change workflow

1. Read the diagram from disk and identify all pages, layers, object IDs and
   wrappers. If an editor is active, read its live state and resolve unsaved
   changes before choosing a baseline. Do not assume disk and editor agree.
2. Store a baseline outside the installed plugin, in a session artifact directory
   or an approved consumer scratch path. Do not overwrite an existing baseline.
3. List the change scope by page ID and cell ID: additions, modified/removed
   objects, edges, metadata and affected containers. Reused model `archId` values
   are not a reason to recreate view cells. Adding a child may require explicitly
   approving its container's size change.
4. Preserve unrelated XML. Uncompressed `mxfile` with one `mxGraphModel` per page
   is preferable for new Git-friendly diagrams. Do not convert a whole existing
   compressed/multi-page file just to add one object unless necessary and agreed.
5. Edit the existing objects, not a newly generated approximation. Search by IDs;
   labels only help disambiguate. Use correct relative child geometry.
6. For native XML tooling, read the current upstream reference. For MCP/editor
   page APIs, inspect schemas and page identifiers. Never assume a preview or
   set-page call updates the project's disk file.
7. Save the result to the agreed consumer path. Re-read that file. If a browser
   changes routing/layout, export/save the changed XML and validate that output,
   not the pre-render input. Do not report the routed preview as persisted.
8. Run structural validation and compare against the baseline. Allow only the
   exact changed/removed existing IDs; additions are structurally checked and
   must still be reviewed in the change summary. New/deleted pages need explicit
   review. The checker is not a semantic architecture engine.
9. Review containment, types, ownership/domain associations, identity and network
   meaning against documentation and any existing model.
10. Render/open the saved file. Inspect overlaps, clipping, labels, connectors,
    layers and boundaries. If rendering is unavailable, state that visual review
    remains unverified rather than claiming success.
11. Review Git diff if available; do not initialize Git or commit automatically.
    Remove only task-owned scratch copies when no longer needed.

## Acceptance scenario

On a copy of an established Fabric view, add an Eventhouse to an existing
Analytics Workspace; connect Eventstream to Eventhouse and the Semantic Model
to Eventhouse with the project's declared direction/verbs. Allow only the new
objects plus explicitly affected container/edges. Verify old IDs, unrelated
geometry, layers, annotations, and all other pages remain unchanged.

A separate test changes a Workspace's domain/owner metadata or logical region.
Its physical containment must not change solely because governance changed.

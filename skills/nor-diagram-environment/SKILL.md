---
name: nor-diagram-environment
description: "Check prerequisites for draw.io architecture work: MCP configuration, local Node/npx, hosted versus stdio tools, WSL paths, browser access, and optional Desktop exports. Use before tool-dependent diagram creation, editing, export, or setup troubleshooting."
---

# Diagram environment gate

## Procedure

1. Resolve the consumer project and requested operation. Choose one mode:
   - `files`: native XML inspection/editing; Python 3.10+ for bundled checks.
   - `stdio`: local `@drawio/mcp`; Node >=18, matching npx/runtime PATH, MCP
     client permission/trust, package availability, and a usable browser/editor.
   - `http`: approved hosted/self-hosted MCP App endpoint; MCP client support,
     permission/trust and network access. Local Node/npx are not required.
2. Run the bundled read-only checker directly from this skill's installed path:

   ```bash
   python3 "<skill-directory>/scripts/check_environment.py" \
     --project "/absolute/consumer/project" --mode files
   python3 "<skill-directory>/scripts/check_environment.py" \
     --project "/absolute/consumer/project" --mode stdio \
     --config "/absolute/consumer/project/.vscode/mcp.json" --server drawio
   ```

   Use `--mode http` for an HTTP server and `--export` when Desktop export is
   required. Add `--desktop "/path/with spaces/draw.io.exe"` for a custom Desktop
   executable. The checker looks on PATH and in common platform locations; it
   does not scan every drive/user, query the registry, or launch Desktop. Review
   custom installations before concluding Desktop is absent.
   It does not install packages, start servers, probe endpoints, write
   settings, or certify an MCP connection. Config inputs must be strict JSON;
   JSONC must first be reviewed/converted to a temporary JSON copy.
3. Resolve every `BLOCKER` before the corresponding action. `ACKNOWLEDGMENT`
   requires a manual check; it is not proof of readiness. A local file workflow
   can continue when MCP is unavailable if that fulfills the request; disclose
   the mode change rather than pretending MCP succeeded.
4. Discover available tools and inspect their actual schemas. Server names and
   capabilities vary by host/version:
   - Tool Server: `get_drawio_reference`, `search_shapes`, `open_drawio_xml`,
     optional page read/write tools if actually advertised.
   - App Server: `get_drawio_reference`, `search_shapes`, `create_diagram`.
   Do not assume one server's page/persistence functions exist on another.
5. Verify the selected connection with `get_drawio_reference` (XML). A listed
   configuration or executable is not a live handshake. Fetch public shape
   terms only; inspect any icon-service network dependency.
6. For a creation smoke test, use synthetic boxes only. Save a native `.drawio`
   file, validate it, open it in a real editor, and verify any routed/edited result
   is saved back to disk. Do not send customer architecture to a hosted endpoint.

## Operational boundaries

- Select one equivalent draw.io MCP implementation; report overlapping servers
  instead of enabling a second one automatically.
- Node >=18 is the upstream package minimum, not a recommendation to install an
  end-of-life runtime. Prefer a supported LTS version and review/pin releases.
- `npx -y @drawio/mcp` can download and execute npm code. Obtain approval first;
  package registry access/proxies/caches may matter. The checker only runs version
  commands and does not invoke this package.
- In WSL/SSH/containers, resolve executables and PATH in the MCP host environment.
  An absolute `npx` path can still need `node` on PATH. Browser opening may target
  the remote host rather than the user's desktop.
- draw.io Desktop is optional for native XML and MCP previews. Desktop plus an
  available display/headless rendering setup is required for local CLI PNG/SVG/PDF
  export. Verify this separately; do not disable OS sandboxing as a shortcut.
- Use `--embed-diagram` for exports when supported. Exports remain derived files.
- The official draw.io skill is not a dependency. Use the architecture skill's
  draw.io operations reference for Desktop discovery, export, and direct access
  to upstream XML references. Keep exported images and their native source.

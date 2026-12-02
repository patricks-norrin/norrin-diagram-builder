# draw.io operations for maintained architecture

This is the source-preserving workflow for this package, not the upstream
`drawio` skill's generation pipeline. That skill can be disabled or absent.
The technical interfaces below come from the
[official draw.io project](https://github.com/jgraph/drawio-mcp); CLI support
depends on the installed Desktop version. Check its help and test synthetic
content before relying on newer flags.

## XML and reference loading

For authoring, obtain `get_drawio_reference` with XML format from the selected
approved MCP. Without MCP, read the public
[XML essentials](https://raw.githubusercontent.com/jgraph/drawio-mcp/main/shared/xml-essentials.md).
For architecture layers, metadata, tags or dark-mode behavior, also read the
[full XML reference](https://raw.githubusercontent.com/jgraph/drawio-mcp/main/shared/xml-reference.md).
Only reference URLs are sent in these fetches, not the consumer diagram.
References track upstream `main`; record a revision if reproducibility matters.
If fetching fails, disclose it and use an approved cached reference or existing
project patterns. Do not auto-enable another skill/server as a fallback.

Practical checks:

- Native documents contain a graph model, directly or within `mxfile` pages.
  Graph root cell `0` has no parent; layer cells are its children. The usual
  default layer ID is `1`, but existing diagrams may use other layer IDs.
- Nodes need unique IDs, vertex geometry and a valid parent. A child of a
  container uses coordinates relative to that container, not the page.
- Each edge needs geometry, normally relative, plus valid endpoints or deliberate
  free-end geometry. Prefer an appropriate shared ancestor as the edge parent;
  routing coordinates must be interpreted in that parent's coordinate space.
- Escape XML attribute values, including HTML labels. Use an XML-aware editor
  or serializer; never blanket-repair a curated document with regex substitutions.
- Preserve wrappers, metadata, page IDs and layout outside the allowlist. Do not
  normalize an existing valid document to a generation template.
- On parse failure, report the error and make only an understood, scoped fix.
  Revalidate against the baseline. Parsing cannot prove rendering is correct.

## Shapes without guessed stencil names

Prefer the selected MCP's `search_shapes`. Search generic public service/type
names, not customer resource names, internal hosts, or confidential architecture.
Use returned styles and intrinsic dimensions; do not guess `mxgraph.*` identifiers.
Some styles reference external images: verify rendering and approved egress.

If MCP is unavailable, the public
[shape index](https://raw.githubusercontent.com/jgraph/drawio-mcp/main/shape-search/search-index.json)
can be downloaded to a task-owned cache using the host's approved fetch tool.
Search its titles/tags for the required library and service, then use the exact
returned style. Inspect only relevant records, not the entire index in chat.
Downloading the index does not submit search terms. Do not silently fall back to
an external icon API; request approval for any external search. No network request
is needed when an approved cached index or existing verified project shape exists.

If no appropriate icon is found, say so and use a clearly labeled generic native
shape if acceptable; never mislabel a similar-looking service icon.

## Locate Desktop before rendering/export

Desktop is not required for native XML, reference fetching, or MCP tools.
The environment checker locates candidates without launching them:

```bash
python3 "<environment-skill>/scripts/check_environment.py" \
  --project "/consumer/project" --mode files --export \
  --desktop "/absolute/path/to/Desktop/executable"
```

Omit `--desktop` for PATH/common-location discovery. A found executable is not a
successful render. Test it separately in the actual user/display environment.

| Environment | Discovery and custom-install fallback |
|---|---|
| Linux | Check `drawio` on PATH and the distribution's installation/launcher details. A sandboxed package may need its own launcher; do not install another copy automatically. |
| macOS | Check PATH, then system/user Applications for `draw.io.app/Contents/MacOS/draw.io`. Use the executable inside the app bundle, not a copied binary. For custom locations, inspect Finder/Spotlight and pass its path. |
| Windows | Check `draw.io.exe` on PATH, Program Files, and Local AppData's Programs directory. If absent, inspect the app shortcut or uninstall registry entry for its actual install location, including other drives; pass the full executable path. |
| WSL | Prefer a suitable Linux executable if available. Otherwise check the Windows installation, starting with `/mnt/c/Program Files/draw.io/draw.io.exe`. Per-user/custom-drive locations need an explicit Linux-mounted path. Convert input/output file arguments to Windows paths with `wslpath -w`. |

Quote executable and file paths separately, especially with spaces. In PowerShell,
use its call operator for a quoted executable path. Do not execute discovered
registry text as a command. Do not scan unrelated users' directories.

In SSH/containers, a display or opener may belong to a different machine. Report
this rather than treating a failed open as a successful visual review.

## Export while retaining source

Validate the saved source first. Select a distinct destination and never replace
or delete the `.drawio` source. Use `name.drawio.png`, `name.drawio.svg`, or
`name.drawio.pdf` to identify exports containing editable XML where supported.
Embedding is useful but does not replace the Git-maintained native file.

For a verified Desktop executable on a native shell, typical commands are:

```bash
drawio --export --format png --embed-diagram --border 10 \
  --output "/consumer/exports/platform.drawio.png" \
  "/consumer/architecture/diagrams/platform.drawio"
```

Use `svg` or `pdf` as needed. Check support for transparent PNG, scale/dimensions,
PDF all-pages and page selection in the installed executable's help; explicitly
verify which page(s) were exported. Never overwrite an existing export without
checking the task's scope.

When invoking Windows Desktop from WSL, convert both file paths. For example:

```bash
"/mnt/c/Program Files/draw.io/draw.io.exe" --export --format png \
  --embed-diagram \
  --output "$(wslpath -w /consumer/exports/platform.drawio.png)" \
  "$(wslpath -w /consumer/architecture/diagrams/platform.drawio)"
```

Before export, retain a baseline of the source. Check command status, nonempty
output and image/page rendering; compare the source to the baseline afterwards.
Test reopening an embedded export in draw.io when editability is required.
Treat errors as errors, even if an old output file still exists. Do not claim a
successful fresh export solely from the presence of that file.

## Routing versus layout

Where supported, Desktop `--layout libavoid` recomputes orthogonal connectors
without intentionally moving vertices. MCP may expose `routing: "libavoid"`.
Inspect the actual tool schema/version. Neither interface guarantees that only
the requested edges change.

Run routing on a scratch copy first, not the authoritative source. Compare it
against the baseline with only approved edge IDs allowlisted; vertices must not
move and unrelated edges/pages must not change. If the router rewrites more than
the allowed scope, reject the result or transfer only the approved edge edits
using XML-aware tools. Persist and validate the final native result.

ELK/flow/tree/organic layout moves nodes. Use it only for requested new layouts
or explicitly approved re-layouts; never as a repair for an established view.
Do not combine full layout and an extra routing pass by default.

## Open and inspect the saved result

Prefer an installed draw.io integration in the user's editor when available.
Opening a file in a plain text editor is not a diagram rendering check.
Otherwise use the platform's associated-file opener: `xdg-open` on Linux,
`open` on macOS, or the Windows shell. In WSL, convert a local file path with
`wslpath -w` before passing it to the Windows opener; quote paths and arguments.

Browser URLs are optional, subject to project/network policy and URL-length
limits. Do not substitute them for source files or send project diagrams to a
third-party rendering service. Prefer opening a local source file; a browser
that displays a separate copy must explicitly save it back before completion.

## Troubleshooting boundaries

- Missing Desktop blocks only Desktop operations; use native XML for file work.
- Unsupported CLI flags require a supported version or a disclosed alternative,
  not an invented success result.
- GPU initialization errors may warrant the documented `--disable-gpu` option
  after confirming the error. Never bypass Electron/OS sandboxing.
- Blank output requires XML, page/layer visibility and rendering checks. Do not
  regenerate all nodes or blindly run repair scripts.
- Mermaid conversion/layout is not part of incremental architecture maintenance.
  If a user explicitly wants a disposable Mermaid sketch, keep it separate.
  Test conversion to native XML before embedded image export; direct conversion
  behavior varies by Desktop version.

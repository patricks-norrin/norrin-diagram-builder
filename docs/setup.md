# Setup and host verification

## 1. Choose a consumer project and distribution

Keep the plugin separate from the consumer. Start the agent in the consumer's
working directory or pass an explicit consumer path. Do not install dependencies
or write diagram output into the plugin cache.

- **Copilot CLI:** `copilot --plugin-dir /absolute/plugin/path` for development,
  or add the published repository marketplace and install
  `norrin-diagram-builder@norrin-diagram-plugins`.
- **VS Code:** use supported plugin installation or the README's workspace-copy
  fallback. Agent plugins may require `chat.plugins.enabled` in the host version.
- **Claude Code:** `claude --plugin-dir /absolute/plugin/path` for development.
  Published installation uses `/plugin marketplace add <repository-url>` then
  `/plugin install norrin-diagram-builder@norrin-diagram-plugins`.
- **Cursor:** the `.cursor-plugin/` package is a distribution candidate. Review
  the target version's local-plugin/marketplace instructions. Skills can instead
  be copied to `.agents/skills/` where supported. Do not assume Copilot's
  `.agent.md` persona is discovered by Cursor; invoke skills directly if needed.

Do not duplicate the agent or skills in workspace and plugin scopes. Claude and
Cursor integration must be verified in those actual clients; matching manifests
alone establish no runtime compatibility.

## 2. Choose exactly one MCP approach

### A. Local Tool Server (recommended starting point)

Use Node >=18 (prefer supported LTS) and matching npm/npx in the environment where
the MCP client runs. The examples pin `@drawio/mcp@1.10.0`, the upstream version
reviewed for this foundation. Review a release and update examples/tests together
when upgrading; do not assume future versions expose the same tools.

`npx -y` can download and execute third-party code. Review the package and obtain
approval before starting it. Registry/proxy access may be required.

| Host | Destination/schema | Example |
|---|---|---|
| VS Code | `.vscode/mcp.json`, `servers` | [stdio](../examples/mcp/vscode-stdio.json) |
| Copilot CLI / Claude Code | `.mcp.json`, `mcpServers` (verify host project-config support) | [stdio](../examples/mcp/copilot-stdio.json) |
| Cursor | `.cursor/mcp.json`, `mcpServers` | [stdio](../examples/mcp/cursor-stdio.json) |

For Claude Code, omit Copilot's `tools` property if unsupported; the Cursor
stdio example has the minimal shared command/args shape.
Copilot CLI can also register servers through its `/mcp` configuration flow.
Do not blindly overwrite existing configs: merge only the chosen server.
The static checker accepts strict JSON, not VS Code JSONC/comments.

An absolute npx path is not enough if its shebang cannot find Node. In WSL/remote
environments, check the MCP runtime's PATH rather than the Windows terminal's.
For example, configure an environment-specific Linux `npx` path **and** put its
Node directory on the server PATH. Do not commit machine-specific paths here.
Placeholder expansion differs by host (`${env:PATH}` in VS Code versus
host-specific equivalents elsewhere); inspect resolved values in that host.
The checker supports `${env:PATH}` and `${PATH}` in `env` without shell evaluation.

Browser launch from WSL/SSH/containers may need a host opener. Verify that the
intended user can reach the editor. Do not expose a debug port on all interfaces.
The local server generally opens content through a browser URL; this is not a
save into the consumer's repository.

### B. HTTP App Server (self-hosted or public synthetic testing only)

Examples intentionally use `http://127.0.0.1:3000/mcp`: an **example address**, not
a running service. Deploy an approved App Server and set the actual endpoint.
Port/bind/transport settings depend on deployment; no service is auto-started.

- [VS Code HTTP](../examples/mcp/vscode-http.json)
- [Copilot HTTP](../examples/mcp/copilot-http.json)
- [Cursor HTTP](../examples/mcp/cursor-http.json)

The official public endpoint is `https://mcp.draw.io/mcp`. Requests there send
diagram content to a third party. Do not use project/sensitive diagrams there;
use local files or an approved self-hosted endpoint. Public, invented diagrams
can be used for a smoke test. Never add a hosted endpoint automatically.

An HTTP server does not require local Node/npx. Inline rendering requires
MCP Apps support; a terminal host may show a link instead. Network policy,
trust/authentication and actual tool discovery are separate prerequisites.

### C. Local files only

MCP is optional for native XML inspection and editing. Explicitly select file
mode and report that MCP rendering was not exercised. Use the existing project's
XML patterns and official references where available. Do not invent icon styles.

## 3. Generic draw.io capability

The official `drawio` skill/plugin is not required and may remain disabled.
Use our [draw.io operations reference](../skills/nor-architecture-diagrams/references/drawio-operations.md)
with the selected MCP's XML reference, or direct public upstream reference URLs.
The bundled guidance covers source-preserving export, Desktop discovery and
file opening, shape discovery, and scoped routing without that skill.

If another diagram skill is enabled, inspect its defaults. In particular, never
delete native source after export, replace persistent output with a preview,
globally regenerate/layout an existing view, or blanket-repair XML just because
another skill recommends it. Surface conflicting instructions before acting.

Before installing another plugin, inspect whether it bundles an MCP server.
Some upstream host packages include a hosted endpoint. Avoid duplicated tools
and unauthorized content transmission. Do not vendor upstream skill contents.

Discover live schemas instead of hard-coding tool prefixes. Tool Server usually
provides XML/CSV/Mermaid open tools; App Server provides `create_diagram`.
The presence of page read/write tools in one installation does not make them
available in another. No preview/open/page function is assumed to save files.

For new diagrams, request the XML reference first and search public service names
for official shapes. External icon search may send search terms to an icon
service even when the main MCP is local; review/disable it for restricted work.
Self-hosting alone is not a complete no-egress guarantee. See upstream
[privacy details](https://github.com/jgraph/drawio-mcp#privacy).

## 4. Optional exports

Native XML does not need draw.io Desktop. Local PNG/SVG/PDF export does; ensure
the actual executable is located in the export environment and test
display/headless rendering. PATH absence does not prove it is uninstalled.
The checker supports PATH/common-location discovery and
`--export --desktop "/absolute/path/to/executable"` for custom, per-user, or
other-drive installations. It never launches Desktop or queries the registry.
See the operations reference for Windows/WSL/macOS discovery and WSL file-path
conversion. Use embedded XML when supported, but always retain native source.
Do not install Chrome, Playwright, Docker or a separate browser bridge as a
blanket MCP prerequisite. Do not bypass Electron sandboxing to get a green test.

## Acceptance tests

1. **Discovery:** load the package in the intended host. Confirm agent invocation
   (or explicitly document unsupported persona discovery) and load all three
   skills with their scripts/resources. A plugin listing is insufficient.
2. **Environment:** run the checker with the actual consumer/config/mode. Resolve
   blockers and perform manual acknowledgments. Check other user/plugin scopes
   for duplicate servers.
3. **Live MCP:** discover tools and call the selected server's XML reference.
   Record the actual server/transport, not credentials or sensitive content.
4. **Creation:** with public synthetic content, create two boxes and an edge.
   Save uncompressed native XML in a scratch consumer `.drawio` file, run the
   validator, open it in draw.io, and confirm editability. If Git exists, inspect
   its diff; do not initialize/commit as a test side effect.
5. **Incremental edit:** on a copy of an existing multi-page diagram, add an
   Eventhouse inside a Workspace and two labeled relationships. Save a baseline
   and enumerate affected IDs first. Run preservation validation and visually
   inspect the saved result. Verify unrelated objects/pages are unchanged.
6. **Meaning:** change only a Workspace domain/owner association. Ensure physical
   deployment parentage does not change just to depict governance.
7. **Export, if required:** export the saved source using Desktop and check the
   image and embedded diagram; verify the native source still exists and matches
   its baseline. Run this with the official `drawio` skill disabled to check
   standalone operation. Report separately from MCP readiness.

Stop foundation rollout before model generation until creation and incremental
editing are reliable. Script tests and static package checks do not certify live
MCP, browser rendering, or all supported-host behaviors.

## Sources

- [Official draw.io MCP and plugins](https://github.com/jgraph/drawio-mcp)
- [Tool Server package and Node engine](https://github.com/jgraph/drawio-mcp/blob/main/mcp-tool-server/package.json)
- [VS Code skills](https://code.visualstudio.com/docs/copilot/customization/agent-skills)
- [VS Code agents](https://code.visualstudio.com/docs/copilot/customization/custom-agents)
- [VS Code plugins](https://code.visualstudio.com/docs/copilot/customization/agent-plugins)

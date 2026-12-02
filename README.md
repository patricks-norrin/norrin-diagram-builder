# Norrin diagram builder

Reusable agent and skills for maintaining native, editable `.drawio` architecture
diagrams. This follows the data-product toolpack's thin orchestrator + focused
skills + prerequisite gate pattern, without its Fabric CLI/authentication
dependencies.

The priority is safe incremental maintenance, not one-shot picture generation.
Existing diagrams, manual layout, IDs, layers and unrelated pages must survive.

## Components

| Component | Responsibility |
|---|---|
| [nor-diagram-builder](./agents/nor-diagram-builder.agent.md) | Orchestrate creation, changes, review and completion gates |
| [nor-diagram-environment](./skills/nor-diagram-environment/SKILL.md) | Inspect operation-specific prerequisites and MCP boundaries |
| [nor-architecture-diagrams](./skills/nor-architecture-diagrams/SKILL.md) | Reusable Azure/Fabric/Entra/network/ownership conventions |
| [nor-diagram-validation](./skills/nor-diagram-validation/SKILL.md) | Native XML structure, baseline preservation, semantic/visual checklist |
| [MCP examples](./examples/mcp/) | Explicit opt-in local stdio or self-hosted HTTP configuration |

The official `drawio` skill/plugin is **not a dependency** and may be disabled.
Our [draw.io operations guidance](./skills/nor-architecture-diagrams/references/drawio-operations.md)
covers Desktop/WSL discovery, XML reference loading, shape lookup, source-retaining
export, opening files, and scoped edge routing. It uses public upstream references
and available MCP/Desktop interfaces, not a copied upstream skill or repair script.
Consumer-specific architecture facts and overrides stay in the consumer project.
The installed plugin is read-only; it is not the diagram output directory.

## Prerequisites

| Operation | Requirements |
|---|---|
| Native `.drawio` editing/checking | Agent file tools; Python 3.10+ for bundled scripts |
| Local stdio MCP | Node >=18, matching npx, approved npm package, MCP host support/trust, usable browser/editor |
| HTTP MCP App | Approved endpoint, network/client support/trust; no local Node required |
| PNG/SVG/PDF CLI export | Optional draw.io Desktop, suitable display/headless runtime |
| Reviewable diffs | Git recommended, not required |

Prefer a supported Node LTS. The package minimum is not a recommendation to
install an end-of-life runtime. No Azure/Fabric login is required for diagramming.
MCP is **not required** for safe local XML edits.

**MCP does not imply persistence.** App previews, browser URLs, and page tools
must not be treated as saved consumer `.drawio` files. Save, re-read and validate
the actual source after editor operations.

See [setup and host verification](./docs/setup.md) for configuration schemas,
WSL PATH, distribution, privacy and smoke tests.

## Quick start

### Copilot CLI, local development

```bash
copilot --plugin-dir /absolute/path/to/norrin-diagram-diagram-builder
```

Start from the **consumer project** working directory. Select
`nor-diagram-builder` and verify the three `nor-*` skills are discoverable.

For distribution after publishing a Git repository:

```bash
copilot plugin marketplace add <repository-url>
copilot plugin install norrin-diagram-builder@norrin-diagram-plugins
```

The marketplace source is the repository root. Do not copy deployment-specific
paths or credentials into the manifests. Installing this plugin deliberately
does **not** register an MCP server; review and merge exactly one example.

### VS Code workspace fallback

Copy the agent into `.github/agents/` and the three complete skill directories
into `.github/skills/` in the consumer project. Keep each skill's `scripts/` and
`references/` alongside its `SKILL.md`. Do not overwrite existing customizations.
Reload/discover customizations, select the agent and check skills.

Recent VS Code versions also support plugin installation and can discover
CLI-installed plugins; use whichever surface your actual version supports.
Do not install both the plugin and copied skills under the same names.

### Claude Code and Cursor

Matching `.claude-plugin/` and `.cursor-plugin/` manifests mirror the toolpack's
distribution approach. See [setup](./docs/setup.md) for loading and fallback
instructions. Manifest checks are not proof that every host discovers an agent
or runs its workflow.

## Read-only checks

Run scripts from their installed locations; do not copy/patch them into a project.

```bash
python3 skills/nor-diagram-environment/scripts/check_environment.py \
  --project /absolute/consumer/project --mode files

python3 skills/nor-diagram-environment/scripts/check_environment.py \
  --project /absolute/consumer/project --mode stdio \
  --config /absolute/consumer/project/.vscode/mcp.json --server drawio

python3 skills/nor-diagram-environment/scripts/check_environment.py \
  --project /absolute/consumer/project --mode files --export \
  --desktop "/absolute/path/to/draw.io.exe"

python3 skills/nor-diagram-validation/scripts/validate_drawio.py \
  /absolute/consumer/project/architecture/diagrams/platform.drawio
```

The prerequisite check emits `status` and `checks` with `PASS`, `BLOCKER`,
`ACKNOWLEDGMENT` or `SKIPPED`. Exit 1 means blocked; exit 0 can still mean
`needs-manual-checks`. It never claims a static check proves live MCP/editor
readiness. No downloads, settings writes or network probes occur.

For incremental editing:

```bash
python3 skills/nor-diagram-validation/scripts/validate_drawio.py \
  /consumer/architecture/diagrams/fabric.drawio \
  --baseline /session/before.drawio \
  --allow-change fabric-page:fabric.analytics.workspace
```

Allow only existing cells genuinely affected by the change; repeat the flag as
needed. New cells are listed for review. Unapproved existing-cell changes/removals,
page changes, and structural problems fail. Compressed pages and metadata
wrappers are supported. These checks do not prove architecture semantics or
detect visual overlaps.

## Consumer project

Use the consumer's existing layout. For a requested new foundation:

```text
consumer/
  architecture/
    README.md
    diagrams/
    conventions/
    views/
```

Conventions can initially point to or deliberately adapt the skill's
[defaults](./skills/nor-architecture-diagrams/references/conventions.md).
Do not automatically introduce a YAML architecture model. Add one later only
after creation and incremental editing are proven and its useful schema is known.

Example request:

> In architecture/diagrams/fabric.drawio, add an Eventhouse to the Analytics
> Workspace. Eventstream writes to it; the Semantic Model queries it. Preserve all
> unrelated IDs, geometry, layers and pages. Report inconsistencies. Do not create
> a model, change MCP settings, or commit.

## Validation and release boundary

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

Tests cover manifests/version consistency, discoverable frontmatter/resources,
configuration diagnostics, XML structure, compressed/multi-page files, and
baseline preservation, plus Desktop discovery and operations guidance contracts.
See [setup](./docs/setup.md#acceptance-tests) for the
separate host, live MCP, real-editor and incremental-edit acceptance tests.

This is a foundation, not a fully verified multi-host integration or semantic
architecture engine. Do not advertise a host as tested until its actual agent
invocation, skill loading, MCP interaction, saving and visual review have passed.

Foundation verification on 2026-10-27: Copilot CLI recognized the local package
as `norrin-diagram-builder (v0.1.0)` through `--plugin-dir`; the connected local
draw.io MCP returned its XML reference. The consumer's explicitly configured
Conda runtime passed Node/npx checks, while the plain WSL PATH correctly failed
because it had no Node and resolved Windows npx. An existing consumer diagram
passed structural validation without modification. These observations do not
certify agent invocation, editor save round-trips, visual quality, Claude, or
Cursor integration.

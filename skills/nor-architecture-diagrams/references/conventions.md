# Architecture conventions

These are defaults, not a claim about a consumer's deployed architecture. Read
project conventions first. Preserve established styling in existing diagrams;
do not apply these defaults as an unsolicited restyle.

## Containers and ownership

| Meaning | Default visual representation |
|---|---|
| Actual deployment/platform membership | Solid titled container |
| Business/data domain or organizational context | Pale background region or metadata |
| Security/trust/governance boundary | Dashed boundary with a named meaning |
| Ownership/operation/consumption | Metadata, badge, or explicitly labeled relation |

Physical and logical context are independent. An owner is not a deployment
parent. A Fabric Domain is governance context; a Workspace is a platform
container. Capacity is an association, not an invented physical parent.

Azure subscription/resource-group membership and VNet/subnet membership are
different dimensions: a resource can belong to a resource group and connect to a
subnet. Do not force them into a single universal containment chain. Use metadata
or explicit network associations where nesting would imply false membership.

In draw.io, cells have one parent. Layers are also parents: keep a resource under
its real container on that container's layer rather than breaking containment to
put each resource/edge on a different layer. An edge belongs under an appropriate
common ancestor/layer; its source/target references may cross layers.

## IDs and metadata

- Keep native draw.io cell IDs stable. Labels are not identifiers.
- For new objects use meaningful IDs such as `fabric.analytics.eventhouse`.
- An architecture identity can span multiple views. Record `archId` separately
  from a view-specific cell ID when the same object appears more than once.
- Use draw.io-supported object metadata (for example `object`/`UserObject`
  wrappers with nested `mxCell`) as established by the project/upstream reference.
  Preserve existing metadata and wrapper IDs when editing.
- Useful optional fields: `archId`, `type`, `environment`, `owner`, `domain`,
  `workspace`, `subscription`, `resourceGroup`, `classification`.
- Never store secrets or credentials in labels/metadata. Do not invent GUIDs.
- Do not fail an existing diagram solely because optional metadata is missing.

## Relationships and legend

Use explicit verbs and direction. An arrow should mean one declared thing, not
simultaneously "calls", "owns", and "data travels". For new diagrams the following
is a starting palette; include a visible legend for whichever types are used.

| Type | Default style | Example meaning |
|---|---|---|
| Data movement | Solid blue arrow | producer sends data to sink |
| Runtime/query dependency | Solid dark arrow | caller queries service |
| Control/management | Dashed purple arrow | orchestrator starts job |
| Authentication/authorization | Dashed orange arrow | workload authenticates with identity provider |
| Network connectivity | Gray line, arrows only if directional | subnet connects via firewall |
| Ownership/governance | Dotted green relation | team operates capacity |

Colors supplement patterns and labels; never rely on color alone. Query direction
(caller to service) differs from response/data-transfer direction; label both if
needed. Avoid anonymous arrows and unjustified bidirectionality.

## Layout and layers

- Preserve existing coordinates, relative placement, sizes, waypoints, whitespace,
  layer visibility/order, collapsed states, annotations, and container hierarchy.
- Prefer orthogonal connectors. Reroute affected edges before moving nodes.
- Left-to-right is a useful default for new flow views, not a law for topology.
- Use explicit names alongside service icons. Check label clipping and contrast.
- Suggested layers, only when useful: `01 Context`, `02 Domains`,
  `03 Azure Resources`, `04 Fabric`, `05 Networking`, `06 Identity`,
  `07 Data Flows`, `08 Control Flows`, `09 Security`, `10 Ownership`,
  `11 Annotations`. Do not migrate existing layers by default.
- Full auto-layout is opt-in. A routing pass may change many connectors; use it
  only within the approved scope and persist/read back its actual output.

## Technology semantics

- **Azure:** use known official icons with explicit type/name. Represent known
  tenant/subscription/resource-group membership where relevant. Do not imply
  that all Azure resources are deployed inside a VNet.
- **Networking:** distinguish VNet, subnet, private endpoint, Private Link,
  firewall, DNS, on-premises, Internet, VPN and ExpressRoute. Network connectivity
  does not prove application access or authorization.
- **Fabric:** place artifacts under their Workspace. Distinguish Lakehouse,
  Warehouse, Eventhouse, Eventstream, Notebook, Pipeline, Semantic Model and
  Report. Show domain/owner/capacity associations without false nesting.
- **Power BI:** distinguish Report, Semantic Model, consumer and source. Clarify
  query direction versus data movement; do not collapse everything into one icon.
- **Entra:** distinguish users/groups, managed identities, service principals,
  app registrations and enterprise applications. Authentication is not data flow.
- **AI agents:** show runtime location, workload identity, tool/service access,
  data access and user interaction. An agent is not a human persona.

## Review checklist

Check known deployment parents, Workspace membership, valid relationship
endpoints, stable identities, ownership where required by the project,
cross-domain interactions, and relevant security/network boundaries. Report
missing information rather than filling it with plausible infrastructure.

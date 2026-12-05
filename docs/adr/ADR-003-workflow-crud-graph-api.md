# ADR-003

## Title

Tenant-Scoped Workflow CRUD and Graph Save/Load API

## Status

Accepted — implemented on 2026-12-05 as ticket FF-005.

Builds on [ADR-002 — Organization Membership API and the Tenant Authorization Boundary](ADR-002-organization-membership-api.md).

## Context

After FF-003, FlowForge could create organizations and manage memberships, but
workflow data was only reachable through internal model/repository code. The
`/api/v1/organizations/<id>/workflows/` route module was empty, so the product
could not create, edit, persist, or reload workflow definitions through the API.
The next MVP steps (editor shell, manual trigger, execution) depend on a stable,
tenant-safe workflow contract.

Constraints:

- Organization/workflow models and migrations already exist; this increment
  should not require schema changes.
- ADR-002 established session auth + authenticated-by-default DRF and placed
  tenant/role decisions in an application service.
- Workflow graphs are small editor documents (nodes + edges) that the React Flow
  UI will save as a whole graph, not as independent node/edge CRUD calls.

## Decision

1. **Expose workflow APIs nested under organizations.** Routes live at
   `/api/v1/organizations/<organization_id>/workflows/` and include detail and
   `.../<workflow_id>/graph/` endpoints. Nesting makes the tenant boundary part
   of the resource address and matches the existing API layout.
2. **Enforce tenant access through the organization membership service.** A new
   `WorkflowService` requires organization membership for every read and
   restricts mutations (create/update/delete/graph save) to owner/admin roles.
   Workflow lookups are always scoped by both `organization_id` and
   `workflow_id`, so a workflow ID from another tenant is not readable.
3. **Separate workflow metadata from graph persistence.** Workflow name/description
   use standard CRUD; graph state uses `GET/PUT /graph/` with the full node and
   edge lists. `PUT` replaces the graph atomically in one transaction so the
   saved graph is exactly what the editor sent.
4. **Validate graph integrity at the API/service boundary.** Node payloads use
   explicit serializers (including client-supplied UUID IDs for editor
   round-trips) and validate that `configuration` is a JSON object. Edge
   endpoints must reference node IDs present in the same payload; model
   validation still guards self-loops and cross-workflow endpoints.
5. **Keep HTTP concerns out of the service.** The service raises
   framework-neutral workflow/domain errors; DRF views translate them to
   404/403/400 responses, consistent with ADR-002.

## Alternatives considered

- **Independent node/edge CRUD endpoints:** rejected for MVP. The editor saves a
  whole graph; per-object CRUD would add ordering/partial-failure complexity and
  make graph consistency harder to guarantee.
- **Store graph as one JSON blob on Workflow:** rejected because node/edge
  models already exist, are migrated, and give the execution engine structured
  records to traverse later.
- **Allow any member to edit workflows:** rejected. Workflow edits affect
  automation behavior; limiting mutations to owner/admin keeps a clear audit and
  permission boundary.

## Consequences

### Positive

- Workflow definitions can now be created, listed, read, updated, deleted, and
  graph-saved through authenticated, tenant-scoped APIs.
- Cross-tenant workflow access is denied by scoped lookup/membership checks and
  covered by tests.
- The graph contract is explicit and ready for the React Flow editor and future
  execution engine to consume.

### Negative / follow-up work

- Graph save is full replacement (delete/recreate), which is simple but changes
  node/edge row identities unless the client supplies stable IDs; the API
  accepts optional IDs to support stable editor round-trips.
- No workflow versioning, publish state, trigger definition, or execution linkage
  exists yet (FF-007+).
- No pagination/filtering yet; list endpoints return all workflows/members in an
  organization.
- Concurrent graph saves use last-write-wins semantics; optimistic concurrency is
  a later hardening item.

## Verification

- 9 new workflow API tests pass (auth, tenant scoping, role checks, CRUD, graph
  round-trip, invalid edge endpoint, member read-only graph access).
- Existing workflow model/repository tests and organization service/API tests
  still pass (42 tests total in `modules.workflows` + organization service/API).
- `python manage.py check` passes under `config.settings.test`.
- No migrations added or changed.
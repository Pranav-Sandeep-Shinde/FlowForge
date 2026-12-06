# ADR-004

## Title

RBAC Permission Module, Identity Session API, and Workflow Snapshots

## Status

Accepted — implemented on 2026-12-05 (follow-up to FF-003/FF-005).

Builds on:
- [ADR-002 — Organization Membership API and the Tenant Authorization Boundary](ADR-002-organization-membership-api.md)
- [ADR-003 — Tenant-Scoped Workflow CRUD and Graph Save/Load API](ADR-003-workflow-crud-graph-api.md)

## Context

After FF-003/FF-005, FlowForge had basic organization membership and workflow
CRUD/graph APIs, but several gaps remained:

- Role checks were embedded in services and not exposed as a reusable RBAC
  boundary/DRF permission.
- Organization handling was incomplete (no org update/delete API).
- User handling was incomplete (no register/login/logout/me identity API).
- Mutating operations needed explicit atomicity guarantees.
- Workflows had no snapshot/history mechanism for saving and restoring graph
  state.

The user requested completing RBAC/permission handling, organization/user
handling, atomic mutating operations, and workflow snapshot functionality.

## Decision

1. **Centralize RBAC in `modules.organizations.application.rbac`.**
   - `require_membership()` is the canonical tenant-membership check.
   - Role helpers (`can_manage_members`, `can_change_roles`,
     `can_manage_workflows`, `can_execute_workflows`, `can_read_workflows`) and
     `require_role()` define allowed actions.
   - Services delegate authorization decisions to this module.

2. **Add DRF organization permission (`IsOrganizationMember`).**
   - Resolves `organization_id` from URL kwargs and attaches
     `request.organization_membership` for org-scoped endpoints.
   - Returns 403 for existing orgs when the caller is not a member; allows the
     view/service to return 404 for nonexistent org IDs.

3. **Complete organization/user handling.**
   - Organization API: list/create/get/update/delete.
   - Membership API: list/add/change role/remove (existing) with RBAC + atomic
     writes.
   - Identity API (`/api/v1/identity/`): `register/`, `login/`, `logout/`,
     `me/` using Django session authentication (aligned with ADR-002).

4. **Make mutating service operations atomic.**
   - Organization: create/update/delete/add_member/change_role/remove_member.
   - Workflow: create/update/delete/replace_graph/create_snapshot/restore_snapshot.
   - Graph replacement and snapshot restore run as single transactions.

5. **Add workflow snapshots (versioned graph history).**
   - New `WorkflowSnapshot` model stores immutable versioned graph JSON plus
     workflow name/description metadata and creator/timestamp.
   - API:
     - `GET/POST /api/v1/organizations/<org_id>/workflows/<workflow_id>/snapshots/`
     - `GET .../snapshots/<snapshot_id>/`
     - `POST .../snapshots/<snapshot_id>/restore/`
   - Restore replaces workflow graph atomically and restores workflow
     name/description from the snapshot.

6. **Migration.**
   - Added `workflows.0007_workflow_snapshot` for `WorkflowSnapshot`.

## Alternatives considered

- **Per-view ad hoc role checks:** rejected; duplicates authorization logic and
  risks drift.
- **Django model permissions/groups:** deferred; organization membership roles are
  tenant-scoped business roles and do not map cleanly to global Django perms.
- **Snapshotting only node/edge rows without version record:** rejected; explicit
  snapshot versions provide auditable restore points and safer API semantics.
- **Soft-delete for orgs/workflows:** deferred; current model uses cascading
  deletes and MVP scope favors simplicity.

## Consequences

### Positive

- RBAC decisions are centralized and reusable by workflow/execution APIs.
- Org/user management is usable end-to-end through authenticated session APIs.
- Mutating operations are transaction-safe.
- Workflows can be version-snapshotted and restored safely.

### Negative / follow-up work

- Identity uses session auth only; JWT/token auth for non-browser clients is
  still pending.
- No invitation/email flow, password reset, or profile management yet.
- Snapshot graph payload is JSON (portable/simple) but not schema-versioned.
- No pagination/audit log table; auditability is limited to timestamps and
  snapshot records.
- Execution engine/Celery/WebSocket/frontend editor remain unimplemented.

## Verification

- `python manage.py test modules.identity modules.organizations.test_services modules.organizations.test_api modules.organizations.test_org_crud_api modules.workflows.tests modules.workflows.test_api modules.workflows.test_snapshots` passes (51 tests).
- Existing pre-existing failures in `modules.organizations.tests` (3 tests) remain
  unrelated to this change (Windows asyncio subprocess probe + brittle settings
  dict assertion).
- Migration generated: `workflows.0007_workflow_snapshot`. No unrelated schema
  changes.
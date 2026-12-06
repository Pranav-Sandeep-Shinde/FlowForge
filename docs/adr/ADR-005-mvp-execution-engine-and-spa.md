# ADR-005

## Title

MVP Execution Engine and SPA Frontend Integration

## Status

Accepted - implemented on 2026-12-05 (first-sprint MVP vertical slice).

Builds on:
- [ADR-002 - Organization Membership API and the Tenant Authorization Boundary](ADR-002-organization-membership-api.md)
- [ADR-003 - Tenant-Scoped Workflow CRUD and Graph Save/Load API](ADR-003-workflow-crud-graph-api.md)
- [ADR-004 - RBAC Permission Module, Identity Session API, and Workflow Snapshots](ADR-004-rbac-identity-and-workflow-snapshots.md)

## Context

After ADR-004, FlowForge had tenant-scoped org/workflow/snapshot APIs, session
identity endpoints, and centralized RBAC. The product still lacked a usable
end-to-end MVP: there was no execution engine, no run history API, and no
frontend for the first sprint.

The sprint goal was a complete MVP with a good UI/UX: sign in, manage
workspaces/members, create workflows, edit a graph visually, snapshot/restore,
run a workflow manually, and inspect execution results.

## Decision

1. **Add a synchronous durable execution MVP in `modules.executions`.**
   - New models: `WorkflowExecution` and `NodeExecution` (migration
     `executions.0001_workflow_execution`).
   - `ExecutionService` enforces org membership + workflow-role checks via the
     existing RBAC/service boundary, loads the workflow graph, and runs nodes in
     topological order.
   - Supported node types for the MVP: `manual_trigger`, `http_request`,
     `condition`. Unsupported node types fail the run with a clear error.
   - Executions and node executions are persisted with status, timestamps,
     input/output, and error fields for UI inspection.
   - A `run_async` service flag exists for a future background path, but the API
     exposes only synchronous manual runs (`POST .../executions/`). No Celery
     worker/beat or Channels push is wired in this sprint.

2. **Expose tenant-scoped execution APIs.**
   - `GET/POST /api/v1/organizations/<org_id>/workflows/<workflow_id>/executions/`
   - `GET /api/v1/organizations/<org_id>/workflows/<workflow_id>/executions/<execution_id>/`
   - Trigger payload accepts `input_payload` (JSON object) for manual runs.
   - API uses the same session auth + `IsOrganizationMember` permission pattern
     as existing org-scoped endpoints.

3. **Build a React SPA MVP in `frontend/frontend` (Vite + React + TS).**
   - Stack: React Router, TanStack Query, Axios, React Flow.
   - Vite dev server proxies `/api` and `/admin` to `http://127.0.0.1:8000`.
   - Axios client uses `withCredentials` and attaches `X-CSRFToken` from the
     `csrftoken` cookie for mutating requests; UI bootstraps CSRF via
     `/api/v1/identity/csrf/` before login/register.
   - Screens: login/register, workspaces list/create, workspace detail
     (workflows + member management + workspace settings), workflow editor
     (React Flow graph editor, node inspector, save graph/details, snapshots,
     manual run, execution history/detail).

4. **Keep frontend contracts aligned with backend RBAC/API behavior.**
   - Member add supports `username` (backend accepts `user_id` or `username`).
   - Role changes/removals and workflow mutations surface API permission errors
     in the UI; the backend remains the enforcement source of truth.
   - Graph save uses the existing full-replacement `PUT .../graph/` contract.

5. **Local SPA dev settings.**
   - `corsheaders` is enabled in base settings; local settings allow
     `http://localhost:5173` and `http://127.0.0.1:5173` for CORS/CSRF with
     credentialed session cookies.

## Alternatives considered

- **Celery/Redis async execution now:** deferred; adds worker/queue operational
  complexity before the product loop is usable. The service boundary leaves room
  for async dispatch later.
- **Channels/WebSocket live run updates:** deferred; the MVP polls/refreshes run
  data via API after manual execution.
- **Per-node PATCH graph editing:** deferred; full graph replacement remains the
  simpler atomic contract for the editor.
- **JWT-only SPA auth:** deferred; session auth matches existing backend
  direction and keeps CSRF protection explicit.

## Consequences

- FlowForge now has a demonstrable first-sprint product path: auth -> workspace
  -> workflow graph -> snapshot -> run -> inspect result.
- Execution is synchronous and limited to a small node set; long-running or
  external-heavy workflows will need queue-based execution and better isolation.
- The frontend is present but requires a Node toolchain to install/build in a
  given environment; backend verification was performed with Django tests/checks.
- Postgres verification completed on 2026-12-05: `workflows.0007_workflow_snapshot`
  and `executions.0001_workflow_execution` were applied to the local Postgres
  database, and a manual run of a trigger -> HTTP request workflow succeeded
  against a live external endpoint.

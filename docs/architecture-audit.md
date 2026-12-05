# FF-001 — FlowForge Architecture Audit

**Scope:** Read-only review of the repository as inspected on 2026-11-14. No source code, migrations, dependencies, or database contents were changed. The audit does not connect to the configured PostgreSQL database; statements about its live schema or applied migration history are therefore explicitly marked unknown.

## Executive summary

The repository is at an early scaffold stage. The backend has useful organization and workflow graph model foundations and a repository class with model-level tests. However, API endpoints for those domains are empty, authentication and tenant authorization are not implemented, execution models and workers are absent, and the frontend is still the default Vite starter page. Celery, Redis, and Channels appear in dependency declarations but are not configured or used by the application.

The code declares PostgreSQL as its database source through `DATABASE_URL`. Two SQLite files are also present. A read-only inspection of `backend/config/db.sqlite3` showed applied migration records through `workflows.0002`, and physical organization/membership tables, but no workflow/node/edge tables. This is evidence about that SQLite file only; it does not establish the live PostgreSQL schema. See [database and migration state](#5-postgresql-schema-and-migration-state).

## Evidence labels

- **Verified:** Directly supported by checked-in source files, migration files, or a read-only inspection of the repository's SQLite files.
- **Unknown:** Cannot be established from source alone or without querying the configured PostgreSQL service.
- **Recommendation:** Proposed next work, not a claim about current behavior.

## Existing architecture diagram

```mermaid
flowchart LR
  Browser[React + Vite starter UI\nApp.tsx]
  Django[Django WSGI/ASGI application\nconfig.urls]
  ApiRoot[/api/v1/ router]
  Health[Health endpoint]
  EmptyApis[Empty domain API routes\nidentity / organizations / workflows / executions / notifications]
  Auth[Django built-in auth tables\nno FlowForge identity API]
  Org[(Organization + Membership models)]
  Workflow[(Workflow + Node + Edge models)]
  DB[(DATABASE_URL database\nPostgreSQL configured)]
  Sqlite[(SQLite artifacts\nconfig/db.sqlite3 + db.sqlite3)]
  Worker[Celery worker: not configured]
  Redis[Redis: not configured]
  Socket[Channels/WebSocket: not configured]

  Browser -. no API client or editor integration found .-> ApiRoot
  Django --> ApiRoot
  ApiRoot --> Health
  ApiRoot --> EmptyApis
  Django --> Auth
  Django --> Org
  Django --> Workflow
  Org --> DB
  Workflow --> DB
  Django -. configured through settings .-> DB
  Sqlite -. repository artifacts; not selected by current settings .-> Django
  Django -. no task integration .-> Worker
  Worker -. absent broker setup .-> Redis
  Socket -. absent routing/middleware .-> Redis
```

**Diagram basis:** `backend/config/urls.py`, `backend/config/api/urls.py`, `backend/config/api/v1/urls.py`, `backend/config/settings/base.py`, `backend/config/asgi.py`, the module model and URL files, `frontend/frontend/src/App.tsx`, and `backend/pyproject.toml`.

## 1. Existing frontend and backend architecture

### Verified findings

- The accepted architecture decision is a monorepo, with frontend and backend evolving together ([ADR-001](adr/ADR-001-monorepo.md)).
- The backend is a Django project under `backend/config` with module-oriented packages under `backend/modules`. `config.urls` mounts admin at `/admin/` and the API router at `/api/`; the API router adds `/v1/` and includes six domain route modules ([`config/urls.py`](../backend/config/urls.py#L22), [`config/api/urls.py`](../backend/config/api/urls.py#L3), [`config/api/v1/urls.py`](../backend/config/api/v1/urls.py#L3)).
- Django's built-in auth, admin, sessions, content types, and static files are installed. Among FlowForge modules, only `organizations` and `workflows` are in `INSTALLED_APPS` ([`settings/base.py`](../backend/config/settings/base.py#L37)). The local and production settings repeat this same app and middleware setup ([`settings/local.py`](../backend/config/settings/local.py#L37), [`settings/production.py`](../backend/config/settings/production.py#L37)).
- `config.asgi` and `config.wsgi` both load the local settings. The ASGI entry point is only Django's standard `get_asgi_application`; there is no Channels `ProtocolTypeRouter`, websocket URL router, or authentication stack ([`asgi.py`](../backend/config/asgi.py#L10), [`wsgi.py`](../backend/config/wsgi.py#L10)).
- The frontend is a Vite + React + TypeScript app. Its entry point renders one `App` in `StrictMode` ([`main.tsx`](../frontend/frontend/src/main.tsx#L1)). `App.tsx` renders the Vite/React getting-started screen and a local counter ([`App.tsx`](../frontend/frontend/src/App.tsx#L7)).
- React Flow, TanStack Query, Axios, React Router, React Hook Form, Zod, and Zustand are declared as frontend dependencies, but no source imports using them were found in `frontend/frontend/src` ([`package.json`](../frontend/frontend/package.json#L12)).

### Unknowns

- There is no deployment, CI, or infrastructure configuration in the inspected repository paths to establish a target runtime topology or release process.
- The frontend API origin, authentication token/session behavior, and intended cross-origin deployment are not defined in source.

## 2. Existing app/module inventory

| Module | Registered in Django settings? | Current contents / verified responsibility | Key references |
|---|---:|---|---|
| `organizations` | Yes | `Organization` and `OrganizationMembership` models; API files exist but views/serializers/routes are placeholders; tests file is an empty stub. | [`models.py`](../backend/modules/organizations/models.py#L6), [`api/views.py`](../backend/modules/organizations/api/views.py), [`api/urls.py`](../backend/modules/organizations/api/urls.py), [`tests.py`](../backend/modules/organizations/tests.py) |
| `workflows` | Yes | Workflow, node, edge models and `WorkflowRepository`; workflow API files are placeholders; model/repository tests exist. | [`models.py`](../backend/modules/workflows/models.py#L8), [`repositories.py`](../backend/modules/workflows/application/repositories.py#L6), [`api/urls.py`](../backend/modules/workflows/api/urls.py), [`tests.py`](../backend/modules/workflows/tests.py#L11) |
| `identity` | No | Empty model/view/serializer/route/test placeholders; no user model or auth endpoints. | [`apps.py`](../backend/modules/identity/apps.py), [`models.py`](../backend/modules/identity/models.py), [`api/urls.py`](../backend/modules/identity/api/urls.py) |
| `executions` | No | Empty model/view/route/test placeholders; no execution or run history model. | [`apps.py`](../backend/modules/executions/apps.py), [`models.py`](../backend/modules/executions/models.py), [`api/urls.py`](../backend/modules/executions/api/urls.py) |
| `notifications` | No | Empty model/view/serializer/route/test placeholders. | [`apps.py`](../backend/modules/notifications/apps.py), [`models.py`](../backend/modules/notifications/models.py), [`api/urls.py`](../backend/modules/notifications/api/urls.py) |
| `health` | No | One JSON health view and route; model/serializer/test files are stubs. | [`api/views.py`](../backend/modules/health/api/views.py), [`api/urls.py`](../backend/modules/health/api/urls.py), [`tests.py`](../backend/modules/health/tests.py) |

**Additional verified issue:** `IdentityConfig`, `ExecutionsConfig`, `NotificationsConfig`, and `HealthConfig` set `name` to bare values such as `identity` and `executions`, while their packages are under `modules.*` ([identity](../backend/modules/identity/apps.py), [executions](../backend/modules/executions/apps.py), [notifications](../backend/modules/notifications/apps.py), [health](../backend/modules/health/apps.py)). Those apps are not currently installed, so whether registration would fail has not been runtime-tested; their dotted app names should be resolved before registration.

## 3. Reusable components

- **Organization and role primitives:** `Organization`, `OrganizationMembership`, and role choices (`owner`, `admin`, `member`) provide a starting data model for workspace ownership and membership ([`organizations/models.py`](../backend/modules/organizations/models.py#L6)).
- **Workflow graph persistence:** `Workflow`, `WorkflowNode`, and `WorkflowEdge` represent workflow definitions and their directed graph. Nodes already support JSON configuration and canvas coordinates ([`workflows/models.py`](../backend/modules/workflows/models.py#L8)).
- **Repository boundary:** `WorkflowRepository` provides scoped workflow listing and node/edge creation with `full_clean()` and atomic writes ([`repositories.py`](../backend/modules/workflows/application/repositories.py#L6)). Its graph creation methods can be reused when service/API boundaries are introduced.
- **Validation foundations:** Node configuration is checked to be a dictionary; edge model validation rejects self edges and cross-workflow endpoints; a database check constraint rejects self edges ([`workflows/models.py`](../backend/modules/workflows/models.py#L58), [`workflows/models.py`](../backend/modules/workflows/models.py#L96)).
- **Versioned routing skeleton and health response:** `/api/v1/` routing and a simple JSON health response exist ([`config/api/v1/urls.py`](../backend/config/api/v1/urls.py#L3), [`health/api/views.py`](../backend/modules/health/api/views.py)).
- **Frontend dependency choices:** React Flow, Zustand, TanStack Query, Axios, React Router, React Hook Form, and Zod are available in the declared dependency set for later editor, API, form, and state work ([`package.json`](../frontend/frontend/package.json#L12)). No app-level integration is verified yet.

## 4. Organization, membership, authentication, and tenant isolation

### Verified model behavior

- `Organization` has a name, globally unique slug, nullable creator reference, timestamps, alphabetical ordering, and an explicit table name `workflows_organization` ([`organizations/models.py`](../backend/modules/organizations/models.py#L6)).
- `OrganizationMembership` links a user to an organization, has a role choice and join timestamp, and declares a unique `(organization, user)` constraint ([`organizations/models.py`](../backend/modules/organizations/models.py#L41)). The role choices are model metadata; no role permission checks or membership service/API are present.
- Workflow records belong to an organization. Workflow creator references are nullable and use `SET_NULL` on user deletion ([`workflows/models.py`](../backend/modules/workflows/models.py#L8)).
- The project relies on Django's default user model: model references use `settings.AUTH_USER_MODEL`, but no custom user model or identity endpoints are implemented ([`workflows/models.py`](../backend/modules/workflows/models.py#L3), [`identity/api/urls.py`](../backend/modules/identity/api/urls.py)).
- Django auth/session middleware is present. The settings do not define Django REST Framework defaults, JWT authentication, permission classes, or a default authenticated policy ([`settings/base.py`](../backend/config/settings/base.py#L49), [`pyproject.toml`](../backend/pyproject.toml#L7)).

### Verified security and isolation concerns

- **No implemented tenant authorization:** Workflow listing filters by caller-supplied organization ID; `get_workflow` fetches by workflow ID alone. Neither method accepts a user or verifies membership ([`repositories.py`](../backend/modules/workflows/application/repositories.py#L9)). There is no organization repository or membership authorization service.
- **No API enforcement point yet:** organization and workflow API `urlpatterns` are empty, and their views/serializers contain only Django placeholders ([workflow routes](../backend/modules/workflows/api/urls.py), [organization routes](../backend/modules/organizations/api/urls.py)). This means there is no implemented workflow/organization REST surface in which to verify authorization today; any endpoints added without explicit membership checks would risk cross-tenant access.
- **Edge validation is not fully database-enforced:** `WorkflowEdge.clean()` checks that both endpoints belong to the same workflow, but its only database constraint disallows self loops. Direct ORM writes that skip `full_clean()` can bypass the cross-workflow check ([`workflows/models.py`](../backend/modules/workflows/models.py#L86)). The repository does call `full_clean()`, so the check holds through that path ([`repositories.py`](../backend/modules/workflows/application/repositories.py#L59)).
- **Production settings are not hardened in the checked-in source:** `settings/production.py` sets `DEBUG = True` and `ALLOWED_HOSTS = []`, matching the local/base templates ([`production.py`](../backend/config/settings/production.py#L26)). This is a verified configuration concern, regardless of whether production overrides are injected elsewhere; external overrides are unknown.
- **No CORS or API security policy is configured in Django settings.** `django-cors-headers` and Simple JWT are declared dependencies, but there is no corresponding settings/app/middleware configuration in the inspected settings files ([`pyproject.toml`](../backend/pyproject.toml#L7), [`settings/base.py`](../backend/config/settings/base.py#L37)).

## 5. Existing workflow models and APIs

- `Workflow` stores a UUID ID, organization, optional creator, name, description, and timestamps. There is no status, published version, trigger definition, or execution pointer in the model ([`workflows/models.py`](../backend/modules/workflows/models.py#L8)).
- `WorkflowNode` stores a UUID, `node_type`, display name, JSON-object configuration, and numeric x/y position. Its type is an unrestricted string: there is no registry/schema for manual trigger, HTTP action, or conditional nodes ([`workflows/models.py`](../backend/modules/workflows/models.py#L38)).
- `WorkflowEdge` stores source and target nodes plus optional handles. It does not model branch predicates, outcomes, edge ordering, or runtime semantics ([`workflows/models.py`](../backend/modules/workflows/models.py#L69)).
- `WorkflowRepository` supports get/list workflow, add node, and add edge. It does not offer update/delete operations, whole-graph replacement/validation, workflow lifecycle operations, or execution dispatch ([`repositories.py`](../backend/modules/workflows/application/repositories.py#L6)).
- API routing includes workflow and organization paths under `/api/v1/`, but both route lists are empty; their API views and serializers are placeholders. Thus no workflow CRUD, graph save/load, manual trigger, or organization/membership endpoint is implemented ([API router](../backend/config/api/v1/urls.py#L3), [workflow API](../backend/modules/workflows/api/urls.py), [organization API](../backend/modules/organizations/api/urls.py)).

## 6. PostgreSQL schema and migration state

### Verified source configuration

- All three settings modules shown (`base`, `local`, `production`) construct the default database from `env.db("DATABASE_URL")`; no SQLite fallback is declared in those files ([base](../backend/config/settings/base.py#L79), [local](../backend/config/settings/local.py#L79), [production](../backend/config/settings/production.py#L79)). The report intentionally does not copy or disclose environment values.
- Organization migration history has an unusual ownership transfer: the earlier `workflows.0001_initial` creates organization and membership in migration state under `workflows`; `organizations.0001_initial` declares state-only models and transfers content types; `workflows.0002` removes the duplicate models from workflow state ([workflows 0001](../backend/modules/workflows/migrations/0001_initial.py), [organizations 0001](../backend/modules/organizations/migrations/0001_initial.py), [workflows 0002](../backend/modules/workflows/migrations/0002_remove_organization_created_by_and_more.py)).
- `workflows.0003` through `0006` create `Workflow`, `WorkflowNode`, and `WorkflowEdge`, adjust node configuration, and add the no-self-loop database constraint ([0003](../backend/modules/workflows/migrations/0003_initial.py), [0004](../backend/modules/workflows/migrations/0004_workflownode_workflowedge.py), [0005](../backend/modules/workflows/migrations/0005_alter_workflownode_configuration.py), [0006](../backend/modules/workflows/migrations/0006_workflowedge_workflow_edge_no_self_loop.py)).
- **Read-only SQLite inspection:** `backend/config/db.sqlite3` contains `workflows_organization` and `workflows_organizationmembership`, but no workflow/node/edge tables. Its `django_migrations` rows include `workflows.0001`, `organizations.0001`, and `workflows.0002`, with no workflow migrations `0003`–`0006`. The separate `backend/db.sqlite3` contains only Django built-in tables and migration records. No database contents were modified by this audit.

### Unknowns and risks

- **Unknown:** Whether the configured PostgreSQL database exists, which schema it contains, and which migrations are applied. This audit did not connect to it or run migration commands.
- **Risk:** The repository contains two SQLite database artifacts whose schema/history differ and neither has the workflow graph tables. They could be stale or local artifacts; source alone does not establish their intended use. Migration history should be checked on the intended PostgreSQL target before further schema changes.
- **Risk:** `organizations.0001` contains a `RunPython` content-type transfer with explicit collision checks. Its behavior depends on existing database content; do not infer a clean or safe production migration solely from the migration files ([`organizations/migrations/0001_initial.py`](../backend/modules/organizations/migrations/0001_initial.py)).

## 7. Celery, Redis, and Channels

- Celery, Channels, Channels Redis, and Redis client packages are declared in the backend project dependencies ([`pyproject.toml`](../backend/pyproject.toml#L7)).
- **Verified absent in inspected source:** There is no Celery application module, task module, broker/result-backend setting, task routing/retry policy, Redis URL setting, Channels layer, WebSocket consumer, WebSocket route, or ASGI protocol router. `config.asgi` directly exposes Django's HTTP ASGI application ([`asgi.py`](../backend/config/asgi.py#L10)).
- The `executions` module has no models or task implementation and is not installed in Django ([`executions/models.py`](../backend/modules/executions/models.py), [`settings/base.py`](../backend/config/settings/base.py#L37)).
- **MVP gap:** Background execution and run status cannot be implemented through the current application wiring; conditional and HTTP node execution are also absent.

## 8. Frontend editor and state management

- The app is the stock Vite starter screen, not a workflow editor ([`App.tsx`](../frontend/frontend/src/App.tsx#L7)).
- React Flow and Zustand are dependencies, but there are no components, stores, hooks, API clients, routes, node definitions, edge definitions, editor canvas, or persistence calls in the frontend source ([`package.json`](../frontend/frontend/package.json#L12), [`src`](../frontend/frontend/src/App.tsx)).
- `main.tsx` renders only `App` in `StrictMode`; it does not install a router or TanStack Query provider ([`main.tsx`](../frontend/frontend/src/main.tsx#L1)).
- **Reusable starting point:** React Flow, Zustand, TanStack Query, Axios, Router, React Hook Form, and Zod are declared, so the MVP editor can use these rather than adding a new frontend state/data stack.

## 9. Testing, logging, and error handling

- `workflows/tests.py` contains 13 Django tests for workflow metadata/deletion, node defaults/config validation, edge creation and validation, cascade deletion, and repository scoping ([`workflows/tests.py`](../backend/modules/workflows/tests.py#L11)). These test model/repository behavior, not API permissions or HTTP responses.
- `organizations/tests.py`, `identity/tests.py`, `executions/tests.py`, `notifications/tests.py`, and `health/tests.py` are Django test stubs; no organization membership, auth, API, execution, or health tests are implemented ([organizations](../backend/modules/organizations/tests.py), [health](../backend/modules/health/tests.py)).
- `pyproject.toml` declares pytest and pytest-django in its dev group and sets `tests.py` as a test filename pattern ([`pyproject.toml`](../backend/pyproject.toml#L21)). No CI workflow was found in the inspected file inventory.
- **Logging:** No `LOGGING` dict, structured logging setup, request correlation, or task logging policy is present in settings/source checked ([`settings/base.py`](../backend/config/settings/base.py)).
- **Error handling:** Repository methods raise Django ORM exceptions and model validation errors; no domain exception layer, API error response format, or retry/dead-letter strategy is present. The only implemented HTTP response is the health JSON response ([`repositories.py`](../backend/modules/workflows/application/repositories.py#L9), [`health/api/views.py`](../backend/modules/health/api/views.py)).

## 10. Verified gaps against the MVP

| MVP capability | Current verified state | Evidence |
|---|---|---|
| Organization workspaces and memberships | Basic models exist; management APIs, membership services, and authorization do not. | [`organizations/models.py`](../backend/modules/organizations/models.py#L6), [`organizations/api/urls.py`](../backend/modules/organizations/api/urls.py) |
| Authenticated tenant-safe access | Django auth middleware exists; FlowForge auth endpoints, API auth policy, and tenant checks are absent. | [`settings/base.py`](../backend/config/settings/base.py#L49), [`identity/api/urls.py`](../backend/modules/identity/api/urls.py), [`repositories.py`](../backend/modules/workflows/application/repositories.py#L9) |
| Visual graph editor | Frontend remains a Vite sample; React Flow is only a dependency. | [`App.tsx`](../frontend/frontend/src/App.tsx#L7), [`package.json`](../frontend/frontend/package.json#L12) |
| Workflow graph persistence | Models and basic repository write methods exist; no REST API or graph-level validation/save contract exists. | [`models.py`](../backend/modules/workflows/models.py#L8), [`repositories.py`](../backend/modules/workflows/application/repositories.py#L15), [`api/urls.py`](../backend/modules/workflows/api/urls.py) |
| Manual trigger | No trigger model, endpoint, command, or execution entry point found. | [`workflows/models.py`](../backend/modules/workflows/models.py), [`executions`](../backend/modules/executions/models.py) |
| Generic HTTP action | No node executor, HTTP client integration, secret/credential model, timeout policy, or action result contract found. | [`workflows/models.py`](../backend/modules/workflows/models.py), [`executions`](../backend/modules/executions) |
| Conditional branching | No condition node schema, predicate evaluator, or branch-result edge contract found. | [`workflows/models.py`](../backend/modules/workflows/models.py#L69) |
| Background execution | Celery dependency only; no app, tasks, execution records, broker configuration, or worker orchestration found. | [`pyproject.toml`](../backend/pyproject.toml#L7), [`executions`](../backend/modules/executions) |
| Live execution updates | Channels dependency only; no websocket routing, consumer, or channel layer found. | [`pyproject.toml`](../backend/pyproject.toml#L7), [`asgi.py`](../backend/config/asgi.py#L10) |
| Durable execution history and retries | No execution/run models, task retry policy, idempotency key, or run log schema found. | [`executions/models.py`](../backend/modules/executions/models.py), [`executions/api/urls.py`](../backend/modules/executions/api/urls.py) |
| Verified PostgreSQL migration readiness | PostgreSQL source is configured, but live schema/history was not inspected; SQLite artifacts are behind the checked-in migrations. | [`settings/base.py`](../backend/config/settings/base.py#L82), SQLite evidence summarized in [section 6](#6-postgresql-schema-and-migration-state) |

## 11. Recommended implementation order for FF-002 through FF-012

The following is a **recommendation** for sequencing, not a claim that these tickets already exist. Keep each step small and build on the current graph/model foundation.

| Ticket | Recommended scope | Exit condition |
|---|---|---|
| **FF-002 — Runtime and schema baseline** | Establish one canonical settings/migration path, correct app config dotted names, validate PostgreSQL migration state, and add a reproducible backend/frontend developer workflow. | Fresh database can migrate from zero and current intended DB can be reconciled without data loss; health endpoint has a smoke test. |
| **FF-003 — Organization and membership domain** | Add organization/membership services and APIs, creator/owner membership rules, role checks, and organization tests. | Users can create/list workspaces and manage memberships with role-specific behavior covered by tests. |
| **FF-004 — Identity and tenant authorization** | Define login/token or session strategy, API authentication defaults, permission classes, and a common tenant-scoped query/service boundary. | Anonymous access is rejected where required and cross-organization reads/writes are tested as denied. |
| **FF-005 — Workflow CRUD and graph API** | Add serializers and authenticated CRUD endpoints; implement graph load/save and validate node/edge ownership at the application boundary. | A member can create/read/update/delete a workflow and persist/reload its graph; tenant isolation tests pass. |
| **FF-006 — Editor shell and graph state** | Replace starter screen with routed editor, React Flow canvas, typed node/edge contracts, and Zustand editor state; connect load/save via API client/query layer. | Editor can create, position, connect, and persist nodes/edges with loading/error states. |
| **FF-007 — Manual trigger and execution records** | Define workflow lifecycle, manual trigger operation, execution/run models, status transitions, and idempotent start semantics. | A manual start creates a durable run record with explicit queued/running/terminal states. |
| **FF-008 — Celery and Redis execution plumbing** | Configure Celery app, broker, task discovery/routing, timeouts/retries, idempotency, and task observability; enqueue manual runs. | Manual trigger runs asynchronously and execution state changes are persisted and testable. |
| **FF-009 — Generic HTTP action** | Define HTTP node schema and validation; implement executor with method/URL/headers/body, timeout/size limits, safe error mapping, and credential handling. | A workflow can execute a configured HTTP action and persist sanitized inputs/outputs/errors. |
| **FF-010 — Conditional branching** | Define condition node/predicate schema, type-safe evaluator, branch handles/outcomes, and graph validation for branch structure. | Runs choose the correct branch for supported predicates, including false/error cases, with tests. |
| **FF-011 — Execution visibility and live updates** | Add run detail/history APIs and Channels wiring for authenticated per-tenant updates; keep polling/API as recoverable source of truth. | Authorized editor clients receive progress updates and can reconnect/reload run state safely. |
| **FF-012 — Hardening and MVP acceptance** | Add API/end-to-end tests, structured logs and correlation IDs, security review (especially outbound HTTP/SSRF and secret redaction), operational health/readiness checks, and deployment docs. | Acceptance flow works from workspace creation through editing, manual execution, HTTP/branch result, and history, with runbook evidence. |

### Sequencing notes

- Resolve database and migration state before adding execution schema so new migrations have a known baseline.
- Authentication and membership authorization must precede exposing workflow CRUD or execution APIs.
- Define typed graph and execution contracts before wiring the editor and worker; keep HTTP credentials separate from graph JSON.
- Treat outbound HTTP policy and secret redaction as MVP security requirements, not post-MVP polish.

## 12. File references index

- Project decision: [`docs/adr/ADR-001-monorepo.md`](adr/ADR-001-monorepo.md)
- Backend project/dependencies: [`backend/pyproject.toml`](../backend/pyproject.toml)
- Django settings: [`base.py`](../backend/config/settings/base.py), [`local.py`](../backend/config/settings/local.py), [`production.py`](../backend/config/settings/production.py), [`test.py`](../backend/config/settings/test.py)
- Backend routing and protocol entry points: [`config/urls.py`](../backend/config/urls.py), [`config/api/urls.py`](../backend/config/api/urls.py), [`config/api/v1/urls.py`](../backend/config/api/v1/urls.py), [`asgi.py`](../backend/config/asgi.py), [`wsgi.py`](../backend/config/wsgi.py)
- Organization and workflow domain: [`organizations/models.py`](../backend/modules/organizations/models.py), [`workflows/models.py`](../backend/modules/workflows/models.py), [`workflows/application/repositories.py`](../backend/modules/workflows/application/repositories.py)
- Existing tests: [`workflows/tests.py`](../backend/modules/workflows/tests.py), [`organizations/tests.py`](../backend/modules/organizations/tests.py)
- Frontend: [`frontend/frontend/package.json`](../frontend/frontend/package.json), [`src/main.tsx`](../frontend/frontend/src/main.tsx), [`src/App.tsx`](../frontend/frontend/src/App.tsx)

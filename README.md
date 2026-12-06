# FlowForge

A multi-tenant workflow automation platform. Teams can design a workflow graph
visually, version it with snapshots, run it, and inspect every node's output and
timing.

## Status: first-sprint MVP

Working today:

- Session auth with CSRF-protected mutations
- Organizations (tenants), memberships, and roles: Owner / Admin / Member
- Workflow CRUD, atomic full-graph save/load, versioned snapshots and atomic restore
- Visual editor based on React Flow with `manual_trigger`, `http_request`, and
  `condition` nodes
- Synchronous durable executions with per-node status, input/output, and timing
- Run history and snapshot preview/restore inside the editor

Planned, not wired in this sprint: Celery/Redis background workers,
WebSocket/Channels live updates, and hosted deployment.

## Tech stack

- Backend: Django + Django REST Framework, PostgreSQL, session auth, RBAC
- Frontend: Vite + React + TypeScript, React Router, TanStack Query, Axios,
  React Flow
- Tests: Django test runner against an in-memory SQLite test database
- Architecture decisions: [`docs/adr/`](docs/adr/)

## Quick start (local)

Prerequisites: Python 3.12+, Node 20+, and a running PostgreSQL instance.

### 1. Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Create `backend/.env`:

```dotenv
DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@127.0.0.1:5432/FlowForge
SECRET_KEY=replace-with-a-long-random-value
```

Apply migrations, seed the admin, and start the API:

```powershell
python manage.py migrate
python manage.py seed_admin
python manage.py runserver
```

The seeder is idempotent. Defaults:

- Username: `admin`
- Email: `admin@flowforge.local`
- Password: `Admin123!ChangeMe`

Change the password after the first login. To rotate the seeded password later:

```powershell
python manage.py seed_admin --reset-password
```

### 2. Frontend

```powershell
cd frontend/frontend
npm install
npm run dev
```

Open <http://127.0.0.1:5173>. The Vite dev server proxies `/api` and `/admin` to
`http://127.0.0.1:8000`.

## Build your first workflow

1. Sign in and open a workspace, or create one from the overview.
2. Choose **New workflow** and give it a name.
3. On the canvas, click **Add trigger** (or the palette's **Manual trigger**).
4. Add an **HTTP request**. Its default config calls
   `https://jsonplaceholder.typicode.com/todos/1`, which returns a sample todo.
5. Drag from the trigger's bottom handle to the HTTP node's top handle.
6. Click **Save graph**, then **Run now**.
7. Open the **Runs** tab to see each node's status, output, and duration.

To version the graph, save it first, then open **Snapshots** and choose
**Create snapshot**. You can preview a snapshot and restore it atomically.

Editor behavior worth knowing:

- **Run now** saves unsaved graph edits before starting, because execution uses
  the persisted graph.
- **Snapshot** is disabled while the graph has unsaved changes.
- **Restore** asks for confirmation and discards unsaved canvas changes.
- HTTP URLs must include `http://` or `https://`.

## Tests

```powershell
cd backend
$env:DJANGO_SETTINGS_MODULE = "config.settings.test"
python manage.py test modules.identity
python manage.py test modules.workflows
python manage.py test modules.executions
python manage.py test modules.organizations
```

Run each app separately: Python's unittest discovery does not support several
app labels that all expose a `tests` module. The `modules.organizations` suite
includes pre-existing Windows/Django-6 environment assertions that can fail
independently of application behavior.

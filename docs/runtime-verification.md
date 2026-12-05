# FF-002A — FlowForge Runtime and Database Verification

**Inspection date:** 2026-11-14  
**Scope:** Read-only verification following [FF-001 architecture audit](architecture-audit.md). No migrations or database writes were run. The configured PostgreSQL connection could not be established from this execution environment, so live PostgreSQL results are marked unknown rather than inferred from SQLite.

## Result labels

- **VERIFIED** — directly confirmed from source, a successful read-only query, or a safe local artifact inspection.
- **UNKNOWN** — could not be confirmed in this environment.
- **RECOMMENDATION** — suggested follow-up, not a statement of current behavior.

## 1. Active Django settings module

- **VERIFIED (default local invocation):** `backend/manage.py`, `backend/config/asgi.py`, and `backend/config/wsgi.py` each call `os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.local")`. Therefore standard local management/server startup selects `config.settings.local` unless the process already supplies a `DJANGO_SETTINGS_MODULE` override ([manage.py](../backend/manage.py#L8), [asgi.py](../backend/config/asgi.py#L10), [wsgi.py](../backend/config/wsgi.py#L10)).
- **UNKNOWN (currently running process):** The environment of any already-running Django process was not inspectable from this shell. An environment override could change its settings module.
- **VERIFIED:** `config.settings.test` is not selected by these entry points. It is not automatically selected by Django's test command unless separately set in the environment or command invocation.

## 2. Database backend and database name

- **VERIFIED (configured target):** The scheme parsed from `backend/.env` is `postgresql`, and the configured database name is `FlowForge`. All four settings modules build the default connection with `env.db("DATABASE_URL")` ([base.py](../backend/config/settings/base.py#L82), [local.py](../backend/config/settings/local.py#L82), [production.py](../backend/config/settings/production.py#L82), [test.py](../backend/config/settings/test.py#L82)). The connection string and credentials are not included in this report.
- **UNKNOWN (live connection):** A read-only connection attempt using the configured URL failed from this shell. No successful PostgreSQL session was established, so the actual connected backend, database name, server version, and current migration state cannot be confirmed here. Failure diagnostics were withheld to avoid exposing connection details.
- **VERIFIED (runtime tooling limitation):** The Linux Python available in this shell is Python 3.14 and does not have Django installed. `backend/.venv` contains a Windows `Scripts/python.exe`, which could not be launched from this WSL execution environment. Django management checks could not run in this shell.

## 3. Django system checks

- **UNKNOWN:** `manage.py check` and `manage.py check --database default` were not run successfully because Django is unavailable to the Linux interpreter and the Windows virtual-environment executable cannot be invoked from this shell.
- **UNKNOWN:** No claim is made that the live application passes or fails Django system checks. The static settings concerns below are independently verified from source.

## 4. Applied migrations and pending migration plan

- **UNKNOWN (PostgreSQL):** Applied migrations on PostgreSQL could not be read because no connection was established. `showmigrations` and `migrate --plan` were not run; no schema operation was attempted.
- **VERIFIED (checked-in migration files):** The source migration sequence is `workflows.0001_initial` → `organizations.0001_initial` → `workflows.0002_remove_organization_created_by_and_more` → `workflows.0003_initial` → `workflows.0004_workflownode_workflowedge` → `workflows.0005_alter_workflownode_configuration` → `workflows.0006_workflowedge_workflow_edge_no_self_loop`. The organization initial migration depends on the original workflow migration, and workflow migration 0002 depends on the organization migration ([workflow 0001](../backend/modules/workflows/migrations/0001_initial.py), [organization 0001](../backend/modules/organizations/migrations/0001_initial.py), [workflow 0002](../backend/modules/workflows/migrations/0002_remove_organization_created_by_and_more.py), [workflow 0003–0006](../backend/modules/workflows/migrations/)).
- **UNKNOWN:** A live pending migration plan cannot be derived from the checked-in chain alone. It depends on the PostgreSQL `django_migrations` table and current schema.

## 5. Model/migration drift

- **UNKNOWN (Django check):** `makemigrations --check --dry-run` was not run because Django is not importable in this execution environment. No migration files were created or changed.
- **VERIFIED (static review only):** The checked-in workflow migrations visibly include the model additions for workflow, nodes, edges, node configuration allowance, and the no-self-loop database constraint ([workflow models](../backend/modules/workflows/models.py), [migrations 0003–0006](../backend/modules/workflows/migrations/)). This source comparison is not equivalent to Django's migration autodetector and does not prove the absence of drift.
- **RECOMMENDATION:** Run `makemigrations --check --dry-run` using the project's supported Python/Django runtime before implementation. Review any proposed differences; do not generate migrations as part of this verification.

## 6. SQLite artifact comparison

The following was checked read-only using SQLite's `mode=ro` connection. These results describe only the files named in the table.

| Artifact | Verified tables/history | Relation to PostgreSQL |
|---|---|---|
| `backend/config/db.sqlite3` | Contains organization and membership tables. Its FlowForge migration records are `organizations.0001_initial`, `workflows.0001_initial`, and `workflows.0002_remove_organization_created_by_and_more`. It has no workflow, node, or edge tables and no records for workflow migrations 0003–0006. | **VERIFIED for this SQLite file only.** Does not prove PostgreSQL state. |
| `backend/db.sqlite3` | Contains Django built-in tables only; no organization/workflow migration records were found. | **VERIFIED for this SQLite file only.** Does not prove PostgreSQL state. |

- **VERIFIED:** Both SQLite artifacts differ from the complete checked-in workflow migration chain.
- **UNKNOWN:** Whether either SQLite database is used by a live process. Current settings source selects `DATABASE_URL`, not a declared SQLite fallback.
- **UNKNOWN:** Whether the configured PostgreSQL schema matches either SQLite file or the migration files. No PostgreSQL reads completed.

## 7. App registration issues

- **VERIFIED:** `config.settings.local` installs only Django built-ins plus `modules.organizations.apps.OrganizationsConfig` and `modules.workflows.apps.WorkflowsConfig` ([local settings](../backend/config/settings/local.py#L37)). The same project app list appears in base, production, and test settings.
- **VERIFIED:** `identity`, `executions`, `notifications`, and `health` are not registered in those settings. Their files are mostly placeholders; registering them is not necessary for this verification and was not attempted.
- **VERIFIED:** For those four unregistered apps, `AppConfig.name` is a bare package name (`identity`, `executions`, `notifications`, `health`) while the source packages are located at `modules.identity`, `modules.executions`, `modules.notifications`, and `modules.health` ([identity](../backend/modules/identity/apps.py), [executions](../backend/modules/executions/apps.py), [notifications](../backend/modules/notifications/apps.py), [health](../backend/modules/health/apps.py)). Their app labels should be corrected before registration; otherwise Django may not import the packages from the project layout.
- **UNKNOWN:** A Django app registry check could not run. The dotted-name issue is established by source/package layout, not by an executed system check.
- **RECOMMENDATION:** Do not add placeholder apps to `INSTALLED_APPS` until their app configuration and readiness have been reviewed.

## 8. Settings consistency and production configuration

- **VERIFIED:** `manage.py`, ASGI, and WSGI default to `config.settings.local`; `local.py` reads `backend/.env` because its `BASE_DIR` is the backend directory ([local.py](../backend/config/settings/local.py#L16), [manage.py](../backend/manage.py#L10)).
- **VERIFIED:** `base.py`, `production.py`, and `test.py` calculate `BASE_DIR` as `backend/config` and call `read_env(BASE_DIR / ".env")`, unlike `local.py`, which reads `backend/.env` ([base.py](../backend/config/settings/base.py#L16), [production.py](../backend/config/settings/production.py#L16), [test.py](../backend/config/settings/test.py#L16)). This creates inconsistent dotenv lookup paths across settings modules.
- **VERIFIED:** The settings modules repeat rather than inherit most configuration: app lists, middleware, database setup, templates, and security settings are duplicated. This increases the chance of environments drifting.
- **VERIFIED — production issue:** `config.settings.production` sets `DEBUG = True` and `ALLOWED_HOSTS = []` ([production.py](../backend/config/settings/production.py#L26)). This violates the expected production safety posture in the checked-in settings. External environment or deployment overrides are **UNKNOWN**; the module itself is unsafe if used as-is.
- **VERIFIED — test settings issue:** `config.settings.test` also sets `DEBUG = True`, has the same PostgreSQL `DATABASE_URL` configuration, and defines no test-specific database override ([test.py](../backend/config/settings/test.py#L26), [test.py](../backend/config/settings/test.py#L82)). The actual database used during tests is **UNKNOWN** because no Django test command was run and runtime overrides are unknown.

## 9. Risks and recommended corrections

1. **UNKNOWN — live PostgreSQL schema and migration state:** Do not generate or apply schema changes until the project owner runs read-only Django inspection in the same environment that can connect to the intended PostgreSQL database.
2. **VERIFIED — runtime mismatch in this shell:** The runtime needed to execute Django checks is unavailable here. Run checks using the configured project environment rather than substituting a different interpreter or database.
3. **VERIFIED — production settings unsafe as checked in:** Set production `DEBUG` off and provide explicit allowed hosts before deploying with this module. Keep secrets supplied externally and never print them.
4. **VERIFIED — settings path/config duplication:** Consolidate common settings or align dotenv paths so local, production, and test settings cannot silently read different files. Preserve environment-variable precedence and avoid committing secrets.
5. **VERIFIED — migration ownership transfer is nontrivial:** The organization migration uses state/database separation and content-type reassignment. Review the live PostgreSQL content types and migration records before considering any repair or migration operation.
6. **VERIFIED — unregistered app config names do not match package paths:** Correct these names only when a later feature requires the app; add each app with its tests and migrations intentionally.

## 10. Safe next-step implementation plan

All steps below are **RECOMMENDATIONS**. This report stops before FF-002B and performs no remediation.

1. From the project's configured development environment, confirm the exact `DJANGO_SETTINGS_MODULE` for the running process without printing environment variables wholesale.
2. Run Django system checks against the intended database and capture only sanitized output.
3. Use read-only commands: `showmigrations --database default`, `migrate --plan`, and `makemigrations --check --dry-run`. Do not run `migrate` or unqualified `makemigrations` during verification.
4. Through Django's configured connection, report only `connection.vendor`, `connection.settings_dict["NAME"]`, migration rows, and the presence of expected table names. Do not print the database URL or connection dictionary.
5. Compare PostgreSQL results with the checked-in migration chain and the SQLite-only evidence above. If history/schema differs, produce a recovery proposal and review it before any write.
6. After the runtime baseline is confirmed, separately address production settings safety and settings-path duplication, then begin feature implementation under a new authorized task.

### Commands for the connected project environment

These are suggested read-only checks; they were **not run successfully here**:

```sh
python manage.py check --database default
python manage.py showmigrations --database default
python manage.py migrate --plan
python manage.py makemigrations --check --dry-run
```

Do not share raw environment dumps or database connection strings when collecting results.

# ADR-002

## Title

Organization Membership API and the Tenant Authorization Boundary

## Status

Accepted — implemented on 2026-11-22 as ticket FF-003.

Builds on [ADR-001 — Use a Monorepo](ADR-001-monorepo.md).

## Context

FF-001/FF-002 left FlowForge with organization and workflow models, migrations,
and a versioned API skeleton, but every domain `urlpatterns` list except health
was empty. There was no authentication policy, no workspace management API, and
no place where "may this user touch this organization?" was decided. The
roadmap puts organization/membership ahead of workflow CRUD and execution so
that tenant isolation is established before those surfaces are exposed.

Constraints observed at implementation time:

- Django 6.1.3 is the backend framework; DRF was already declared but unused.
- `Organization` and `OrganizationMembership` (owner/admin/member) already exist
  with migrations, so this increment should not require schema changes.
- The frontend is still the Vite starter; the immediate API consumer will be
  tests and, later, a same-origin browser editor.
- DRF 3.17.x is incompatible with Django 6.1 (`django.utils.cache.cc_delim_re`
  was removed), so the resolved DRF version must be 3.18.3 or newer.

## Decision

1. **Use Django REST Framework for domain APIs.** Register `rest_framework` in
   `INSTALLED_APPS` and set project-wide defaults in `config/settings/base.py`:
   `SessionAuthentication` only, and `IsAuthenticated` as the default
   permission. Anonymous requests are rejected before any domain code runs.
2. **Put tenant and role checks in an application service, not in views.**
   `OrganizationService` accepts the acting user on every operation. It lists
   only organizations the caller belongs to, verifies membership before any
   read, and applies a role hierarchy (owner > admin > member) for mutations.
   Views remain thin: parse input, call the service, serialize the result.
3. **Define the MVP role policy explicitly.**
   - Creating an organization makes the creator its **owner** in the same
     transaction; owner role cannot be assigned, changed, or removed via API.
   - Owners add admins/members, change member/admin roles, and remove
     admins/members.
   - Admins add and remove members only.
   - Members may list organizations and members, but cannot mutate membership.
4. **Translate domain errors at the API boundary.** The service raises
   framework-neutral errors (`OrganizationNotFound`, `MembershipRequired`,
   `InsufficientRole`, `InvalidMembershipOperation`). A DRF view mixin maps
   them to 404/403/400 responses so service code does not build HTTP responses.
5. **Generate slugs in the service** with `django.utils.text.slugify` and a
   numeric suffix on collision; an explicit slug is still accepted and
   validated by the serializer. No new migration was introduced.
6. **Pin the compatible DRF line** (`>=3.18.3,<4`) in `pyproject.toml`,
   `requirements.txt`, and `uv.lock`.

### New API surface (under `/api/v1/organizations/`)

| Method | Path | Purpose |
|---|---|---|
| GET, POST | `/` | List my organizations; create one (creator becomes owner) |
| GET | `/<organization_id>/` | Read an organization I belong to |
| GET, POST | `/<organization_id>/members/` | List members; add a member/admin |
| PATCH, DELETE | `/<organization_id>/members/<user_id>/` | Change a role; remove a member |

## Alternatives considered

- **JWT/SimpleJWT from the start:** rejected for the MVP. The declared stack
  includes SimpleJWT, but the current consumer is a same-origin browser app;
  session auth avoids token storage/refresh work. Auth classes are centralized
  in settings and can be extended without touching service code.
- **Django-only views with `JsonResponse`:** rejected because DRF already
  provides serializers, authentication defaults, and consistent error
  rendering, and it is a declared project dependency.
- **Checking membership in each view with decorators:** rejected because the
  same rules will be needed by workflow and execution services; one service
  boundary avoids duplicated and drifting checks.
- **Allowing multiple owners:** deferred. The current API keeps one immutable
  owner per organization, which makes last-owner invariants trivial. Multi-owner
  support needs a separate decision and likely a database constraint.

## Consequences

### Positive

- Every organization/membership read and write is tenant-scoped and role-checked
  in one tested place before workflow APIs are exposed.
- Anonymous access, cross-tenant access, and role violations have explicit,
  tested HTTP responses (403/404/400).
- The organization models and migrations are unchanged, so no database repair
  or migration review is required for this increment.
- The service layer can be reused by workflow/execution features without
  importing DRF.

### Negative / follow-up work

- Session authentication depends on Django's session store and CSRF protection;
  API clients outside a browser will need a separate auth decision (JWT or
  token) in a future ADR before non-browser consumers are supported.
- `MemberSerializer` exposes username only; richer identity APIs are deferred.
- Slug collision handling is a read-then-write loop; a concurrent duplicate
  creation could still hit the database unique constraint and surface as a 500.
  A retry or database-level locking strategy is a later hardening item.
- DRF's browsable API is enabled by default; production may want to restrict
  renderers once a real client exists.
- PostgreSQL schema/live migration state from FF-002A remains unverified; these
  tests use isolated in-memory SQLite.

## Verification

- 20 new tests (10 application-service, 10 API) pass.
- Existing 13 workflow model/repository tests still pass (33 total green).
- `makemigrations --check --dry-run` reports no changes.
- Three pre-existing `DjangoFoundationSettingsTests` failures in
  `modules/organizations/tests.py` were observed before this work and are
  unrelated (Windows `asyncio._overlapped` load failure in subprocess probes,
  and a brittle Django-6 settings-dict equality assertion). They were not
  changed here.

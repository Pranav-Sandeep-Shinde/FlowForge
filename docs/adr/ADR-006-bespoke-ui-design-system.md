# ADR-006

## Title

Bespoke UI Design System and Editor Interaction Model

## Status

Accepted - implemented on 2026-12-05 (first-sprint MVP polish).

Builds on:

- [ADR-005 - MVP Execution Engine and SPA Frontend Integration](ADR-005-mvp-execution-engine-and-spa.md)

## Context

ADR-005 established the React SPA and the end-to-end product loop. The first
pass proved the contracts worked, but the UI was assembled from incidental
markup and default React Flow chrome. The sprint goal then shifted from
"functional" to "a polished, visually distinctive product that feels real to a
first-time user."

The constraints were:

- No design handoff, no component library, and no icon package in the project.
- The SPA must stay small and dependency-light; every added package increases
  install and upgrade cost.
- The workflow editor is the centerpiece: a node canvas, a node palette, and a
  configuration inspector must share one viewport without page-level scrolling.
- Workspace permissions are role-aware, so the same pages must render different
  controls for owner/admin/member without duplicating screens.
- The UI must degrade to a usable stacked layout on narrow screens.

## Decision

1. **Adopt a bespoke CSS design system instead of a component library.**
   - `src/styles.css` defines design tokens (color, radius, shadow, spacing,
     typography) and all component classes used by the app.
   - Components stay semantic and shared: `Button` styles via `.btn` variants,
     `.card`, `.field`, `.input`, `.tabs`, `.table`, `.badge`, overlays, etc.
   - No Tailwind, MUI, Chakra, shadcn, or equivalent was added. This keeps the
     bundle dependency-free and lets the visual language be product-specific
     rather than library-default.

2. **Ship a small custom SVG icon set.**
   - `src/components/Icons.tsx` exposes a typed `Icon` component and an
     `IconName` union.
   - Icons are inline SVG with `currentColor`, so they inherit tone classes and
     need no runtime icon dependency or font.
   - Unknown names fall back to a neutral glyph, so pages never crash on a typo.

3. **Use a shared overlay system for feedback and destructive actions.**
   - `ToastProvider`/`useToast` for success, error, and info messages.
   - `Modal` for create/rename/delete confirmations, with a typed-confirm variant
     for irreversible deletes.
   - `Drawer` for read-only previews (snapshot graph JSON) and long detail views.
   - Overlays close on scrim click and Escape, trap focus, and restore focus.

4. **Model the workflow editor as a three-pane application shell.**
   - `.editor-page` is a `100vh` flex column; the topbar is sticky and the body
     is a grid of palette, canvas, and inspector with `min-height: 0`, so only
     the inspector and canvas scroll internally.
   - React Flow uses a single custom node type, `workflowNode`
     (`src/components/flow/WorkflowNodeCard.tsx`), with a metadata registry
     (`nodeMeta`, `nodeSummary`) shared by the canvas, palette, and inspector.
   - Handles are typed and positioned by node kind: a default bottom source for
     triggers/requests, and labelled `true`/`false` source handles for
     conditions. Node summaries are derived from configuration instead of stored
     twice.
   - At ≤1024px the editor becomes a stacked layout (canvas, palette, inspector)
     and page scrolling is restored; at ≤760px action button labels collapse to
     icons.

5. **Keep role awareness in the UI, with the backend as the authority.**
   - Workspace pages compute the current member's role from the membership API
     and hide or disable owner/admin-only controls.
   - Every mutation still relies on server-side RBAC; the UI only prevents
     obvious dead ends. Permission failures surface as toasts.

6. **Standardize data flow through TanStack Query.**
   - Query keys are tenant/workflow scoped (`['org', id]`,
     `['workflow', orgId, workflowId]`, `['graph', ...]`, `['executions', ...]`,
     `['snapshots', ...]`).
   - Mutations invalidate the affected keys instead of hand-patching caches, so
     the graph, snapshot list, and run history stay consistent after atomic
     backend operations.
   - Graph edits are local React Flow state; the "dirty" indicator compares a
     serialized signature against the last saved payload. Saving remains an
     explicit full-replacement `PUT`.

7. **Formatting helpers live in `src/lib/format.ts`.**
   - Relative/absolute dates, durations, initials, deterministic tone colors,
     UUID generation, error normalization, and greetings are centralized so
     pages do not reimplement presentation logic.

8. **Make server-backed editor actions explicit about unsaved work.**
   - A run flushes unsaved canvas edits with the normal atomic graph save before
     starting execution, because the engine executes the persisted graph.
   - Snapshot creation is disabled while the graph is dirty, with a tooltip
     explaining that the graph must be saved first.
   - Restoring a snapshot opens a confirmation modal that states unsaved changes
     will be discarded, and shows the snapshot's node/edge counts and timestamp.

## Alternatives considered

- **Component library (MUI/Chakra/shadcn):** fastest for tables and forms, but
  adds a large dependency surface, a second styling system, and generic visuals.
  Rejected to keep the product visually distinct and the bundle lean.
- **Tailwind CSS:** strong utility workflow, but would still require a custom
  token layer and a build-pipeline addition; the existing CSS file already
  covers the component surface.
- **One large "editor" component with inline styles:** rejected; the palette,
  node card, inspector, runs, and snapshots share behavior and need stable
  class names for responsive rules and theming.
- **Client-side RBAC hiding as the security boundary:** rejected; hiding is
  UX-only and the API remains the enforcement point.
- **Optimistic cache patching after graph saves:** rejected for now; server
  responses are authoritative and full invalidation avoids drift when the
  backend normalizes ids or positions.

## Consequences

- The UI is visually cohesive and dependency-light, and the editor layout holds
  up on desktop and narrow windows.
- Custom CSS and hand-built overlays mean the team owns accessibility details
  (focus trapping, Escape handling, reduced motion) instead of inheriting them
  from a library; those behaviors are implemented in the shared components.
- New screens should reuse the token and component classes rather than introduce
  a parallel styling approach.
- React Flow 11 renders nodes with `visibility: hidden` until its
  `ResizeObserver` measurement runs. In a background/occluded tab this can be
  delayed, so the canvas may look empty until the tab is visible. This is a
  browser scheduling behavior, not a data or contract failure.

import { useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { useMutation, useQueries, useQuery, useQueryClient } from '@tanstack/react-query';
import { orgs, workflows } from '../api/endpoints';
import { Icon } from '../components/Icons';
import { Modal } from '../components/Modal';
import { useToast } from '../components/Toast';
import { errorMessage, formatDate, greeting, initials, toneFor } from '../lib/format';

export default function WorkspacesPage() {
  const qc = useQueryClient();
  const nav = useNavigate();
  const toast = useToast();
  const [searchParams, setSearchParams] = useSearchParams();
  const creating = searchParams.get('new') === '1';
  const [name, setName] = useState('');
  const [slug, setSlug] = useState('');

  const workspaces = useQuery({ queryKey: ['orgs'], queryFn: orgs.list });
  const workflowQueries = useQueries({
    queries: (workspaces.data ?? []).map((org) => ({
      queryKey: ['workflows', org.id],
      queryFn: () => workflows.list(org.id),
      staleTime: 30_000,
    })),
  });
  const totalWorkflows = workflowQueries.reduce((sum, query) => sum + (query.data?.length ?? 0), 0);
  const countsLoading = workflowQueries.some((query) => query.isLoading);

  const create = useMutation({
    mutationFn: () => orgs.create({ name: name.trim(), slug: slug.trim() || undefined }),
    onSuccess: async (org) => {
      toast.success('Workspace created', `${org.name} is ready to build in.`);
      setName('');
      setSlug('');
      setSearchParams({});
      await qc.invalidateQueries({ queryKey: ['orgs'] });
      nav(`/orgs/${org.id}`);
    },
    onError: (err: unknown) => toast.error('Could not create workspace', errorMessage(err, 'Please try again.')),
  });

  const openCreate = () => setSearchParams({ new: '1' });
  const closeCreate = () => {
    setSearchParams({});
    setName('');
    setSlug('');
    create.reset();
  };
  const submitCreate = () => {
    if (!name.trim() || create.isPending) return;
    create.mutate();
  };

  return (
    <div className="page">
      <header className="page-head">
        <div>
          <div className="eyebrow">{greeting()}</div>
          <h1 className="page-title">Your workspaces</h1>
          <p className="page-sub">
            Every workspace is a tenant: its own workflows, members, and durable run history. Pick one to jump back in,
            or start something new.
          </p>
        </div>
        <div className="toolbar">
          <button className="btn btn-primary" onClick={openCreate}>
            <Icon name="plus" size={16} /> New workspace
          </button>
        </div>
      </header>

      <div className="stat-grid">
        <div className="stat-card">
          <span className="stat-icon"><Icon name="layers" size={18} /></span>
          <div>
            <div className="stat-value">{workspaces.isLoading ? '—' : workspaces.data?.length ?? 0}</div>
            <div className="stat-label">Workspaces</div>
            <div className="stat-meta">Tenant-isolated environments</div>
          </div>
        </div>
        <div className="stat-card">
          <span className="stat-icon cyan"><Icon name="workflow" size={18} /></span>
          <div>
            <div className="stat-value">{countsLoading ? '—' : totalWorkflows}</div>
            <div className="stat-label">Workflows</div>
            <div className="stat-meta">Across every workspace</div>
          </div>
        </div>
        <div className="stat-card">
          <span className="stat-icon emerald"><Icon name="shield" size={18} /></span>
          <div>
            <div className="stat-value">3</div>
            <div className="stat-label">Access roles</div>
            <div className="stat-meta">Owner · Admin · Member</div>
          </div>
        </div>
      </div>

      <div className="home-grid">
        <div className="stack">
          <div className="section-head">
            <div>
              <div className="section-title">Workspaces</div>
              <div className="section-sub">Open a workspace to design workflows and manage your team.</div>
            </div>
            <span className="pill"><Icon name="layers" size={13} /> {workspaces.data?.length ?? 0} total</span>
          </div>

          {workspaces.isLoading && (
            <div className="workspace-grid">
              {[0, 1, 2].map((key) => (
                <div key={key} className="skeleton-card">
                  <div className="row" style={{ gap: 12 }}>
                    <div className="skeleton" style={{ width: 48, height: 48, borderRadius: 14 }} />
                    <div style={{ flex: 1 }}>
                      <div className="skeleton skeleton-line" style={{ width: '60%' }} />
                      <div className="skeleton skeleton-line" style={{ width: '35%', marginTop: 7 }} />
                    </div>
                  </div>
                  <div className="skeleton skeleton-line" style={{ width: '80%' }} />
                </div>
              ))}
            </div>
          )}

          {workspaces.isError && (
            <div className="alert alert-error">
              <Icon name="alert" size={16} />
              <span>Could not load your workspaces. Check that the API is running, then refresh.</span>
            </div>
          )}

          {!workspaces.isLoading && !workspaces.isError && (workspaces.data?.length ?? 0) === 0 && (
            <div className="empty">
              <span className="empty-icon"><Icon name="rocket" size={22} /></span>
              <div className="empty-title">Create your first workspace</div>
              <div className="empty-text">
                Workspaces keep workflows, members, and execution history separated, so teams can build without stepping on each other.
              </div>
              <button className="btn btn-primary" onClick={openCreate}>
                <Icon name="plus" size={15} /> New workspace
              </button>
            </div>
          )}

          {!workspaces.isLoading && (workspaces.data?.length ?? 0) > 0 && (
            <div className="workspace-grid">
              {workspaces.data!.map((org, index) => {
                const count = workflowQueries[index]?.data?.length;
                return (
                  <Link key={org.id} to={`/orgs/${org.id}`} className="workspace-card">
                    <div className="ws-top">
                      <span className={`avatar avatar-lg tone-${toneFor(org.id)}`}>{initials(org.name)}</span>
                      <div className="ws-title">
                        <strong>{org.name}</strong>
                        <span>/{org.slug}</span>
                      </div>
                      <Icon name="chevronRight" size={16} className="faint" />
                    </div>
                    <div className="ws-body">
                      <div className="ws-meta">
                        <span>{count === undefined ? 'Loading workflows…' : `${count} workflow${count === 1 ? '' : 's'}`}</span>
                        <span>Created {formatDate(org.created_at)}</span>
                      </div>
                      <span className="ws-open">Open <Icon name="chevronRight" size={13} /></span>
                    </div>
                    <span className="ws-shine" />
                  </Link>
                );
              })}
            </div>
          )}
        </div>

        <aside className="side-rail">
          <div className="card">
            <div className="card-head">
              <div>
                <div className="card-title">Get started</div>
                <div className="card-sub">Three steps to a running workflow</div>
              </div>
              <span className="live-pill"><span className="live-dot" /> MVP</span>
            </div>
            <div className="card-body">
              <div className="quick-list">
                <div className="quick-item">
                  <span className="quick-num">1</span>
                  <div>
                    <strong>Create a workspace</strong>
                    <p>The tenant boundary for workflows, members, and runs.</p>
                  </div>
                </div>
                <div className="quick-item">
                  <span className="quick-num">2</span>
                  <div>
                    <strong>Design the graph</strong>
                    <p>Add a manual trigger, an HTTP request, and connect them.</p>
                  </div>
                </div>
                <div className="quick-item">
                  <span className="quick-num">3</span>
                  <div>
                    <strong>Run and inspect</strong>
                    <p>Trigger a run, then read every node's output and timing.</p>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <div className="card">
            <div className="card-head"><div className="card-title">Built into this MVP</div></div>
            <div className="card-body stack">
              <div className="row" style={{ gap: 10, alignItems: 'flex-start' }}>
                <span className="stat-icon" style={{ width: 32, height: 32, borderRadius: 9 }}><Icon name="workflow" size={15} /></span>
                <div>
                  <div className="small" style={{ color: 'var(--text)', fontWeight: 700 }}>Visual graph editor</div>
                  <div className="small">Live node inspector and JSON configuration.</div>
                </div>
              </div>
              <div className="row" style={{ gap: 10, alignItems: 'flex-start' }}>
                <span className="stat-icon cyan" style={{ width: 32, height: 32, borderRadius: 9 }}><Icon name="camera" size={15} /></span>
                <div>
                  <div className="small" style={{ color: 'var(--text)', fontWeight: 700 }}>Atomic snapshots</div>
                  <div className="small">Version the graph, restore any point safely.</div>
                </div>
              </div>
              <div className="row" style={{ gap: 10, alignItems: 'flex-start' }}>
                <span className="stat-icon emerald" style={{ width: 32, height: 32, borderRadius: 9 }}><Icon name="shield" size={15} /></span>
                <div>
                  <div className="small" style={{ color: 'var(--text)', fontWeight: 700 }}>Tenant-scoped RBAC</div>
                  <div className="small">Owner, admin, and member checks on every mutation.</div>
                </div>
              </div>
            </div>
          </div>
        </aside>
      </div>

      <Modal
        open={creating}
        onClose={closeCreate}
        title="Create a workspace"
        eyebrow="New workspace"
        description="A workspace groups workflows, members, and run history under one tenant boundary."
        size="sm"
        footer={
          <>
            <button className="btn btn-ghost" onClick={closeCreate}>Cancel</button>
            <button className="btn btn-primary" onClick={submitCreate} disabled={!name.trim() || create.isPending}>
              {create.isPending ? <><span className="spin" /> Creating…</> : <><Icon name="plus" size={15} /> Create workspace</>}
            </button>
          </>
        }
      >
        {create.isError && (
          <div className="alert alert-error">
            <Icon name="alert" size={15} />
            <span>{errorMessage(create.error, 'Could not create workspace.')}</span>
          </div>
        )}
        <div className="field">
          <label htmlFor="ws-name">Workspace name</label>
          <input
            id="ws-name"
            className="input"
            autoFocus
            value={name}
            onChange={(event) => setName(event.target.value)}
            onKeyDown={(event) => { if (event.key === 'Enter') submitCreate(); }}
            placeholder="Acme Operations"
          />
        </div>
        <div className="field">
          <label htmlFor="ws-slug">Slug <span className="faint" style={{ fontWeight: 500 }}>(optional)</span></label>
          <input
            id="ws-slug"
            className="input mono"
            value={slug}
            onChange={(event) => setSlug(event.target.value)}
            onKeyDown={(event) => { if (event.key === 'Enter') submitCreate(); }}
            placeholder="acme-operations"
          />
          <div className="hint">Used as a stable identifier. Leave blank to generate one from the name.</div>
        </div>
      </Modal>
    </div>
  );
}

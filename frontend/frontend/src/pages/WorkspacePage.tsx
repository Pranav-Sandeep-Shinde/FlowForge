import { useEffect, useState, type FormEvent } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { auth, orgs, workflows } from '../api/endpoints';
import { Icon } from '../components/Icons';
import { Modal } from '../components/Modal';
import { RoleBadge } from '../components/StatusBadge';
import { useToast } from '../components/Toast';
import { errorMessage, formatDate, initials, toneFor } from '../lib/format';

type Tab = 'workflows' | 'members' | 'settings';

export default function WorkspacePage() {
  const { orgId } = useParams();
  const id = Number(orgId);
  const qc = useQueryClient();
  const nav = useNavigate();
  const toast = useToast();

  const [tab, setTab] = useState<Tab>('workflows');
  const [createOpen, setCreateOpen] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [deleteConfirm, setDeleteConfirm] = useState('');
  const [wfName, setWfName] = useState('');
  const [wfDesc, setWfDesc] = useState('');
  const [memberUsername, setMemberUsername] = useState('');
  const [memberRole, setMemberRole] = useState<'admin' | 'member'>('member');
  const [orgName, setOrgName] = useState('');

  const me = useQuery({ queryKey: ['me'], queryFn: auth.me, retry: false });
  const org = useQuery({ queryKey: ['org', id], queryFn: () => orgs.get(id), enabled: !!id });
  const members = useQuery({ queryKey: ['members', id], queryFn: () => orgs.members(id), enabled: !!id });
  const wfs = useQuery({ queryKey: ['workflows', id], queryFn: () => workflows.list(id), enabled: !!id });

  useEffect(() => {
    if (org.data?.name) setOrgName(org.data.name);
  }, [org.data?.name]);

  const myMembership = members.data?.find((member) => member.username === me.data?.username);
  const myRole = myMembership?.role;
  const isOwner = myRole === 'owner';

  const createWf = useMutation({
    mutationFn: () => workflows.create(id, { name: wfName.trim(), description: wfDesc.trim() }),
    onSuccess: async (wf) => {
      toast.success('Workflow created', 'Opening the graph editor…');
      setCreateOpen(false);
      setWfName('');
      setWfDesc('');
      await qc.invalidateQueries({ queryKey: ['workflows', id] });
      nav(`/orgs/${id}/workflows/${wf.id}`);
    },
    onError: (err: unknown) => toast.error('Could not create workflow', errorMessage(err, 'Please try again.')),
  });

  const addMember = useMutation({
    mutationFn: () => orgs.addMember(id, { username: memberUsername.trim(), role: memberRole }),
    onSuccess: async (membership) => {
      toast.success('Member added', `${membership.username} joined as ${membership.role}.`);
      setMemberUsername('');
      await qc.invalidateQueries({ queryKey: ['members', id] });
    },
    onError: (err: unknown) => toast.error('Could not add member', errorMessage(err, 'The user must already exist.')),
  });

  const removeMember = useMutation({
    mutationFn: (userId: number) => orgs.removeMember(id, userId),
    onSuccess: async () => {
      toast.success('Member removed');
      await qc.invalidateQueries({ queryKey: ['members', id] });
    },
    onError: (err: unknown) => toast.error('Could not remove member', errorMessage(err, 'Please try again.')),
  });

  const changeRole = useMutation({
    mutationFn: ({ userId, role }: { userId: number; role: 'admin' | 'member' }) => orgs.changeRole(id, userId, role),
    onSuccess: async (membership) => {
      toast.success('Role updated', `${membership.username} is now ${membership.role}.`);
      await qc.invalidateQueries({ queryKey: ['members', id] });
    },
    onError: (err: unknown) => toast.error('Could not change role', errorMessage(err, 'Please try again.')),
  });

  const updateOrg = useMutation({
    mutationFn: () => orgs.update(id, { name: orgName.trim() }),
    onSuccess: async (updated) => {
      toast.success('Workspace updated', `Renamed to ${updated.name}.`);
      await Promise.all([
        qc.invalidateQueries({ queryKey: ['org', id] }),
        qc.invalidateQueries({ queryKey: ['orgs'] }),
      ]);
    },
    onError: (err: unknown) => toast.error('Could not update workspace', errorMessage(err, 'Please try again.')),
  });

  const deleteOrg = useMutation({
    mutationFn: () => orgs.remove(id),
    onSuccess: async () => {
      toast.success('Workspace deleted');
      setDeleteOpen(false);
      await qc.invalidateQueries({ queryKey: ['orgs'] });
      nav('/');
    },
    onError: (err: unknown) => toast.error('Could not delete workspace', errorMessage(err, 'Only the owner can delete a workspace.')),
  });

  const submitCreate = (event: FormEvent) => {
    event.preventDefault();
    if (!wfName.trim() || createWf.isPending) return;
    createWf.mutate();
  };

  const submitMember = (event: FormEvent) => {
    event.preventDefault();
    if (!memberUsername.trim() || addMember.isPending) return;
    addMember.mutate();
  };

  return (
    <div className="page">
      <header className="page-head">
        <div>
          <div className="eyebrow">Workspace</div>
          <h1 className="page-title">{org.data?.name || 'Workspace'}</h1>
          <p className="page-sub">
            <span className="mono">{org.data ? `/${org.data.slug}` : '—'}</span>
            <span className="faint"> · </span>
            Manage workflows, teammates, and workspace settings.
          </p>
        </div>
        <div className="toolbar">
          <Link to="/" className="btn"><Icon name="arrowLeft" size={15} /> All workspaces</Link>
          <button className="btn btn-primary" onClick={() => setCreateOpen(true)}>
            <Icon name="plus" size={15} /> New workflow
          </button>
        </div>
      </header>

      <div className="stat-grid">
        <div className="stat-card">
          <span className="stat-icon"><Icon name="workflow" size={18} /></span>
          <div>
            <div className="stat-value">{wfs.isLoading ? '—' : wfs.data?.length ?? 0}</div>
            <div className="stat-label">Workflows</div>
            <div className="stat-meta">Designable automations</div>
          </div>
        </div>
        <div className="stat-card">
          <span className="stat-icon cyan"><Icon name="users" size={18} /></span>
          <div>
            <div className="stat-value">{members.isLoading ? '—' : members.data?.length ?? 0}</div>
            <div className="stat-label">Members</div>
            <div className="stat-meta">People with access</div>
          </div>
        </div>
        <div className="stat-card">
          <span className="stat-icon emerald"><Icon name="shield" size={18} /></span>
          <div>
            <div className="stat-value" style={{ fontSize: 18, textTransform: 'capitalize' }}>{myRole ?? '—'}</div>
            <div className="stat-label">Your role</div>
            <div className="stat-meta">Enforced on every mutation</div>
          </div>
        </div>
      </div>

      <div className="tabs" role="tablist" aria-label="Workspace sections">
        <button type="button" role="tab" aria-selected={tab === 'workflows'} className={`tab ${tab === 'workflows' ? 'active' : ''}`} onClick={() => setTab('workflows')}>
          <Icon name="workflow" size={14} /> Workflows <span className="tab-count">{wfs.data?.length ?? 0}</span>
        </button>
        <button type="button" role="tab" aria-selected={tab === 'members'} className={`tab ${tab === 'members' ? 'active' : ''}`} onClick={() => setTab('members')}>
          <Icon name="users" size={14} /> Members <span className="tab-count">{members.data?.length ?? 0}</span>
        </button>
        <button type="button" role="tab" aria-selected={tab === 'settings'} className={`tab ${tab === 'settings' ? 'active' : ''}`} onClick={() => setTab('settings')}>
          <Icon name="settings" size={14} /> Settings
        </button>
      </div>

      {org.isError && (
        <div className="alert alert-error">
          <Icon name="alert" size={16} />
          <span>Could not load this workspace. You may not have access, or it no longer exists.</span>
        </div>
      )}

      {tab === 'workflows' && (
        <section className="stack">
          <div className="section-head">
            <div>
              <div className="section-title">Workflows</div>
              <div className="section-sub">Open one to design its graph, snapshot versions, and run it.</div>
            </div>
            <button className="btn btn-sm" onClick={() => setCreateOpen(true)}><Icon name="plus" size={14} /> New workflow</button>
          </div>

          {wfs.isLoading && (
            <div className="workflow-grid">
              {[0, 1, 2].map((key) => (
                <div key={key} className="skeleton-card">
                  <div className="skeleton skeleton-line" style={{ width: '55%' }} />
                  <div className="skeleton skeleton-line" style={{ width: '85%' }} />
                  <div className="skeleton skeleton-line" style={{ width: '40%' }} />
                </div>
              ))}
            </div>
          )}

          {!wfs.isLoading && (wfs.data?.length ?? 0) === 0 && (
            <div className="empty">
              <span className="empty-icon"><Icon name="workflow" size={22} /></span>
              <div className="empty-title">No workflows yet</div>
              <div className="empty-text">Create your first workflow, then connect a manual trigger to an HTTP request in the visual editor.</div>
              <button className="btn btn-primary" onClick={() => setCreateOpen(true)}><Icon name="plus" size={15} /> New workflow</button>
            </div>
          )}

          {!wfs.isLoading && (wfs.data?.length ?? 0) > 0 && (
            <div className="workflow-grid">
              {wfs.data!.map((wf) => (
                <Link key={wf.id} to={`/orgs/${id}/workflows/${wf.id}`} className="workflow-card">
                  <div className="wf-top">
                    <span className="wf-icon"><Icon name="workflow" size={17} /></span>
                    <div className="wf-title">
                      <strong>{wf.name}</strong>
                      <span>Created {formatDate(wf.created_at)}</span>
                    </div>
                    <Icon name="chevronRight" size={15} className="faint" />
                  </div>
                  <p className="wf-desc">{wf.description || 'Open the editor to design this workflow.'}</p>
                  <div className="wf-foot">
                    <span className="wf-id">{wf.id.slice(0, 8)}</span>
                    <span className="small">Updated {formatDate(wf.updated_at)}</span>
                  </div>
                </Link>
              ))}
            </div>
          )}
        </section>
      )}

      {tab === 'members' && (
        <section className="stack">
          <div className="card">
            <div className="card-head">
              <div>
                <div className="card-title">Invite a teammate</div>
                <div className="card-sub">Add an existing account by username. Role checks are enforced server-side.</div>
              </div>
            </div>
            <div className="card-body">
              <form className="row" onSubmit={submitMember} style={{ gap: 10 }}>
                <div className="input-wrap" style={{ flex: 1 }}>
                  <span className="input-icon"><Icon name="user" size={15} /></span>
                  <input
                    className="input"
                    value={memberUsername}
                    onChange={(event) => setMemberUsername(event.target.value)}
                    placeholder="username"
                    aria-label="Username to add"
                  />
                </div>
                <select
                  className="select"
                  style={{ width: 140 }}
                  value={memberRole}
                  onChange={(event) => setMemberRole(event.target.value as 'admin' | 'member')}
                  aria-label="Member role"
                >
                  <option value="member">Member</option>
                  <option value="admin">Admin</option>
                </select>
                <button className="btn btn-primary" type="submit" disabled={!memberUsername.trim() || addMember.isPending}>
                  {addMember.isPending ? <><span className="spin" /> Adding…</> : <><Icon name="plus" size={15} /> Add</>}
                </button>
              </form>
            </div>
          </div>

          <div className="card">
            <div className="card-head">
              <div className="card-title">Members</div>
              <span className="pill">{members.data?.length ?? 0} total</span>
            </div>
            <div className="table-wrap">
              <table className="table">
                <thead>
                  <tr>
                    <th>Member</th>
                    <th>Role</th>
                    <th>Joined</th>
                    <th style={{ textAlign: 'right' }}>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {(members.data ?? []).map((member) => (
                    <tr key={member.id}>
                      <td>
                        <div className="member-cell">
                          <span className={`avatar avatar-sm tone-${toneFor(member.username)}`}>{initials(member.username)}</span>
                          <div className="member-copy">
                            <strong>{member.username}{member.username === me.data?.username ? ' (you)' : ''}</strong>
                            <span>User #{member.user_id}</span>
                          </div>
                        </div>
                      </td>
                      <td>
                        {member.role === 'owner' ? (
                          <RoleBadge role={member.role} />
                        ) : (
                          <select
                            className="select role-select"
                            value={member.role}
                            onChange={(event) => changeRole.mutate({ userId: member.user_id, role: event.target.value as 'admin' | 'member' })}
                            disabled={changeRole.isPending}
                            aria-label={`Role for ${member.username}`}
                          >
                            <option value="member">member</option>
                            <option value="admin">admin</option>
                          </select>
                        )}
                      </td>
                      <td className="small">{formatDate(member.joined_at)}</td>
                      <td>
                        <div className="row-actions">
                          {member.role !== 'owner' && (
                            <button
                              className="icon-btn danger"
                              aria-label={`Remove ${member.username}`}
                              onClick={() => removeMember.mutate(member.user_id)}
                              disabled={removeMember.isPending}
                            >
                              <Icon name="trash" size={16} />
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {!members.isLoading && (members.data?.length ?? 0) === 0 && (
              <div className="card-body"><div className="muted">No members found.</div></div>
            )}
          </div>
        </section>
      )}

      {tab === 'settings' && (
        <section className="stack">
          <div className="card">
            <div className="card-head">
              <div>
                <div className="card-title">Workspace details</div>
                <div className="card-sub">Rename the workspace. The slug stays stable for URLs and API calls.</div>
              </div>
            </div>
            <div className="card-body stack">
              <div className="form-grid">
                <div className="field">
                  <label htmlFor="org-name">Name</label>
                  <input id="org-name" className="input" value={orgName} onChange={(event) => setOrgName(event.target.value)} />
                </div>
                <div className="field">
                  <label htmlFor="org-slug">Slug</label>
                  <input id="org-slug" className="input mono" value={org.data?.slug ?? ''} readOnly disabled />
                  <div className="hint">Slug changes are not enabled in this release.</div>
                </div>
              </div>
              <div className="row">
                <button
                  className="btn btn-primary"
                  onClick={() => updateOrg.mutate()}
                  disabled={!orgName.trim() || orgName.trim() === org.data?.name || updateOrg.isPending}
                >
                  {updateOrg.isPending ? <><span className="spin" /> Saving…</> : <><Icon name="save" size={15} /> Save changes</>}
                </button>
              </div>
            </div>
          </div>

          <div className="card">
            <div className="card-head">
              <div>
                <div className="card-title">Roles & permissions</div>
                <div className="card-sub">A quick reference for who can do what inside this workspace.</div>
              </div>
            </div>
            <div className="card-body">
              <div className="role-grid">
                <div className="role-card">
                  <strong>Owner</strong>
                  <p>Full control of the workspace.</p>
                  <ul>
                    <li>Manage members and roles</li>
                    <li>Create and delete workflows</li>
                    <li>Delete the workspace</li>
                  </ul>
                </div>
                <div className="role-card">
                  <strong>Admin</strong>
                  <p>Runs the day-to-day automations.</p>
                  <ul>
                    <li>Add members</li>
                    <li>Create and edit workflows</li>
                    <li>Trigger runs and snapshots</li>
                  </ul>
                </div>
                <div className="role-card">
                  <strong>Member</strong>
                  <p>Read and run what exists.</p>
                  <ul>
                    <li>View workflows and graphs</li>
                    <li>Inspect execution history</li>
                    <li>No structural mutations</li>
                  </ul>
                </div>
              </div>
            </div>
          </div>

          <div className="card danger-zone">
            <div className="card-head">
              <div>
                <div className="card-title">Danger zone</div>
                <div className="card-sub">Deleting a workspace permanently removes its workflows, members, and runs.</div>
              </div>
              <span className="badge danger">Irreversible</span>
            </div>
            <div className="card-body">
              <div className="danger-row">
                <div>
                  <div style={{ fontWeight: 700 }}>Delete this workspace</div>
                  <div className="small">{isOwner ? 'This cannot be undone.' : 'Only the workspace owner can delete it.'}</div>
                </div>
                <button className="btn btn-danger" disabled={!isOwner} onClick={() => setDeleteOpen(true)}>
                  <Icon name="trash" size={15} /> Delete workspace
                </button>
              </div>
            </div>
          </div>
        </section>
      )}

      <Modal
        open={createOpen}
        onClose={() => { setCreateOpen(false); setWfName(''); setWfDesc(''); createWf.reset(); }}
        title="Create a workflow"
        eyebrow="New workflow"
        description="Give it a name, then design the graph in the visual editor."
        footer={
          <>
            <button className="btn btn-ghost" onClick={() => { setCreateOpen(false); setWfName(''); setWfDesc(''); createWf.reset(); }}>Cancel</button>
            <button className="btn btn-primary" onClick={() => createWf.mutate()} disabled={!wfName.trim() || createWf.isPending}>
              {createWf.isPending ? <><span className="spin" /> Creating…</> : <><Icon name="plus" size={15} /> Create &amp; open</>}
            </button>
          </>
        }
      >
        {createWf.isError && (
          <div className="alert alert-error"><Icon name="alert" size={15} /><span>{errorMessage(createWf.error, 'Could not create workflow.')}</span></div>
        )}
        <form onSubmit={submitCreate} className="stack">
          <div className="field">
            <label htmlFor="wf-name">Name</label>
            <input id="wf-name" className="input" autoFocus value={wfName} onChange={(event) => setWfName(event.target.value)} placeholder="Lead intake" />
          </div>
          <div className="field">
            <label htmlFor="wf-desc">Description <span className="faint" style={{ fontWeight: 500 }}>(optional)</span></label>
            <textarea id="wf-desc" className="input" rows={3} value={wfDesc} onChange={(event) => setWfDesc(event.target.value)} placeholder="What this workflow does" />
          </div>
          <button type="submit" hidden />
        </form>
      </Modal>

      <Modal
        open={deleteOpen}
        onClose={() => { setDeleteOpen(false); setDeleteConfirm(''); }}
        title="Delete workspace"
        eyebrow="Danger zone"
        description="This permanently removes the workspace, its workflows, members, and execution history."
        tone="danger"
        size="sm"
        footer={
          <>
            <button className="btn btn-ghost" onClick={() => { setDeleteOpen(false); setDeleteConfirm(''); }}>Cancel</button>
            <button
              className="btn btn-danger"
              onClick={() => deleteOrg.mutate()}
              disabled={deleteConfirm !== org.data?.name || deleteOrg.isPending}
            >
              {deleteOrg.isPending ? <><span className="spin" /> Deleting…</> : <><Icon name="trash" size={15} /> Delete workspace</>}
            </button>
          </>
        }
      >
        <div className="alert alert-error">
          <Icon name="alert" size={15} />
          <span>All data in <strong>{org.data?.name}</strong> will be destroyed. Type the workspace name to confirm.</span>
        </div>
        <div className="field">
          <label htmlFor="delete-confirm">Workspace name</label>
          <input
            id="delete-confirm"
            className="input"
            value={deleteConfirm}
            onChange={(event) => setDeleteConfirm(event.target.value)}
            placeholder={org.data?.name ?? ''}
          />
        </div>
      </Modal>
    </div>
  );
}

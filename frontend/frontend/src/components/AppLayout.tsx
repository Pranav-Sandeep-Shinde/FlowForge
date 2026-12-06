import { useEffect, useState } from 'react';
import { Link, Navigate, Outlet, useLocation } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { auth, orgs } from '../api/endpoints';
import { Icon } from './Icons';
import { initials, toneFor } from '../lib/format';

export function AppLayout() {
  const qc = useQueryClient();
  const location = useLocation();
  const [menuOpen, setMenuOpen] = useState(false);
  const me = useQuery({ queryKey: ['me'], queryFn: auth.me, retry: false });
  const workspaces = useQuery({ queryKey: ['orgs'], queryFn: orgs.list, enabled: !!me.data });
  const logout = useMutation({
    mutationFn: auth.logout,
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ['me'] });
      await qc.clear();
    },
  });

  useEffect(() => {
    setMenuOpen(false);
  }, [location.pathname]);

  if (me.isLoading) {
    return (
      <div className="auth-shell">
        <div className="auth-visual" />
        <div className="auth-form-side">
          <div className="loading-inline"><span className="spinner" /> Loading FlowForge…</div>
        </div>
      </div>
    );
  }
  if (me.isError || !me.data) return <Navigate to="/login" replace />;

  const orgMatch = location.pathname.match(/^\/orgs\/(\d+)/);
  const activeOrgId = orgMatch ? Number(orgMatch[1]) : null;
  const activeOrg = workspaces.data?.find((workspace) => workspace.id === activeOrgId) ?? null;
  const recent = workspaces.data?.slice(0, 5) ?? [];

  const nav = [
    { to: '/', label: 'Overview', icon: 'grid' as const },
    ...(activeOrg ? [{ to: `/orgs/${activeOrg.id}`, label: 'This workspace', icon: 'layers' as const }] : []),
  ];

  return (
    <div className="app-shell">
      {menuOpen && <div className="sidebar-scrim" onClick={() => setMenuOpen(false)} />}
      <aside className={`sidebar ${menuOpen ? 'open' : ''}`}>
        <Link to="/" className="brand" aria-label="FlowForge home">
          <span className="brand-mark"><Icon name="bolt" size={19} /></span>
          <span className="brand-word">FlowForge <span className="brand-beta">MVP</span></span>
        </Link>

        <div>
          <div className="sidebar-label">Workspace</div>
          <Link to={activeOrg ? `/orgs/${activeOrg.id}` : '/'} className="switcher">
            <span className={`switcher-avatar tone-${activeOrg ? toneFor(activeOrg.id) : 'indigo'}`}>
              {activeOrg ? initials(activeOrg.name) : <Icon name="layers" size={16} />}
            </span>
            <span className="switcher-copy">
              <span>Current</span>
              <strong>{activeOrg ? activeOrg.name : 'All workspaces'}</strong>
            </span>
            <Icon name="chevronDown" size={15} className="switcher-chevron" />
          </Link>
        </div>

        <div>
          <div className="sidebar-label">Platform</div>
          <nav className="side-nav">
            {nav.map((item) => (
              <Link
                key={`${item.to}-${item.label}`}
                to={item.to}
                className={`nav-item ${location.pathname === item.to ? 'active' : ''}`}
              >
                <span className="nav-icon"><Icon name={item.icon} size={17} /></span>
                <span className="nav-text">{item.label}</span>
              </Link>
            ))}
            <Link to="/?new=1" className="nav-item">
              <span className="nav-icon"><Icon name="plus" size={17} /></span>
              <span className="nav-text">New workspace</span>
            </Link>
          </nav>
        </div>

        <div style={{ minHeight: 0 }}>
          <div className="sidebar-label">Recent</div>
          <div className="recent-list">
            {recent.map((workspace) => (
              <Link
                key={workspace.id}
                to={`/orgs/${workspace.id}`}
                className={`recent-item ${activeOrgId === workspace.id ? 'active' : ''}`}
              >
                <span className={`recent-dot tone-${toneFor(workspace.id)}`} style={{ background: 'currentColor' }} />
                <span>{workspace.name}</span>
              </Link>
            ))}
            {workspaces.isLoading && <span className="recent-item"><span className="skeleton" style={{ width: 12, height: 12, borderRadius: 4 }} /> Loading…</span>}
            {!workspaces.isLoading && recent.length === 0 && (
              <Link to="/?new=1" className="recent-item"><Icon name="plus" size={13} /> Create your first</Link>
            )}
          </div>
        </div>

        <div className="side-footer">
          <div className="user-card">
            <span className={`avatar avatar-md tone-${toneFor(me.data.username)}`}>{initials(me.data.username)}</span>
            <span className="user-copy">
              <strong>{me.data.username}</strong>
              <span>{me.data.email || 'Signed in'}</span>
            </span>
            <span className="live-dot" title="Session active" />
          </div>
          <button className="sidebar-signout" onClick={() => logout.mutate()} disabled={logout.isPending}>
            <Icon name="logout" size={15} />
            {logout.isPending ? 'Signing out…' : 'Sign out'}
          </button>
        </div>
      </aside>

      <main className="main">
        <div className="mobile-bar">
          <button className="icon-btn" onClick={() => setMenuOpen(true)} aria-label="Open navigation">
            <Icon name="menu" size={19} />
          </button>
          <Link to="/" className="mobile-brand">
            <span className="brand-mark"><Icon name="bolt" size={15} /></span>
            FlowForge
          </Link>
          <span className={`avatar avatar-sm tone-${toneFor(me.data.username)}`}>{initials(me.data.username)}</span>
        </div>
        <Outlet />
      </main>
    </div>
  );
}

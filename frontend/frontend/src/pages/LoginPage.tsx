import { useState, type FormEvent } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Navigate } from 'react-router-dom';
import { auth } from '../api/endpoints';
import { Icon } from '../components/Icons';
import { errorMessage } from '../lib/format';

export default function LoginPage() {
  const qc = useQueryClient();
  const me = useQuery({ queryKey: ['me'], queryFn: auth.me, retry: false });
  const [mode, setMode] = useState<'login' | 'register'>('login');
  const [username, setUsername] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');

  const login = useMutation({
    mutationFn: () => auth.csrf().then(() => auth.login({ username, password })),
    onSuccess: async (user) => {
      setError('');
      qc.setQueryData(['me'], user);
      await qc.invalidateQueries({ queryKey: ['orgs'] });
    },
    onError: (err: unknown) => setError(errorMessage(err, 'Login failed. Check your credentials.')),
  });
  const register = useMutation({
    mutationFn: () => auth.csrf().then(() => auth.register({ username, email, password })),
    onSuccess: async (user) => {
      setError('');
      qc.setQueryData(['me'], user);
      await auth.csrf();
      await qc.invalidateQueries({ queryKey: ['me'] });
      await qc.invalidateQueries({ queryKey: ['orgs'] });
    },
    onError: (err: unknown) => setError(errorMessage(err, 'Registration failed.')),
  });

  if (me.data) return <Navigate to="/" replace />;

  const busy = login.isPending || register.isPending;

  const submit = (event: FormEvent) => {
    event.preventDefault();
    if (!username.trim() || !password) return;
    setError('');
    if (mode === 'login') login.mutate();
    else register.mutate();
  };

  const switchMode = (next: 'login' | 'register') => {
    setMode(next);
    setError('');
  };

  return (
    <div className="auth-shell">
      <section className="auth-visual">
        <div className="auth-visual-inner">
          <div className="auth-brand">
            <span className="brand-mark"><Icon name="bolt" size={20} /></span>
            <span className="brand-word">FlowForge <span className="brand-beta">MVP</span></span>
          </div>

          <div>
            <span className="auth-kicker"><Icon name="sparkles" size={12} /> Workflow automation, forged</span>
            <h1 className="auth-headline" style={{ marginTop: 16 }}>
              Ship the automation<br />your team keeps <em>postponing</em>.
            </h1>
            <p className="auth-lede" style={{ marginTop: 14 }}>
              Design graphs visually, version every change, and run workflows with a durable execution trail — all inside your workspace.
            </p>
          </div>

          <div className="auth-features">
            <div className="auth-feature"><span className="auth-feature-icon"><Icon name="workflow" size={14} /></span> Visual graph editor with live node inspection</div>
            <div className="auth-feature"><span className="auth-feature-icon"><Icon name="camera" size={14} /></span> Snapshot and restore any workflow version</div>
            <div className="auth-feature"><span className="auth-feature-icon"><Icon name="shield" size={14} /></span> Tenant-scoped RBAC on every mutation</div>
          </div>

          <div className="auth-flow" aria-hidden="true">
            <svg className="auth-flow-lines" viewBox="0 0 400 150" preserveAspectRatio="none">
              <path d="M48 30 C 90 30, 100 95, 148 95" />
              <path d="M312 32 C 280 32, 286 112, 250 118" />
              <path d="M176 95 C 200 95, 210 118, 246 120" />
            </svg>
            <div className="auth-float-node n1">
              <span className="fn-icon" style={{ background: 'rgba(245,158,11,.18)', color: '#fbbf24' }}><Icon name="bolt" size={13} /></span>
              Manual trigger
            </div>
            <div className="auth-float-node n2">
              <span className="fn-icon" style={{ background: 'rgba(34,211,238,.16)', color: '#67e8f9' }}><Icon name="globe" size={13} /></span>
              HTTP request
            </div>
            <div className="auth-float-node n3">
              <span className="fn-icon" style={{ background: 'rgba(167,139,250,.18)', color: '#c4b5fd' }}><Icon name="branch" size={13} /></span>
              Condition
            </div>
            <div className="auth-float-node n4">
              <span className="fn-icon" style={{ background: 'rgba(52,211,153,.16)', color: '#6ee7b7' }}><Icon name="check" size={13} /></span>
              Run succeeded
            </div>
          </div>
        </div>
      </section>

      <section className="auth-form-side">
        <div className="auth-card">
          <div className="auth-mobile-brand">
            <span className="brand-mark" style={{ background: 'linear-gradient(140deg,#7c93ff,#4f6df5 55%,#384fc9)' }}><Icon name="bolt" size={17} color="#fff" /></span>
            <span style={{ fontWeight: 800, fontSize: 18 }}>FlowForge</span>
          </div>

          <div className="eyebrow">{mode === 'login' ? 'Welcome back' : 'Start building'}</div>
          <h1 className="auth-title">{mode === 'login' ? 'Sign in to your workspace' : 'Create your account'}</h1>
          <p className="auth-sub">
            {mode === 'login'
              ? 'Continue designing and running your team’s automations.'
              : 'One account. Every workspace you create or join.'}
          </p>

          <div className="segmented" role="tablist" aria-label="Authentication mode">
            <button type="button" role="tab" aria-selected={mode === 'login'} className={`segment ${mode === 'login' ? 'active' : ''}`} onClick={() => switchMode('login')}>Sign in</button>
            <button type="button" role="tab" aria-selected={mode === 'register'} className={`segment ${mode === 'register' ? 'active' : ''}`} onClick={() => switchMode('register')}>Create account</button>
          </div>

          <form className="auth-form" onSubmit={submit}>
            {error && (
              <div className="alert alert-error" role="alert">
                <Icon name="alert" size={15} />
                <span>{error}</span>
              </div>
            )}

            <div className="field">
              <label htmlFor="username">Username</label>
              <div className="input-wrap">
                <span className="input-icon"><Icon name="user" size={16} /></span>
                <input id="username" className="input" value={username} onChange={(event) => setUsername(event.target.value)} placeholder="yourname" autoComplete="username" autoFocus />
              </div>
            </div>

            {mode === 'register' && (
              <div className="field">
                <label htmlFor="email">Email <span className="faint" style={{ fontWeight: 500 }}>(optional)</span></label>
                <div className="input-wrap">
                  <span className="input-icon"><Icon name="mail" size={16} /></span>
                  <input id="email" className="input" type="email" value={email} onChange={(event) => setEmail(event.target.value)} placeholder="you@company.com" autoComplete="email" />
                </div>
              </div>
            )}

            <div className="field">
              <label htmlFor="password">Password</label>
              <div className="password-wrap">
                <input
                  id="password"
                  className="input"
                  type={showPassword ? 'text' : 'password'}
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  placeholder={mode === 'register' ? 'At least 8 characters' : '••••••••'}
                  autoComplete={mode === 'login' ? 'current-password' : 'new-password'}
                />
                <button type="button" className="password-toggle" onClick={() => setShowPassword((value) => !value)} aria-label={showPassword ? 'Hide password' : 'Show password'}>
                  <Icon name={showPassword ? 'eyeOff' : 'eye'} size={16} />
                </button>
              </div>
            </div>

            <button className="btn btn-primary btn-lg btn-block" type="submit" disabled={busy || !username.trim() || !password}>
              {busy ? <><span className="spin" /> {mode === 'login' ? 'Signing in…' : 'Creating account…'}</> : <>{mode === 'login' ? 'Sign in' : 'Create account'} <Icon name="chevronRight" size={16} /></>}
            </button>
          </form>

          <div className="demo-note">
            <Icon name="info" size={14} />
            <span>First run? Seed the local admin with <span className="mono">python manage.py seed_admin</span>, then sign in with those credentials.</span>
          </div>

          <div className="auth-foot">
            <Icon name="lock" size={12} /> Session secured with CSRF protection
          </div>
        </div>
      </section>
    </div>
  );
}

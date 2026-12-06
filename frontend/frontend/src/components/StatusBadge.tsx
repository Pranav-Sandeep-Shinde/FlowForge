type Tone = 'success' | 'danger' | 'warn' | 'info' | 'neutral';

function toneFor(status?: string): Tone {
  const value = (status || '').toLowerCase();
  if (['succeeded', 'success', 'completed', 'active', 'ready'].includes(value)) return 'success';
  if (['failed', 'error', 'rejected'].includes(value)) return 'danger';
  if (['running', 'queued', 'pending', 'waiting'].includes(value)) return 'warn';
  if (['info', 'draft'].includes(value)) return 'info';
  return 'neutral';
}

export function StatusBadge({ status, label }: { status?: string; label?: string }) {
  const tone = toneFor(status);
  const text = label ?? status ?? 'unknown';
  return (
    <span className={`status status-${tone}`}>
      <span className="status-dot" />
      {text}
    </span>
  );
}

export function RoleBadge({ role }: { role: string }) {
  const tone = role === 'owner' ? 'warn' : role === 'admin' ? 'info' : 'neutral';
  return <span className={`status status-${tone} status-role`}>{role}</span>;
}

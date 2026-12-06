import { memo } from 'react';
import { Handle, Position, type NodeProps } from 'reactflow';
import { Icon, type IconName } from '../Icons';

export type WorkflowNodeData = {
  label: string;
  node_type: string;
  config: Record<string, any>;
  runStatus?: string;
};

export const NODE_META: Record<string, { icon: IconName; tone: string; label: string; blurb: string }> = {
  manual_trigger: {
    icon: 'bolt',
    tone: 'amber',
    label: 'Manual trigger',
    blurb: 'Starts the workflow with a payload',
  },
  http_request: {
    icon: 'globe',
    tone: 'cyan',
    label: 'HTTP request',
    blurb: 'Calls an external API endpoint',
  },
  condition: {
    icon: 'branch',
    tone: 'violet',
    label: 'Condition',
    blurb: 'Routes the run down a true or false path',
  },
};

export function nodeMeta(type: string) {
  return NODE_META[type] ?? { icon: 'circle' as IconName, tone: 'slate', label: type, blurb: 'Custom node' };
}

export function nodeSummary(type: string, config: Record<string, any>): string {
  if (type === 'http_request') {
    const method = String(config?.method || 'GET').toUpperCase();
    const url = String(config?.url || '');
    if (!url) return 'No endpoint configured';
    try {
      return `${method} ${new URL(url).host}`;
    } catch {
      return `${method} ${url}`;
    }
  }
  if (type === 'condition') {
    const left = config?.left;
    const leftLabel = left && typeof left === 'object' ? left.from ?? left.path ?? 'value' : left ?? 'value';
    return `${leftLabel} ${config?.operator || 'equals'} ${config?.right ?? '…'}`;
  }
  if (type === 'manual_trigger') {
    return 'Runs on demand with your input';
  }
  return 'Configure this node';
}

function WorkflowNodeCard({ data, selected }: NodeProps<WorkflowNodeData>) {
  const meta = nodeMeta(data.node_type);
  const summary = nodeSummary(data.node_type, data.config || {});
  const runStatus = (data.runStatus || '').toLowerCase();
  const isCondition = data.node_type === 'condition';

  return (
    <div className={`flow-node flow-node-${meta.tone} ${selected ? 'is-selected' : ''} ${runStatus ? `run-${runStatus}` : ''}`}>
      <Handle type="target" position={Position.Top} className="flow-handle flow-handle-in" />
      <div className="flow-node-head">
        <span className="flow-node-icon"><Icon name={meta.icon} size={16} /></span>
        <span className="flow-node-type">{meta.label}</span>
        {runStatus && <span className={`flow-run-dot run-${runStatus}`} title={runStatus} />}
      </div>
      <div className="flow-node-title">{data.label || meta.label}</div>
      <div className="flow-node-summary">{summary}</div>
      {isCondition ? (
        <>
          <Handle id="true" type="source" position={Position.Bottom} className="flow-handle flow-handle-out flow-handle-true" style={{ left: '32%' }} />
          <Handle id="false" type="source" position={Position.Bottom} className="flow-handle flow-handle-out flow-handle-false" style={{ left: '68%' }} />
          <span className="flow-handle-label flow-handle-label-true">true</span>
          <span className="flow-handle-label flow-handle-label-false">false</span>
        </>
      ) : (
        <Handle type="source" position={Position.Bottom} className="flow-handle flow-handle-out" />
      )}
    </div>
  );
}

export const nodeTypes = { workflowNode: memo(WorkflowNodeCard) };

import api from './client';
import type { User, Organization, Membership, Workflow, WorkflowGraph, WorkflowSnapshot, WorkflowExecution } from '../types';

export const auth = {
  csrf: () => api.get('/identity/csrf/'),
  me: () => api.get<User>('/identity/me/').then(r => r.data),
  login: (data: { username: string; password: string }) => api.post<User>('/identity/login/', data).then(r => r.data),
  register: (data: { username: string; email?: string; password: string }) => api.post<User>('/identity/register/', data).then(r => r.data),
  logout: () => api.post('/identity/logout/').then(() => undefined),
};

export const orgs = {
  list: () => api.get<Organization[]>('/organizations/').then(r => r.data),
  create: (data: { name: string; slug?: string }) => api.post<Organization>('/organizations/', data).then(r => r.data),
  get: (id: number) => api.get<Organization>(`/organizations/${id}/`).then(r => r.data),
  update: (id: number, data: { name?: string; slug?: string }) => api.patch<Organization>(`/organizations/${id}/`, data).then(r => r.data),
  remove: (id: number) => api.delete(`/organizations/${id}/`).then(() => undefined),
  members: (id: number) => api.get<Membership[]>(`/organizations/${id}/members/`).then(r => r.data),
  addMember: (id: number, data: { user_id?: number; username?: string; role: 'admin' | 'member' }) => api.post<Membership>(`/organizations/${id}/members/`, data).then(r => r.data),
  changeRole: (id: number, userId: number, role: 'admin' | 'member') => api.patch<Membership>(`/organizations/${id}/members/${userId}/`, { role }).then(r => r.data),
  removeMember: (id: number, userId: number) => api.delete(`/organizations/${id}/members/${userId}/`).then(() => undefined),
};

export const workflows = {
  list: (orgId: number) => api.get<Workflow[]>(`/organizations/${orgId}/workflows/`).then(r => r.data),
  create: (orgId: number, data: { name: string; description?: string }) => api.post<Workflow>(`/organizations/${orgId}/workflows/`, data).then(r => r.data),
  get: (orgId: number, id: string) => api.get<Workflow>(`/organizations/${orgId}/workflows/${id}/`).then(r => r.data),
  update: (orgId: number, id: string, data: { name?: string; description?: string }) => api.patch<Workflow>(`/organizations/${orgId}/workflows/${id}/`, data).then(r => r.data),
  remove: (orgId: number, id: string) => api.delete(`/organizations/${orgId}/workflows/${id}/`).then(() => undefined),
  graph: (orgId: number, id: string) => api.get<WorkflowGraph>(`/organizations/${orgId}/workflows/${id}/graph/`).then(r => r.data),
  saveGraph: (orgId: number, id: string, data: { nodes: any[]; edges: any[] }) => api.put<WorkflowGraph>(`/organizations/${orgId}/workflows/${id}/graph/`, data).then(r => r.data),
  snapshots: (orgId: number, id: string) => api.get<WorkflowSnapshot[]>(`/organizations/${orgId}/workflows/${id}/snapshots/`).then(r => r.data),
  createSnapshot: (orgId: number, id: string) => api.post<WorkflowSnapshot>(`/organizations/${orgId}/workflows/${id}/snapshots/`).then(r => r.data),
  restoreSnapshot: (orgId: number, id: string, snapshotId: string) => api.post<WorkflowGraph>(`/organizations/${orgId}/workflows/${id}/snapshots/${snapshotId}/restore/`).then(r => r.data),
  executions: (orgId: number, id: string) => api.get<WorkflowExecution[]>(`/organizations/${orgId}/workflows/${id}/executions/`).then(r => r.data),
  run: (orgId: number, id: string, input_payload: any = {}) => api.post<WorkflowExecution>(`/organizations/${orgId}/workflows/${id}/executions/`, { input_payload }).then(r => r.data),
  execution: (orgId: number, id: string, execId: string) => api.get<WorkflowExecution>(`/organizations/${orgId}/workflows/${id}/executions/${execId}/`).then(r => r.data),
};

import { apiClient } from './client';
import type {
  User, TokenResponse, Meeting, MeetingCreate, MeetingListFilters,
  Participant, ParticipantCreate, ParticipantUpdate,
  TranscriptSegment, Task, TaskCreate, TaskUpdate,
  Insight, Email, Speaker, Memory, MemoryCreate,
} from '@/types';

export const authApi = {
  register: (data: { email: string; password: string; full_name: string; organization_id?: string }) =>
    apiClient.post<User>('/auth/register', data),
  token: (email: string, password: string) => {
    const form = new URLSearchParams({ username: email, password });
    return apiClient.post<TokenResponse>('/auth/token', form.toString(), {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    });
  },
  refresh: (refreshToken: string) =>
    apiClient.post<TokenResponse>('/auth/refresh', { refresh_token: refreshToken }),
  me: () => apiClient.get<User>('/auth/me'),
};

export const meetingsApi = {
  list: (filters?: MeetingListFilters) =>
    apiClient.get<Meeting[]>('/meetings', { params: filters }),
  get: (id: string) => apiClient.get<Meeting>(`/meetings/${id}`),
  create: (data: MeetingCreate) => apiClient.post<Meeting>('/meetings', data),
  update: (id: string, data: Partial<MeetingCreate> & { status?: string; title?: string; type?: string }) =>
    apiClient.patch<Meeting>(`/meetings/${id}`, data),
  uploadAudio: (id: string, file: File) => {
    const formData = new FormData();
    formData.append('file', file);
    return apiClient.post(`/meetings/${id}/upload`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },
  getTranscript: (id: string) => apiClient.get<TranscriptSegment[]>(`/meetings/${id}/transcript`),
  getTasks: (id: string) => apiClient.get<Task[]>(`/meetings/${id}/tasks`),
  getInsights: (id: string) => apiClient.get<Insight[]>(`/meetings/${id}/insights`),
  getEmails: (id: string) => apiClient.get<Email[]>(`/meetings/${id}/emails`),
  approveEmail: (meetingId: string, emailId: string) =>
    apiClient.post(`/meetings/${meetingId}/emails/${emailId}/approve`),
  unlock: (id: string, passphrase: string) =>
    apiClient.post(`/meetings/${id}/unlock`, { passphrase }),
  getReport: (id: string) => apiClient.get<{ report: string }>(`/meetings/${id}/report`),
  exportVerbale: (
    id: string,
    opts: { format?: 'txt' | 'pdf'; include_summary?: boolean; passphrase?: string } = {},
  ) =>
    apiClient.get(`/meetings/${id}/verbale`, {
      params: {
        format: opts.format ?? 'txt',
        include_summary: opts.include_summary ?? true,
        ...(opts.passphrase ? { passphrase: opts.passphrase } : {}),
      },
      responseType: 'blob',
    }),
};

export const participantsApi = {
  list: (meetingId: string) => apiClient.get<Participant[]>(`/meetings/${meetingId}/participants`),
  create: (meetingId: string, data: ParticipantCreate) =>
    apiClient.post<Participant>(`/meetings/${meetingId}/participants`, data),
  update: (meetingId: string, participantId: string, data: ParticipantUpdate) =>
    apiClient.patch<Participant>(`/meetings/${meetingId}/participants/${participantId}`, data),
  delete: (meetingId: string, participantId: string) =>
    apiClient.delete(`/meetings/${meetingId}/participants/${participantId}`),
  approveTranscription: (meetingId: string, participantId: string) =>
    apiClient.post<Participant>(`/meetings/${meetingId}/participants/${participantId}/approve-transcription`),
  revokeTranscription: (meetingId: string, participantId: string) =>
    apiClient.post<Participant>(`/meetings/${meetingId}/participants/${participantId}/revoke-transcription`),
};

export const tasksApi = {
  list: (params?: { status?: string; priority?: string; skip?: number; limit?: number }) =>
    apiClient.get<Task[]>('/tasks', { params }),
  create: (data: TaskCreate) => apiClient.post<Task>('/tasks', data),
  update: (id: string, data: TaskUpdate) => apiClient.patch<Task>(`/tasks/${id}`, data),
  delete: (id: string) => apiClient.delete(`/tasks/${id}`),
};

export const insightsApi = {
  list: (params?: { insight_type?: string; skip?: number; limit?: number }) =>
    apiClient.get<Insight[]>('/insights', { params }),
};

export const speakersApi = {
  list: (params?: { skip?: number; limit?: number }) =>
    apiClient.get<Speaker[]>('/speakers', { params }),
  get: (id: string) => apiClient.get<Speaker>(`/speakers/${id}`),
  updateName: (id: string, name: string) =>
    apiClient.patch<Speaker>(`/speakers/${id}`, undefined, { params: { name } }),
  delete: (id: string) => apiClient.delete(`/speakers/${id}`),
};

export const memoryApi = {
  list: (params?: { company?: string; department?: string; person_in_charge?: string; memory_type?: string; skip?: number; limit?: number }) =>
    apiClient.get<Memory[]>('/memory', { params }),
  recall: (query: string, params?: { company?: string; department?: string; person_in_charge?: string; limit?: number }) =>
    apiClient.get<Memory[]>('/memory/recall', { params: { query, ...params } }),
  create: (data: MemoryCreate) => apiClient.post<Memory>('/memory', data),
};

export const knowledgeApi = {
  getMeetingGraph: (meetingId: string) =>
    apiClient.get<Record<string, unknown>[]>(`/knowledge/meetings/${meetingId}/graph`),
  health: () => apiClient.get<{ neo4j: string }>('/knowledge/health'),
};

export const integrationsApi = {
  googleAuthStart: () => apiClient.get<{ auth_url: string }>('/integrations/google/auth'),
  googleCallback: (code: string) =>
    apiClient.get('/integrations/google/callback', { params: { code } }),
  testSlack: (channel: string) =>
    apiClient.post('/integrations/slack/test', undefined, { params: { channel } }),
};

export const aiGatewayApi = {
  summarize: (transcript: string, meetingType = 'unknown') =>
    apiClient.post<{ summary: string }>('/ai/summarize', { transcript, meeting_type: meetingType }),
  extractInsights: (transcript: string, meetingType = 'unknown') =>
    apiClient.post('/ai/extract-insights', { transcript, meeting_type: meetingType }),
  generateTasks: (transcript: string) =>
    apiClient.post<{ tasks: unknown[] }>('/ai/generate-tasks', { transcript }),
  generateEmail: (data: { email_type?: string; meeting_summary: string; recipient_name: string; sender_name: string }) =>
    apiClient.post('/ai/generate-email', data),
  classifyMeeting: (transcript: string) =>
    apiClient.post<{ meeting_type: string }>('/ai/classify-meeting', { transcript }),
  buildKnowledgeGraph: (transcript: string) =>
    apiClient.post('/ai/build-knowledge-graph', { transcript }),
  listPrompts: () => apiClient.get<string[]>('/ai/prompts'),
};

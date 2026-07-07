import { api } from "./client";
import type { Meeting, TranscriptSegment, Task, Insight, Memory } from "./types";

export interface UnlockResponse {
  transcript: TranscriptSegment[];
  insights: Insight[];
}

// ── Auth ───────────────────────────────────────────────────────────────────
export async function login(email: string, password: string) {
  const form = new URLSearchParams();
  form.append("username", email);
  form.append("password", password);
  const { data } = await api.post("/auth/token", form, {
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
  });
  return data as { access_token: string; refresh_token: string };
}

export async function fetchMe() {
  const { data } = await api.get("/auth/me");
  return data;
}

// ── Meetings ─────────────────────────────────────────────────────────────────
export async function fetchMeetings(): Promise<Meeting[]> {
  const { data } = await api.get("/meetings");
  return data;
}

export interface CreateMeetingPayload {
  title: string;
  language?: string;
  company?: string;
  department?: string;
  person_in_charge?: string;
  source?: string;
  is_confidential?: boolean;
  passphrase?: string;
}

export async function createMeeting(
  payload: CreateMeetingPayload
): Promise<Meeting> {
  const { data } = await api.post("/meetings", {
    source: "desktop",
    ...payload,
  });
  return data;
}

export async function fetchMeeting(id: string): Promise<Meeting> {
  const { data } = await api.get(`/meetings/${id}`);
  return data;
}

export async function fetchTranscript(
  id: string
): Promise<TranscriptSegment[]> {
  const { data } = await api.get(`/meetings/${id}/transcript`);
  return data;
}

// ── Tasks ──────────────────────────────────────────────────────────────────
export async function fetchTasks(): Promise<Task[]> {
  const { data } = await api.get("/tasks");
  return data;
}

export async function updateTask(
  id: string,
  payload: Partial<Pick<Task, "status" | "priority" | "description">>
): Promise<Task> {
  const { data } = await api.patch(`/tasks/${id}`, payload);
  return data;
}

// ── Insights ─────────────────────────────────────────────────────────────────
export async function fetchInsights(): Promise<Insight[]> {
  const { data } = await api.get("/insights");
  return data;
}

// ── Memory ───────────────────────────────────────────────────────────────────
export async function fetchMemory(filters?: {
  company?: string;
  department?: string;
  person_in_charge?: string;
}): Promise<Memory[]> {
  const { data } = await api.get("/memory", { params: filters });
  return data;
}

export async function recallMemory(
  query: string,
  filters?: { company?: string; department?: string; person_in_charge?: string }
): Promise<Memory[]> {
  const { data } = await api.get("/memory/recall", {
    params: { query, ...filters },
  });
  return data;
}

// ── Confidential meetings ────────────────────────────────────────────────────
export async function unlockMeeting(
  meetingId: string,
  passphrase: string
): Promise<UnlockResponse> {
  const { data } = await api.post(`/meetings/${meetingId}/unlock`, {
    passphrase,
  });
  return data;
}

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: string;
  is_active: boolean;
  is_verified?: boolean;
  organization_id: string | null;
}

export interface Participant {
  id: string;
  meeting_id: string;
  first_name: string;
  last_name: string;
  email: string | null;
  company: string | null;
  role: string | null;
  transcription_approved: boolean;
  created_at: string;
  updated_at: string;
}

export interface ParticipantCreate {
  first_name: string;
  last_name: string;
  email?: string;
  company?: string;
  role?: string;
  transcription_approved?: boolean;
}

export interface ParticipantUpdate {
  first_name?: string;
  last_name?: string;
  email?: string;
  company?: string;
  role?: string;
  transcription_approved?: boolean;
}

export interface Meeting {
  id: string;
  organization_id: string;
  created_by: string;
  title: string | null;
  type: string;
  status: string;
  company: string | null;
  department: string | null;
  person_in_charge: string | null;
  source: string;
  is_confidential: boolean;
  start_time: string | null;
  end_time: string | null;
  duration_seconds: number | null;
  language: string;
  participants: Participant[];
  participant_count: number;
  expected_participant_count: number | null;
  metadata?: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface MeetingCreate {
  title?: string;
  type?: string;
  language?: string;
  company?: string;
  department?: string;
  person_in_charge?: string;
  source?: string;
  is_confidential?: boolean;
  passphrase?: string;
  metadata?: Record<string, unknown>;
  participants?: ParticipantCreate[];
  expected_participant_count?: number;
  start_time?: string;
}

export interface MeetingListFilters {
  company?: string;
  department?: string;
  person_in_charge?: string;
  source?: string;
  skip?: number;
  limit?: number;
}

export interface TranscriptSegment {
  id: string;
  meeting_id: string;
  speaker_id: string | null;
  text: string;
  timestamp_start: number;
  timestamp_end: number;
  confidence: number;
  language: string;
}

export interface Task {
  id: string;
  meeting_id: string;
  description: string;
  assignee_name: string | null;
  due_date: string | null;
  priority: string;
  status: string;
}

export interface TaskCreate {
  meeting_id: string;
  description: string;
  priority?: string;
  assignee_name?: string;
  due_date?: string;
}

export interface TaskUpdate {
  description?: string;
  status?: string;
  priority?: string;
  assignee_name?: string;
  due_date?: string;
}

export interface Insight {
  id: string;
  meeting_id: string;
  meeting_title?: string | null;
  insight_type: string;
  data: Record<string, unknown>;
  confidence: number;
  created_at: string;
}

export interface Email {
  id: string;
  meeting_id: string;
  email_type: string;
  status: string;
  subject: string;
  body_html: string;
  body_text: string;
  to_addresses: string[];
  cc_addresses: string[];
  created_at: string;
}

export interface Speaker {
  id: string;
  name: string | null;
  organization_id: string | null;
  confidence_score: number;
  first_seen: string | null;
  last_seen: string | null;
  metadata?: Record<string, unknown>;
}

export interface Memory {
  id: string;
  meeting_id: string | null;
  company: string | null;
  department: string | null;
  person_in_charge: string | null;
  memory_type: string;
  content: string;
  importance: number;
}

export interface MemoryCreate {
  content: string;
  memory_type?: string;
  company?: string;
  department?: string;
  person_in_charge?: string;
  importance?: number;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface WsTranscriptMessage {
  type: 'transcript';
  text: string;
  speaker: string;
  start?: number;
  end?: number;
  is_final?: boolean;
}

export interface WsAdviceMessage {
  type: 'advice';
  [key: string]: unknown;
}

export interface WsConnectedMessage {
  type: 'connected';
  meeting_id: string;
  user_id: string;
}

export type WsMessage = WsTranscriptMessage | WsAdviceMessage | WsConnectedMessage | { type: string; [key: string]: unknown };

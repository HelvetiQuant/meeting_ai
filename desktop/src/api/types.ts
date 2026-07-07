export interface Meeting {
  id: string;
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
  created_at: string;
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

export interface AdviceSuggestion {
  text: string;
  category: string;
  urgency: "low" | "medium" | "high";
}

export interface Advice {
  suggestions: AdviceSuggestion[];
  talking_points: string[];
  watch_outs: string[];
}

export interface TranscriptSegment {
  id: string;
  speaker_id: string | null;
  text: string;
  timestamp_start: number;
  timestamp_end: number;
  confidence: number;
}

export interface Task {
  id: string;
  meeting_id: string;
  description: string;
  assignee_name: string | null;
  due_date: string | null;
  priority: "low" | "medium" | "high";
  status: string;
  created_at: string;
}

export interface Insight {
  id: string;
  meeting_id: string;
  meeting_title: string | null;
  insight_type: string;
  data: Record<string, unknown>;
  model_used: string | null;
  confidence: number;
  created_at: string;
}

import { useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import {
  ArrowLeft, FileText, ListChecks, Lightbulb, Mail,
  Network, Clock, Play, Pause, Users, Download,
} from 'lucide-react';
import { Card } from '@/components/Card';
import { Badge } from '@/components/Badge';
import { Button } from '@/components/Button';
import { ConfidenceBar } from '@/components/ConfidenceBar';
import { meetingsApi, knowledgeApi, participantsApi } from '@/api';
import { speakerColors, priorityColors } from '@/design-system/tokens';
import { useNotifications } from '@/components/NotificationContainer';
import type { Meeting, TranscriptSegment, Task, Insight, Email, Participant } from '@/types';

type Tab = 'transcript' | 'summary' | 'tasks' | 'insights' | 'emails' | 'graph' | 'participants';

const tabs: { key: Tab; label: string; icon: React.ReactNode }[] = [
  { key: 'transcript', label: 'Transcript', icon: <FileText size={15} /> },
  { key: 'summary', label: 'Summary', icon: <ListChecks size={15} /> },
  { key: 'tasks', label: 'Tasks', icon: <ListChecks size={15} /> },
  { key: 'insights', label: 'Insights', icon: <Lightbulb size={15} /> },
  { key: 'emails', label: 'Emails', icon: <Mail size={15} /> },
  { key: 'graph', label: 'Knowledge Graph', icon: <Network size={15} /> },
  { key: 'participants', label: 'Participants', icon: <Users size={15} /> },
];

export function MeetingDetailScreen() {
  const { meetingId } = useParams<{ meetingId: string }>();
  const navigate = useNavigate();
  const { show } = useNotifications();
  const [tab, setTab] = useState<Tab>('transcript');
  const [playing, setPlaying] = useState(false);
  const [audioPos, setAudioPos] = useState(0);

  const { data: meeting } = useQuery({
    queryKey: ['meeting', meetingId],
    queryFn: () => meetingsApi.get(meetingId!).then((r) => r.data),
    enabled: !!meetingId,
  });

  const { data: transcript = [] } = useQuery({
    queryKey: ['transcript', meetingId],
    queryFn: () => meetingsApi.getTranscript(meetingId!).then((r) => r.data),
    enabled: !!meetingId && tab === 'transcript',
  });

  const { data: tasks = [] } = useQuery({
    queryKey: ['meeting-tasks', meetingId],
    queryFn: () => meetingsApi.getTasks(meetingId!).then((r) => r.data),
    enabled: !!meetingId && (tab === 'tasks' || tab === 'summary'),
  });

  const { data: insights = [] } = useQuery({
    queryKey: ['meeting-insights', meetingId],
    queryFn: () => meetingsApi.getInsights(meetingId!).then((r) => r.data),
    enabled: !!meetingId && (tab === 'insights' || tab === 'summary'),
  });

  const { data: emails = [] } = useQuery({
    queryKey: ['meeting-emails', meetingId],
    queryFn: () => meetingsApi.getEmails(meetingId!).then((r) => r.data),
    enabled: !!meetingId && tab === 'emails',
  });

  const { data: graphData } = useQuery({
    queryKey: ['knowledge-graph', meetingId],
    queryFn: () => knowledgeApi.getMeetingGraph(meetingId!).then((r) => r.data),
    enabled: !!meetingId && tab === 'graph',
  });

  const { data: participants = [], refetch: refetchParticipants } = useQuery({
    queryKey: ['meeting-participants', meetingId],
    queryFn: () => participantsApi.list(meetingId!).then((r) => r.data),
    enabled: !!meetingId && tab === 'participants',
  });

  return (
    <div className="h-full flex flex-col">
      {/* Header */}
      <div className="h-14 flex items-center gap-3 px-4 border-b border-[var(--color-outline)] bg-[var(--color-surface)]">
        <Button variant="ghost" size="sm" icon={<ArrowLeft size={16} />} onClick={() => navigate(-1)}>Back</Button>
        <div className="flex-1 min-w-0">
          <h1 className="text-sm font-semibold truncate">{meeting?.title || 'Meeting Detail'}</h1>
          <p className="text-xs text-[var(--color-on-surface-variant)]">
            {meeting?.type}
            {meeting && ` · ${new Date(meeting.created_at).toLocaleDateString()}`}
            {meeting?.start_time && ` · ${new Date(meeting.start_time).toLocaleString()}`}
            {meeting?.expected_participant_count != null && ` · ${meeting.participant_count}/${meeting.expected_participant_count} participants`}
          </p>
        </div>
        {meeting && <Badge label={meeting.status} variant={meeting.status === 'completed' ? 'success' : 'info'} size="sm" />}
      </div>

      {/* Tabs */}
      <div className="flex items-center gap-1 px-4 h-10 border-b border-[var(--color-outline)] bg-[var(--color-surface)]">
        {tabs.map((t) => (
          <button
            key={t.key}
            onClick={() => setTab(t.key)}
            className={`flex items-center gap-1.5 px-3 h-8 rounded-lg text-xs font-medium transition-colors relative ${
              tab === t.key
                ? 'text-[var(--color-primary)] bg-[var(--color-primary)]/10'
                : 'text-[var(--color-on-surface-variant)] hover:bg-[var(--color-surface-hover)]'
            }`}
          >
            {t.icon}
            {t.label}
            {tab === t.key && (
              <motion.div layoutId="tab-indicator" className="absolute bottom-0 left-0 right-0 h-0.5 bg-[var(--color-primary)] rounded-full" />
            )}
          </button>
        ))}
      </div>

      {/* Content */}
      <div className="flex-1 overflow-y-auto p-6">
        {tab === 'transcript' && <TranscriptTab transcript={transcript} />}
        {tab === 'summary' && <SummaryTab meeting={meeting} tasks={tasks} insights={insights} meetingId={meetingId!} show={show} />}
        {tab === 'tasks' && <TasksTab tasks={tasks} />}
        {tab === 'insights' && <InsightsTab insights={insights} />}
        {tab === 'emails' && <EmailsTab emails={emails} meetingId={meetingId!} show={show} />}
        {tab === 'graph' && <GraphTab graphData={graphData} insights={insights} />}
        {tab === 'participants' && <ParticipantsTab participants={participants} meetingId={meetingId!} show={show} refetch={refetchParticipants} />}
      </div>
    </div>
  );
}

function TranscriptTab({ transcript }: { transcript: TranscriptSegment[] }) {
  const formatTime = (s: number) => `${Math.floor(s / 60)}:${(s % 60).toString().padStart(2, '0')}`;

  if (transcript.length === 0) return <EmptyState icon={<FileText size={40} />} title="No transcript yet" subtitle="Transcript will appear after processing" />;

  return (
    <div className="max-w-3xl mx-auto space-y-3">
      {transcript.map((seg) => {
        const speakerIdx = (seg.speaker_id ? seg.speaker_id.charCodeAt(0) : 0) % speakerColors.length;
        const color = speakerColors[speakerIdx];
        return (
          <motion.div key={seg.id} initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="flex gap-3 group">
            <div className="flex flex-col items-center pt-1 w-16">
              <div className="w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold" style={{ backgroundColor: `${color}20`, color }}>
                S{speakerIdx + 1}
              </div>
              <span className="text-[10px] text-[var(--color-on-surface-variant)] mt-1 tabular-nums">{formatTime(seg.timestamp_start)}</span>
            </div>
            <div className="flex-1">
              <p className="text-sm leading-relaxed">{seg.text}</p>
              <div className="mt-1.5 opacity-0 group-hover:opacity-100 transition-opacity">
                <ConfidenceBar value={seg.confidence} className="w-32" />
              </div>
            </div>
          </motion.div>
        );
      })}
    </div>
  );
}

function SummaryTab({ meeting, tasks, insights, meetingId, show }: { meeting?: Meeting; tasks: Task[]; insights: Insight[]; meetingId: string; show: (t: any) => void }) {
  const summaryInsight = insights.find((i) => i.insight_type === 'summary');
  const [exportFormat, setExportFormat] = useState<'txt' | 'pdf'>('txt');
  const [includeSummary, setIncludeSummary] = useState(true);

  const downloadReport = async () => {
    try {
      const { data } = await meetingsApi.getReport(meetingId);
      const blob = new Blob([data.report], { type: 'text/markdown' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${meeting?.title?.replace(/\s+/g, '_') || 'meeting'}_report.md`;
      a.click();
      URL.revokeObjectURL(url);
      show({ type: 'success', title: 'Report downloaded' });
    } catch {
      show({ type: 'error', title: 'Failed to download report' });
    }
  };

  const downloadVerbale = async () => {
    try {
      let passphrase: string | undefined;
      if (meeting?.is_confidential) {
        passphrase = window.prompt('Inserisci la passphrase a 5 parole per esportare il verbale:') ?? undefined;
        if (!passphrase) return;
      }
      const { data } = await meetingsApi.exportVerbale(meetingId, {
        format: exportFormat,
        include_summary: includeSummary,
        passphrase,
      });
      const mime = exportFormat === 'pdf' ? 'application/pdf' : 'text/plain';
      const blob = data instanceof Blob ? data : new Blob([data], { type: mime });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${meeting?.title?.replace(/\s+/g, '_') || 'verbale'}.${exportFormat}`;
      a.click();
      URL.revokeObjectURL(url);
      show({ type: 'success', title: `Verbale ${exportFormat.toUpperCase()} scaricato` });
    } catch {
      show({ type: 'error', title: 'Esportazione verbale fallita' });
    }
  };

  return (
    <div className="max-w-3xl mx-auto space-y-4">
      <Card variant="elevated">
        <div className="flex items-start justify-between gap-4">
          <div className="flex-1">
            <h2 className="text-lg font-semibold mb-3">Meeting Summary</h2>
            <p className="text-sm leading-relaxed text-[var(--color-on-surface-variant)]">
              {summaryInsight ? String(summaryInsight.data?.summary || 'No summary available') : 'Summary will be generated after processing completes.'}
            </p>
          </div>
          <div className="flex flex-col gap-2 shrink-0">
            <Button variant="outline" size="sm" icon={<Download size={16} />} onClick={downloadReport}>
              Report MD
            </Button>
          </div>
        </div>
      </Card>

      <Card>
        <h3 className="text-sm font-semibold mb-3">Esporta verbale</h3>
        <div className="flex flex-wrap items-center gap-3 mb-3">
          <label className="text-xs text-[var(--color-on-surface-variant)]">Formato</label>
          <select
            value={exportFormat}
            onChange={(e) => setExportFormat(e.target.value as 'txt' | 'pdf')}
            className="h-9 px-3 rounded-lg bg-[var(--color-surface-hover)] border border-[var(--color-outline)] text-sm"
          >
            <option value="txt">TXT (testo integrale)</option>
            <option value="pdf">PDF</option>
          </select>
          <label className="flex items-center gap-2 text-xs cursor-pointer">
            <input
              type="checkbox"
              checked={includeSummary}
              onChange={(e) => setIncludeSummary(e.target.checked)}
              className="rounded"
            />
            Includi riassunto
          </label>
        </div>
        <Button variant="primary" size="sm" icon={<Download size={16} />} onClick={downloadVerbale}>
          Scarica verbale
        </Button>
        <p className="text-xs text-[var(--color-on-surface-variant)] mt-2">
          Il verbale include la trascrizione integrale{includeSummary ? ' e il riassunto AI' : ''}.
          {meeting?.is_confidential ? ' Richiede passphrase.' : ''}
        </p>
      </Card>
      <Card>
        <h3 className="text-sm font-semibold mb-2">Quick Stats</h3>
        <div className="grid grid-cols-3 gap-4">
          <Stat label="Tasks" value={tasks.length} />
          <Stat label="Insights" value={insights.length} />
          <Stat label="Duration" value={meeting?.duration_seconds ? `${Math.floor(meeting.duration_seconds / 60)}m` : '—'} />
        </div>
      </Card>
    </div>
  );
}

function TasksTab({ tasks }: { tasks: Task[] }) {
  const columns = ['pending', 'in_progress', 'done'];
  const labels: Record<string, string> = { pending: 'To Do', in_progress: 'In Progress', done: 'Done' };

  if (tasks.length === 0) return <EmptyState icon={<ListChecks size={40} />} title="No tasks extracted" subtitle="AI will extract tasks from the transcript" />;

  return (
    <div className="grid grid-cols-3 gap-4">
      {columns.map((col) => (
        <div key={col}>
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-semibold">{labels[col]}</h3>
            <Badge label={tasks.filter((t) => t.status === col).length.toString()} size="sm" />
          </div>
          <div className="space-y-2">
            {tasks.filter((t) => t.status === col).map((task) => (
              <Card key={task.id} className="p-3">
                <p className="text-sm">{task.description}</p>
                <div className="flex items-center gap-2 mt-2">
                  <Badge label={task.priority} variant={task.priority === 'high' ? 'error' : task.priority === 'medium' ? 'warning' : 'success'} size="sm" />
                  {task.assignee_name && <span className="text-xs text-[var(--color-on-surface-variant)]">@{task.assignee_name}</span>}
                </div>
              </Card>
            ))}
          </div>
        </div>
      ))}
    </div>
  );
}

function InsightsTab({ insights }: { insights: Insight[] }) {
  if (insights.length === 0) return <EmptyState icon={<Lightbulb size={40} />} title="No insights yet" subtitle="AI insights will appear after processing" />;

  return (
    <div className="max-w-3xl mx-auto space-y-3">
      {insights.map((ins) => (
        <Card key={ins.id} variant="elevated">
          <div className="flex items-start justify-between">
            <div className="flex-1">
              <Badge label={ins.insight_type} variant="primary" size="sm" />
              <p className="text-sm mt-2">{String(ins.data?.summary || ins.data?.text || JSON.stringify(ins.data))}</p>
            </div>
          </div>
          <ConfidenceBar value={ins.confidence} label="AI Confidence" className="mt-3" />
        </Card>
      ))}
    </div>
  );
}

function EmailsTab({ emails, meetingId, show }: { emails: Email[]; meetingId: string; show: (t: any) => void }) {
  if (emails.length === 0) return <EmptyState icon={<Mail size={40} />} title="No emails generated" subtitle="Generate a follow-up email from the summary tab" />;

  return (
    <div className="max-w-3xl mx-auto space-y-3">
      {emails.map((email) => (
        <Card key={email.id} variant="elevated">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-semibold">{email.subject}</h3>
            <Badge label={email.status} variant={email.status === 'sent' ? 'success' : 'default'} size="sm" />
          </div>
          <div className="rounded-lg bg-[var(--color-surface-hover)] p-4 max-h-64 overflow-y-auto">
            <p className="text-sm whitespace-pre-wrap">{email.body_text || email.body_html}</p>
          </div>
          <div className="flex gap-2 mt-3">
            <Button size="sm" variant="outline">Edit</Button>
            <Button size="sm" onClick={() => meetingsApi.approveEmail(meetingId, email.id).then(() => show({ type: 'success', title: 'Email approved' }))}>
              Approve
            </Button>
            <Button size="sm" variant="primary" onClick={() => show({ type: 'success', title: 'Email sent' })}>Send</Button>
          </div>
        </Card>
      ))}
    </div>
  );
}

function GraphTab({ graphData, insights }: { graphData: any; insights: Insight[] }) {
  const entityInsights = insights.filter((i) => i.insight_type === 'entities' || i.data?.entities);
  const entities: { id: string; type: string; name: string }[] = [];
  entityInsights.forEach((ins) => {
    const ents = (ins.data?.entities || {}) as Record<string, string[]>;
    Object.entries(ents).forEach(([type, values]) => {
      if (Array.isArray(values)) {
        values.forEach((v) => entities.push({ id: `${type}-${v}`, type, name: v }));
      }
    });
  });

  if (entities.length === 0 && !graphData) return <EmptyState icon={<Network size={40} />} title="No graph data" subtitle="Knowledge graph will be built after processing" />;

  const typeColors: Record<string, string> = { person: '#6c5ce7', organization: '#00b894', project: '#f59e0b', topic: '#8b5cf6', location: '#ec4899' };

  return (
    <div className="max-w-4xl mx-auto">
      <Card variant="elevated">
        <h2 className="text-lg font-semibold mb-4">Knowledge Graph</h2>
        <div className="flex flex-wrap gap-2">
          {entities.map((e) => (
            <motion.div
              key={e.id}
              whileHover={{ scale: 1.05 }}
              className="px-3 py-1.5 rounded-full text-xs font-medium"
              style={{ backgroundColor: `${typeColors[e.type] || 'var(--color-primary)'}20`, color: typeColors[e.type] || 'var(--color-primary)' }}
            >
              {e.name}
              <span className="opacity-60 ml-1">({e.type})</span>
            </motion.div>
          ))}
        </div>
      </Card>
    </div>
  );
}

function ParticipantsTab({
  participants,
  meetingId,
  show,
  refetch,
}: {
  participants: Participant[];
  meetingId: string;
  show: (t: any) => void;
  refetch: () => void;
}) {
  const approvedCount = participants.filter((p) => p.transcription_approved).length;

  const toggle = async (participant: Participant) => {
    try {
      if (participant.transcription_approved) {
        await participantsApi.revokeTranscription(meetingId, participant.id);
      } else {
        await participantsApi.approveTranscription(meetingId, participant.id);
      }
      show({ type: 'success', title: 'Approval updated' });
      refetch();
    } catch {
      show({ type: 'error', title: 'Failed to update approval' });
    }
  };

  if (participants.length === 0) {
    return <EmptyState icon={<Users size={40} />} title="No participants" subtitle="Add participants when creating the meeting" />;
  }

  return (
    <div className="max-w-3xl mx-auto space-y-4">
      <Card variant="elevated">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold">Participants</h2>
          <Badge
            label={`${approvedCount}/${participants.length} approved`}
            variant={approvedCount === participants.length ? 'success' : 'warning'}
            size="sm"
          />
        </div>
        <div className="space-y-2">
          {participants.map((p) => (
            <div key={p.id} className="flex items-center justify-between p-3 rounded-lg bg-[var(--color-surface-hover)]">
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium truncate">{p.first_name} {p.last_name}</p>
                <p className="text-xs text-[var(--color-on-surface-variant)]">
                  {p.role || '—'} @ {p.company || '—'} · {p.email || 'no email'}
                </p>
              </div>
              <div className="flex items-center gap-3 shrink-0">
                <Badge
                  label={p.transcription_approved ? 'Approved' : 'Pending'}
                  variant={p.transcription_approved ? 'success' : 'default'}
                  size="sm"
                />
                <Button
                  size="sm"
                  variant={p.transcription_approved ? 'outline' : 'primary'}
                  onClick={() => toggle(p)}
                >
                  {p.transcription_approved ? 'Revoke' : 'Approve'}
                </Button>
              </div>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}

function EmptyState({ icon, title, subtitle }: { icon: React.ReactNode; title: string; subtitle: string }) {
  return (
    <div className="h-full flex flex-col items-center justify-center text-center">
      <div className="text-[var(--color-on-surface-variant)] opacity-30">{icon}</div>
      <p className="mt-4 text-sm font-medium">{title}</p>
      <p className="mt-1 text-xs text-[var(--color-on-surface-variant)]">{subtitle}</p>
    </div>
  );
}

function Stat({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="text-center">
      <p className="text-2xl font-bold tabular-nums">{value}</p>
      <p className="text-xs text-[var(--color-on-surface-variant)] mt-1">{label}</p>
    </div>
  );
}

import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Mic, ArrowRight, ArrowLeft, Building2, Users, User,
  Tag, Shield, Lock, Check, Sparkles,
} from 'lucide-react';
import { meetingsApi } from '@/api';
import { Button } from '@/components/Button';
import { Input } from '@/components/Input';
import { Card } from '@/components/Card';
import { Badge } from '@/components/Badge';
import { useNotifications } from '@/components/NotificationContainer';
import type { MeetingCreate, ParticipantCreate } from '@/types';

const meetingTypes = [
  { value: 'sales', label: 'Sales Call', icon: '💼' },
  { value: 'standup', label: 'Daily Standup', icon: '☀️' },
  { value: 'retrospective', label: 'Retrospective', icon: '🔄' },
  { value: 'planning', label: 'Planning', icon: '📋' },
  { value: 'interview', label: 'Interview', icon: '🎤' },
  { value: 'negotiation', label: 'Negotiation', icon: '🤝' },
  { value: 'training', label: 'Training', icon: '📚' },
  { value: 'other', label: 'Other', icon: '📝' },
];

const sources = ['desktop', 'upload', 'integration', 'manual'];

export function MeetingOnboardingScreen() {
  const navigate = useNavigate();
  const { show } = useNotifications();
  const [step, setStep] = useState(0);
  const [creating, setCreating] = useState(false);

  const [data, setData] = useState<MeetingCreate>({
    title: '',
    type: 'sales',
    language: 'en',
    company: '',
    department: '',
    person_in_charge: '',
    source: 'desktop',
    is_confidential: false,
    passphrase: '',
    participants: [],
    expected_participant_count: undefined,
    start_time: '',
  });

  const steps = ['Type', 'Details', 'Privacy', 'Review'];

  const canProceed = () => {
    if (step === 0) return !!data.type;
    if (step === 1) return true;
    if (step === 2) return !data.is_confidential || (data.passphrase?.split(' ').length ?? 0) >= 5;
    return true;
  };

  const addParticipant = () => {
    setData((prev) => ({
      ...prev,
      participants: [
        ...(prev.participants || []),
        { first_name: '', last_name: '', company: '', role: '', email: '', transcription_approved: false },
      ],
    }));
  };

  const updateParticipant = (index: number, field: keyof ParticipantCreate, value: string | boolean) => {
    setData((prev) => {
      const list = [...(prev.participants || [])];
      list[index] = { ...list[index], [field]: value };
      return { ...prev, participants: list };
    });
  };

  const removeParticipant = (index: number) => {
    setData((prev) => ({
      ...prev,
      participants: (prev.participants || []).filter((_, i) => i !== index),
    }));
  };

  const handleCreate = async () => {
    setCreating(true);
    try {
      const payload: MeetingCreate = {
        ...data,
        start_time: data.start_time || undefined,
      };
      const { data: meeting } = await meetingsApi.create(payload);
      show({ type: 'success', title: 'Meeting created', message: 'Starting live session...' });
      navigate(`/live/${meeting.id}`);
    } catch {
      show({ type: 'error', title: 'Failed to create meeting' });
      setCreating(false);
    }
  };

  return (
    <div className="h-full flex items-center justify-center gradient-mesh p-6">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="w-full max-w-2xl"
      >
        <Card variant="floating" className="p-8">
          {/* Header */}
          <div className="flex items-center gap-3 mb-6">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-[var(--color-primary)] to-[var(--color-accent)] flex items-center justify-center">
              <Sparkles size={20} className="text-white" />
            </div>
            <div>
              <h1 className="text-lg font-bold">New Meeting Setup</h1>
              <p className="text-xs text-[var(--color-on-surface-variant)]">Step {step + 1} of {steps.length}</p>
            </div>
          </div>

          {/* Progress */}
          <div className="flex gap-2 mb-8">
            {steps.map((s, i) => (
              <div key={s} className="flex-1">
                <div
                  className={`h-1 rounded-full transition-all ${i <= step ? 'bg-[var(--color-primary)]' : 'bg-[var(--color-outline)]'}`}
                />
                <p className={`text-[10px] mt-1.5 ${i <= step ? 'text-[var(--color-on-surface)]' : 'text-[var(--color-on-surface-variant)]'}`}>{s}</p>
              </div>
            ))}
          </div>

          {/* Steps */}
          <AnimatePresence mode="wait">
            {step === 0 && (
              <motion.div key="type" initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -20 }}>
                <h2 className="text-sm font-semibold mb-4">What type of meeting is this?</h2>
                <div className="grid grid-cols-4 gap-3">
                  {meetingTypes.map((t) => (
                    <button
                      key={t.value}
                      onClick={() => setData({ ...data, type: t.value })}
                      className={`flex flex-col items-center gap-2 p-4 rounded-xl border transition-all ${
                        data.type === t.value
                          ? 'border-[var(--color-primary)] bg-[var(--color-primary)]/10'
                          : 'border-[var(--color-outline)] hover:border-[var(--color-primary)]/50'
                      }`}
                    >
                      <span className="text-2xl">{t.icon}</span>
                      <span className="text-xs font-medium">{t.label}</span>
                    </button>
                  ))}
                </div>
              </motion.div>
            )}

            {step === 1 && (
              <motion.div key="details" initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -20 }}>
                <h2 className="text-sm font-semibold mb-4">Meeting details</h2>
                <div className="space-y-4">
                  <Input
                    label="Title"
                    placeholder="Q3 Review with Acme Corp"
                    value={data.title || ''}
                    onChange={(e) => setData({ ...data, title: e.target.value })}
                    icon={<Tag size={16} />}
                  />
                  <div className="grid grid-cols-2 gap-4">
                    <Input
                      label="Company"
                      placeholder="Acme Corp"
                      value={data.company || ''}
                      onChange={(e) => setData({ ...data, company: e.target.value })}
                      icon={<Building2 size={16} />}
                    />
                    <Input
                      label="Department"
                      placeholder="Sales"
                      value={data.department || ''}
                      onChange={(e) => setData({ ...data, department: e.target.value })}
                      icon={<Users size={16} />}
                    />
                  </div>
                  <div className="grid grid-cols-2 gap-4">
                    <Input
                      label="Person in Charge"
                      placeholder="Mario Rossi"
                      value={data.person_in_charge || ''}
                      onChange={(e) => setData({ ...data, person_in_charge: e.target.value })}
                      icon={<User size={16} />}
                    />
                    <div className="flex flex-col gap-1.5">
                      <label className="text-xs font-medium text-[var(--color-on-surface-variant)]">Language</label>
                      <select
                        value={data.language}
                        onChange={(e) => setData({ ...data, language: e.target.value })}
                        className="h-10 px-3 rounded-lg bg-[var(--color-surface-hover)] border border-[var(--color-outline)] text-sm"
                      >
                        <option value="en">English</option>
                        <option value="it">Italian</option>
                        <option value="es">Spanish</option>
                        <option value="fr">French</option>
                        <option value="de">German</option>
                      </select>
                    </div>
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-4 mt-6">
                  <div className="flex flex-col gap-1.5">
                    <label className="text-xs font-medium text-[var(--color-on-surface-variant)]">Meeting date</label>
                    <input
                      type="datetime-local"
                      value={data.start_time || ''}
                      onChange={(e) => setData({ ...data, start_time: e.target.value })}
                      className="h-10 px-3 rounded-lg bg-[var(--color-surface-hover)] border border-[var(--color-outline)] text-sm"
                    />
                  </div>
                  <Input
                    label="Expected participants"
                    type="number"
                    placeholder="e.g. 5"
                    value={data.expected_participant_count?.toString() || ''}
                    onChange={(e) => {
                      const value = e.target.value ? parseInt(e.target.value, 10) : undefined;
                      setData({ ...data, expected_participant_count: value });
                    }}
                    icon={<Users size={16} />}
                  />
                </div>

                {/* Participants */}
                <div className="mt-8">
                  <div className="flex items-center justify-between mb-4">
                    <h3 className="text-sm font-semibold">Participants</h3>
                    <Badge label={`${data.participants?.length || 0}`} variant="primary" size="sm" />
                  </div>

                  <div className="space-y-3">
                    {(data.participants || []).map((p, i) => (
                      <div key={i} className="p-3 rounded-xl border border-[var(--color-outline)] bg-[var(--color-surface-hover)]">
                        <div className="grid grid-cols-2 gap-3 mb-3">
                          <Input
                            placeholder="First name"
                            value={p.first_name}
                            onChange={(e) => updateParticipant(i, 'first_name', e.target.value)}
                          />
                          <Input
                            placeholder="Last name"
                            value={p.last_name}
                            onChange={(e) => updateParticipant(i, 'last_name', e.target.value)}
                          />
                          <Input
                            placeholder="Company"
                            value={p.company || ''}
                            onChange={(e) => updateParticipant(i, 'company', e.target.value)}
                          />
                          <Input
                            placeholder="Role"
                            value={p.role || ''}
                            onChange={(e) => updateParticipant(i, 'role', e.target.value)}
                          />
                        </div>
                        <div className="flex items-center justify-between gap-3">
                          <Input
                            placeholder="Email"
                            type="email"
                            value={p.email || ''}
                            onChange={(e) => updateParticipant(i, 'email', e.target.value)}
                            className="flex-1"
                          />
                          <label className="flex items-center gap-2 text-xs text-[var(--color-on-surface-variant)] shrink-0">
                            <input
                              type="checkbox"
                              checked={p.transcription_approved}
                              onChange={(e) => updateParticipant(i, 'transcription_approved', e.target.checked)}
                              className="w-4 h-4 rounded border-[var(--color-outline)] bg-[var(--color-surface)] text-[var(--color-primary)]"
                            />
                            Approve transcript
                          </label>
                          <button
                            onClick={() => removeParticipant(i)}
                            className="text-xs text-[var(--color-error)] hover:underline shrink-0"
                          >
                            Remove
                          </button>
                        </div>
                      </div>
                    ))}
                  </div>

                  <Button
                    variant="ghost"
                    size="sm"
                    className="mt-3"
                    onClick={addParticipant}
                  >
                    + Add participant
                  </Button>
                </div>
              </motion.div>
            )}

            {step === 2 && (
              <motion.div key="privacy" initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -20 }}>
                <h2 className="text-sm font-semibold mb-4">Privacy settings</h2>
                <div className="space-y-4">
                  <button
                    onClick={() => setData({ ...data, is_confidential: !data.is_confidential })}
                    className={`w-full flex items-center justify-between p-4 rounded-xl border transition-all ${
                      data.is_confidential
                        ? 'border-[var(--color-warning)] bg-[var(--color-warning)]/5'
                        : 'border-[var(--color-outline)]'
                    }`}
                  >
                    <div className="flex items-center gap-3">
                      <Shield size={20} className={data.is_confidential ? 'text-[var(--color-warning)]' : 'text-[var(--color-on-surface-variant)]'} />
                      <div className="text-left">
                        <p className="text-sm font-medium">Confidential meeting</p>
                        <p className="text-xs text-[var(--color-on-surface-variant)]">Encrypt transcript with AES-256 + passphrase</p>
                      </div>
                    </div>
                    {data.is_confidential && <Check size={18} className="text-[var(--color-warning)]" />}
                  </button>

                  {data.is_confidential && (
                    <motion.div initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: 'auto' }}>
                      <Input
                        label="5-word passphrase"
                        placeholder="apple river sunset mountain cloud"
                        value={data.passphrase || ''}
                        onChange={(e) => setData({ ...data, passphrase: e.target.value })}
                        icon={<Lock size={16} />}
                        error={data.passphrase && data.passphrase.split(' ').length < 5 ? 'Enter at least 5 words' : undefined}
                      />
                      <p className="text-xs text-[var(--color-on-surface-variant)] mt-2">
                        This passphrase encrypts your transcript. Store it safely — it cannot be recovered.
                      </p>
                    </motion.div>
                  )}
                </div>
              </motion.div>
            )}

            {step === 3 && (
              <motion.div key="review" initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -20 }}>
                <h2 className="text-sm font-semibold mb-4">Review & start</h2>
                <div className="space-y-2">
                  <ReviewRow label="Type" value={data.type || '—'} />
                  <ReviewRow label="Title" value={data.title || 'Untitled'} />
                  <ReviewRow label="Company" value={data.company || '—'} />
                  <ReviewRow label="Department" value={data.department || '—'} />
                  <ReviewRow label="Person in Charge" value={data.person_in_charge || '—'} />
                  <ReviewRow label="Language" value={data.language || 'en'} />
                  <ReviewRow label="Meeting Date" value={data.start_time ? new Date(data.start_time).toLocaleString() : '—'} />
                  <ReviewRow label="Expected Participants" value={data.expected_participant_count?.toString() || '—'} />
                  <ReviewRow label="Confidential" value={data.is_confidential ? 'Yes' : 'No'} />
                  <ReviewRow
                    label="Participants"
                    value={`${data.participants?.length || 0} (${(data.participants || []).filter((p) => p.transcription_approved).length} approved)`}
                  />
                </div>
                {(data.participants || []).filter((p) => !p.transcription_approved).length > 0 && (
                  <div className="mt-4 p-3 rounded-xl bg-[var(--color-warning)]/10 border border-[var(--color-warning)]/20">
                    <p className="text-xs text-[var(--color-warning)]">
                      {(data.participants || []).filter((p) => !p.transcription_approved).length} participant(s) have not approved transcription. Live recording will be blocked until all approvals are granted.
                    </p>
                  </div>
                )}
                <div className="mt-6 p-4 rounded-xl bg-[var(--color-primary)]/5 border border-[var(--color-primary)]/20">
                  <p className="text-xs text-[var(--color-on-surface-variant)]">
                    Click "Start Meeting" to create the meeting and begin live recording. The AI will transcribe and analyze in real-time.
                  </p>
                </div>
              </motion.div>
            )}
          </AnimatePresence>

          {/* Navigation */}
          <div className="flex items-center justify-between mt-8">
            <Button
              variant="ghost"
              size="md"
              icon={<ArrowLeft size={16} />}
              onClick={() => step > 0 ? setStep(step - 1) : navigate(-1)}
            >
              {step === 0 ? 'Cancel' : 'Back'}
            </Button>
            {step < steps.length - 1 ? (
              <Button
                size="md"
                icon={<ArrowRight size={16} />}
                disabled={!canProceed()}
                onClick={() => setStep(step + 1)}
              >
                Next
              </Button>
            ) : (
              <Button
                size="md"
                icon={<Mic size={16} />}
                loading={creating}
                onClick={handleCreate}
              >
                Start Meeting
              </Button>
            )}
          </div>
        </Card>
      </motion.div>
    </div>
  );
}

function ReviewRow({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-center justify-between py-2 border-b border-[var(--color-outline)] last:border-0">
      <span className="text-xs text-[var(--color-on-surface-variant)]">{label}</span>
      <span className="text-sm font-medium">{value}</span>
    </div>
  );
}

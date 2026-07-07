import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { User, Bot, Shield, Plug, Mic, Palette, Check } from 'lucide-react';
import { Card } from '@/components/Card';
import { Button } from '@/components/Button';
import { Input } from '@/components/Input';
import { Badge } from '@/components/Badge';
import { authApi, integrationsApi } from '@/api';
import { useTheme } from '@/design-system/ThemeProvider';
import { useNotifications } from '@/components/NotificationContainer';

type Section = 'profile' | 'ai' | 'privacy' | 'integrations' | 'audio' | 'theme';

const sections: { key: Section; icon: React.ReactNode; label: string }[] = [
  { key: 'profile', icon: <User size={16} />, label: 'Profile' },
  { key: 'ai', icon: <Bot size={16} />, label: 'AI Preferences' },
  { key: 'privacy', icon: <Shield size={16} />, label: 'Privacy' },
  { key: 'integrations', icon: <Plug size={16} />, label: 'Integrations' },
  { key: 'audio', icon: <Mic size={16} />, label: 'Audio' },
  { key: 'theme', icon: <Palette size={16} />, label: 'Theme' },
];

export function SettingsScreen() {
  const [section, setSection] = useState<Section>('profile');

  return (
    <div className="h-full flex">
      {/* Sidebar */}
      <div className="w-56 border-r border-[var(--color-outline)] bg-[var(--color-surface)] p-3">
        <h2 className="text-sm font-semibold px-3 py-2 mb-2">Settings</h2>
        {sections.map((s) => (
          <button
            key={s.key}
            onClick={() => setSection(s.key)}
            className={`w-full flex items-center gap-2.5 px-3 h-9 rounded-lg text-sm font-medium transition-colors ${
              section === s.key
                ? 'bg-[var(--color-primary)]/12 text-[var(--color-primary)]'
                : 'text-[var(--color-on-surface-variant)] hover:bg-[var(--color-surface-hover)]'
            }`}
          >
            {s.icon}
            {s.label}
          </button>
        ))}
      </div>

      {/* Content */}
      <div className="flex-1 overflow-y-auto p-6">
        <div className="max-w-2xl mx-auto">
          {section === 'profile' && <ProfileSection />}
          {section === 'ai' && <AIPreferencesSection />}
          {section === 'privacy' && <PrivacySection />}
          {section === 'integrations' && <IntegrationsSection />}
          {section === 'audio' && <AudioSection />}
          {section === 'theme' && <ThemeSection />}
        </div>
      </div>
    </div>
  );
}

function ProfileSection() {
  const { show } = useNotifications();
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [role, setRole] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    authApi.me().then(({ data }) => {
      setName(data.full_name);
      setEmail(data.email);
      setRole(data.role);
      setLoading(false);
    }).catch(() => setLoading(false));
  }, []);

  if (loading) return <p className="text-sm text-[var(--color-on-surface-variant)]">Loading...</p>;

  return (
    <div className="space-y-4">
      <h2 className="text-lg font-semibold">Profile</h2>
      <Card variant="elevated">
        <div className="flex items-center gap-4 mb-6">
          <div className="w-16 h-16 rounded-full bg-gradient-to-br from-[var(--color-primary)] to-[var(--color-accent)] flex items-center justify-center text-white text-xl font-bold">
            {name[0]?.toUpperCase()}
          </div>
          <Button variant="outline" size="sm">Change Avatar</Button>
        </div>
        <div className="space-y-3">
          <Input label="Full Name" value={name} onChange={(e) => setName(e.target.value)} />
          <Input label="Email" value={email} onChange={(e) => setEmail(e.target.value)} />
          <Input label="Role" value={role} onChange={(e) => setRole(e.target.value)} />
          <Button onClick={() => show({ type: 'success', title: 'Profile saved' })}>Save Changes</Button>
        </div>
      </Card>
    </div>
  );
}

function AIPreferencesSection() {
  const [model, setModel] = useState('gpt-4o');
  const [language, setLanguage] = useState('en');
  const [autoTasks, setAutoTasks] = useState(true);
  const [autoInsights, setAutoInsights] = useState(true);

  return (
    <div className="space-y-4">
      <h2 className="text-lg font-semibold">AI Preferences</h2>
      <Card variant="elevated">
        <div className="space-y-4">
          <div>
            <label className="text-xs font-medium text-[var(--color-on-surface-variant)]">AI Model</label>
            <select value={model} onChange={(e) => setModel(e.target.value)} className="w-full h-10 px-3 mt-1 rounded-lg bg-[var(--color-surface-hover)] border border-[var(--color-outline)] text-sm">
              <option value="gpt-4o">GPT-4o (OpenAI)</option>
              <option value="gpt-4o-mini">GPT-4o Mini</option>
              <option value="gemini-pro">Gemini Pro (Google)</option>
              <option value="llama3">Llama 3 (Local/Ollama)</option>
            </select>
          </div>
          <div>
            <label className="text-xs font-medium text-[var(--color-on-surface-variant)]">Language</label>
            <select value={language} onChange={(e) => setLanguage(e.target.value)} className="w-full h-10 px-3 mt-1 rounded-lg bg-[var(--color-surface-hover)] border border-[var(--color-outline)] text-sm">
              <option value="en">English</option>
              <option value="it">Italian</option>
              <option value="es">Spanish</option>
              <option value="fr">French</option>
              <option value="de">German</option>
            </select>
          </div>
          <Toggle label="Auto-extract tasks" value={autoTasks} onChange={setAutoTasks} />
          <Toggle label="Auto-extract insights" value={autoInsights} onChange={setAutoInsights} />
        </div>
      </Card>
    </div>
  );
}

function PrivacySection() {
  const [encryption, setEncryption] = useState(true);
  const [localOnly, setLocalOnly] = useState(false);
  const [redactPII, setRedactPII] = useState(true);

  return (
    <div className="space-y-4">
      <h2 className="text-lg font-semibold">Privacy & Security</h2>
      <Card variant="elevated">
        <div className="space-y-4">
          <Toggle label="AES-256 encryption at rest" value={encryption} onChange={setEncryption} />
          <Toggle label="Local-only mode (no cloud sync)" value={localOnly} onChange={setLocalOnly} />
          <Toggle label="Auto-redact PII in transcripts" value={redactPII} onChange={setRedactPII} />
        </div>
      </Card>
      <Card>
        <h3 className="text-sm font-semibold mb-2">Data Retention</h3>
        <select className="w-full h-10 px-3 rounded-lg bg-[var(--color-surface-hover)] border border-[var(--color-outline)] text-sm">
          <option>30 days</option>
          <option>90 days</option>
          <option>1 year</option>
          <option>Forever</option>
        </select>
      </Card>
    </div>
  );
}

function IntegrationsSection() {
  const { show } = useNotifications();
  const [integrations, setIntegrations] = useState([
    { name: 'Google Workspace', icon: '🔵', connected: false },
    { name: 'Slack', icon: '💬', connected: false },
    { name: 'Microsoft 365', icon: '🟦', connected: false },
  ]);

  const handleConnect = async (name: string, idx: number) => {
    try {
      if (name === 'Google Workspace') {
        const { data } = await integrationsApi.googleAuthStart();
        window.open(data.auth_url, '_blank');
        show({ type: 'info', title: 'Google auth started' });
      } else if (name === 'Slack') {
        await integrationsApi.testSlack('#general');
        show({ type: 'success', title: 'Slack connected' });
        setIntegrations((prev) => prev.map((it, i) => i === idx ? { ...it, connected: true } : it));
      }
    } catch {
      show({ type: 'error', title: 'Connection failed' });
    }
  };

  return (
    <div className="space-y-4">
      <h2 className="text-lg font-semibold">Integrations</h2>
      {integrations.map((int, idx) => (
        <Card key={int.name} variant="elevated">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <span className="text-2xl">{int.icon}</span>
              <div>
                <p className="text-sm font-medium">{int.name}</p>
                <Badge label={int.connected ? 'Connected' : 'Not connected'} variant={int.connected ? 'success' : 'default'} size="sm" />
              </div>
            </div>
            <Button variant={int.connected ? 'ghost' : 'primary'} size="sm" onClick={() => int.connected ? setIntegrations((p) => p.map((it, i) => i === idx ? { ...it, connected: false } : it)) : handleConnect(int.name, idx)}>
              {int.connected ? 'Disconnect' : 'Connect'}
            </Button>
          </div>
        </Card>
      ))}
    </div>
  );
}

function AudioSection() {
  const [noiseSuppression, setNoiseSuppression] = useState(true);
  const [vad, setVad] = useState(true);
  const [quality, setQuality] = useState('high');

  return (
    <div className="space-y-4">
      <h2 className="text-lg font-semibold">Audio Settings</h2>
      <Card variant="elevated">
        <div className="space-y-4">
          <Toggle label="Noise suppression (RNNoise)" value={noiseSuppression} onChange={setNoiseSuppression} />
          <Toggle label="Voice Activity Detection" value={vad} onChange={setVad} />
          <div>
            <label className="text-xs font-medium text-[var(--color-on-surface-variant)]">Recording Quality</label>
            <select value={quality} onChange={(e) => setQuality(e.target.value)} className="w-full h-10 px-3 mt-1 rounded-lg bg-[var(--color-surface-hover)] border border-[var(--color-outline)] text-sm">
              <option value="low">Low (16kHz)</option>
              <option value="medium">Medium (32kHz)</option>
              <option value="high">High (48kHz)</option>
            </select>
          </div>
        </div>
      </Card>
    </div>
  );
}

function ThemeSection() {
  const { mode, setMode } = useTheme();

  return (
    <div className="space-y-4">
      <h2 className="text-lg font-semibold">Theme</h2>
      <Card variant="elevated">
        <div className="space-y-3">
          {(['dark', 'light'] as const).map((m) => (
            <button
              key={m}
              onClick={() => setMode(m)}
              className={`w-full flex items-center justify-between p-4 rounded-lg border transition-colors ${
                mode === m ? 'border-[var(--color-primary)] bg-[var(--color-primary)]/5' : 'border-[var(--color-outline)]'
              }`}
            >
              <span className="text-sm font-medium capitalize">{m} Mode</span>
              {mode === m && <Check size={18} className="text-[var(--color-primary)]" />}
            </button>
          ))}
        </div>
      </Card>
    </div>
  );
}

function Toggle({ label, value, onChange }: { label: string; value: boolean; onChange: (v: boolean) => void }) {
  return (
    <div className="flex items-center justify-between">
      <span className="text-sm">{label}</span>
      <button
        onClick={() => onChange(!value)}
        className={`w-10 h-6 rounded-full transition-colors relative ${value ? 'bg-[var(--color-primary)]' : 'bg-[var(--color-surface-hover)]'}`}
      >
        <motion.div
          animate={{ x: value ? 18 : 2 }}
          className="absolute top-1 w-4 h-4 rounded-full bg-white shadow"
        />
      </button>
    </div>
  );
}

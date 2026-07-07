import { useQuery } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { FolderOpen, CheckSquare, Lightbulb, Clock, Plus, TrendingUp } from 'lucide-react';
import { meetingsApi, tasksApi, insightsApi } from '@/api';
import { Card } from '@/components/Card';
import { Badge } from '@/components/Badge';
import { Button } from '@/components/Button';
import { statusColors } from '@/design-system/tokens';
import type { Meeting } from '@/types';

export function DashboardScreen() {
  const navigate = useNavigate();

  const { data: meetings = [] } = useQuery({
    queryKey: ['meetings'],
    queryFn: () => meetingsApi.list({ limit: 20 }).then((r) => r.data),
    refetchInterval: 10_000,
  });

  const { data: tasks = [] } = useQuery({
    queryKey: ['tasks', 'dashboard'],
    queryFn: () => tasksApi.list({ status: 'pending', limit: 100 }).then((r) => r.data),
    refetchInterval: 15_000,
  });

  const { data: insights = [] } = useQuery({
    queryKey: ['insights', 'dashboard'],
    queryFn: () => insightsApi.list({ limit: 100 }).then((r) => r.data),
    refetchInterval: 15_000,
  });

  const totalHours = meetings.reduce((acc, m) => acc + (m.duration_seconds || 0), 0) / 3600;

  const kpis = [
    { icon: <FolderOpen size={20} />, label: 'Meetings', value: meetings.length, trend: '+12%', color: 'var(--color-primary)' },
    { icon: <Clock size={20} />, label: 'Hours', value: Math.floor(totalHours), trend: '+8%', color: 'var(--color-accent)' },
    { icon: <CheckSquare size={20} />, label: 'Open Tasks', value: tasks.length, trend: `${tasks.length} pending`, color: 'var(--color-warning)' },
    { icon: <Lightbulb size={20} />, label: 'Insights', value: insights.length, trend: `${insights.length} total`, color: 'var(--color-success)' },
  ];

  const recentMeetings = meetings.slice(0, 8);

  return (
    <div className="h-full overflow-y-auto p-6 gradient-mesh">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
        <div className="min-w-0">
          <h1 className="text-2xl font-bold tracking-tight text-balance">Dashboard</h1>
          <p className="text-sm text-[var(--color-on-surface-variant)] mt-1 text-balance">
            Welcome back — here's your meeting intelligence overview
          </p>
        </div>
        <Button icon={<Plus size={18} />} onClick={() => navigate('/live/new')} className="shrink-0">
          New Meeting
        </Button>
      </div>

      {/* KPIs */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        {kpis.map((kpi, i) => (
          <motion.div
            key={kpi.label}
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: i * 0.05, duration: 0.3 }}
          >
            <Card variant="elevated" className="relative overflow-hidden">
              <div className="flex items-start justify-between">
                <div>
                  <p className="text-xs text-[var(--color-on-surface-variant)] font-medium">{kpi.label}</p>
                  <p className="text-3xl font-bold mt-2 tabular-nums">{kpi.value}</p>
                  <div className="flex items-center gap-1 mt-2">
                    <TrendingUp size={12} className="text-[var(--color-success)]" />
                    <span className="text-xs text-[var(--color-on-surface-variant)]">{kpi.trend}</span>
                  </div>
                </div>
                <div
                  className="w-10 h-10 rounded-xl flex items-center justify-center"
                  style={{ backgroundColor: `${kpi.color}15`, color: kpi.color }}
                >
                  {kpi.icon}
                </div>
              </div>
            </Card>
          </motion.div>
        ))}
      </div>

      {/* Recent Meetings */}
      <Card variant="elevated">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold">Recent Meetings</h2>
          <Button variant="ghost" size="sm" onClick={() => navigate('/meetings')}>View all</Button>
        </div>

        {recentMeetings.length === 0 ? (
          <div className="py-16 text-center">
            <FolderOpen size={40} className="mx-auto text-[var(--color-on-surface-variant)] opacity-50" />
            <p className="mt-3 text-sm text-[var(--color-on-surface-variant)]">No meetings yet</p>
            <Button size="sm" className="mt-4" onClick={() => navigate('/live/new')}>Start your first meeting</Button>
          </div>
        ) : (
          <div className="space-y-2">
            {recentMeetings.map((m: Meeting) => {
              const status = statusColors[m.status] || statusColors.created;
              return (
                <motion.div
                  key={m.id}
                  whileHover={{ x: 4 }}
                  onClick={() => navigate(`/meetings/${m.id}`)}
                  className="flex items-center gap-4 p-3 rounded-lg hover:bg-[var(--color-surface-hover)] cursor-pointer transition-colors"
                >
                  <div className="w-10 h-10 rounded-lg bg-[var(--color-primary)]/10 flex items-center justify-center text-[var(--color-primary)]">
                    <FolderOpen size={18} />
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium truncate">{m.title || 'Untitled Meeting'}</p>
                    <p className="text-xs text-[var(--color-on-surface-variant)]">
                      {m.type} · {new Date(m.created_at).toLocaleDateString()}
                    </p>
                  </div>
                  {m.duration_seconds && (
                    <span className="text-xs text-[var(--color-on-surface-variant)] tabular-nums">
                      {Math.floor(m.duration_seconds / 60)}m
                    </span>
                  )}
                  <Badge label={m.status} variant={m.status === 'completed' ? 'success' : 'info'} size="sm" />
                </motion.div>
              );
            })}
          </div>
        )}
      </Card>
    </div>
  );
}

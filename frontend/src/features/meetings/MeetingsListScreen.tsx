import { useQuery } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { Plus, FolderOpen, Clock } from 'lucide-react';
import { meetingsApi } from '@/api';
import { Card } from '@/components/Card';
import { Badge } from '@/components/Badge';
import { Button } from '@/components/Button';
import { statusColors } from '@/design-system/tokens';
import type { Meeting } from '@/types';

export function MeetingsListScreen() {
  const navigate = useNavigate();
  const { data: meetings = [], isLoading } = useQuery({
    queryKey: ['meetings-list'],
    queryFn: () => meetingsApi.list({ limit: 50 }).then((r) => r.data),
  });

  return (
    <div className="h-full overflow-y-auto p-6">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Meetings</h1>
          <p className="text-sm text-[var(--color-on-surface-variant)] mt-1">{meetings.length} total</p>
        </div>
        <Button icon={<Plus size={18} />} onClick={() => navigate('/live/new')}>New Meeting</Button>
      </div>

      {isLoading ? (
        <div className="space-y-3">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-20 rounded-xl bg-[var(--color-surface)] animate-pulse" />
          ))}
        </div>
      ) : meetings.length === 0 ? (
        <Card className="py-20 text-center">
          <FolderOpen size={40} className="mx-auto text-[var(--color-on-surface-variant)] opacity-30" />
          <p className="mt-4 text-sm text-[var(--color-on-surface-variant)]">No meetings yet</p>
          <Button className="mt-4" onClick={() => navigate('/live/new')}>Start a meeting</Button>
        </Card>
      ) : (
        <div className="grid grid-cols-2 gap-4">
          {meetings.map((m: Meeting, i) => {
            const status = statusColors[m.status] || statusColors.created;
            return (
              <motion.div
                key={m.id}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: i * 0.03 }}
                onClick={() => navigate(`/meetings/${m.id}`)}
              >
                <Card interactive>
                  <div className="flex items-start gap-3">
                    <div className="w-10 h-10 rounded-lg bg-[var(--color-primary)]/10 flex items-center justify-center text-[var(--color-primary)]">
                      <FolderOpen size={18} />
                    </div>
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-semibold truncate">{m.title || 'Untitled'}</p>
                      <p className="text-xs text-[var(--color-on-surface-variant)] mt-0.5">{m.type}</p>
                      <div className="flex items-center gap-2 mt-2">
                        <Badge label={m.status} variant={m.status === 'completed' ? 'success' : 'info'} size="sm" />
                        {m.duration_seconds && (
                          <span className="flex items-center gap-1 text-xs text-[var(--color-on-surface-variant)]">
                            <Clock size={12} />{Math.floor(m.duration_seconds / 60)}m
                          </span>
                        )}
                      </div>
                    </div>
                  </div>
                </Card>
              </motion.div>
            );
          })}
        </div>
      )}
    </div>
  );
}

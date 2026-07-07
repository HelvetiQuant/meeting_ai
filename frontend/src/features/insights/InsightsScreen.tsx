import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import { Lightbulb, Filter } from 'lucide-react';
import { insightsApi } from '@/api';
import { Card } from '@/components/Card';
import { Badge } from '@/components/Badge';
import { ConfidenceBar } from '@/components/ConfidenceBar';
import type { Insight } from '@/types';

const insightTypes = ['all', 'summary', 'entities', 'sales_intelligence', 'action_items', 'decisions'];

export function InsightsScreen() {
  const [filter, setFilter] = useState('all');

  const { data: insights = [] } = useQuery({
    queryKey: ['insights', 'all', filter],
    queryFn: () =>
      insightsApi.list({ insight_type: filter === 'all' ? undefined : filter, limit: 100 }).then((r) => r.data),
    refetchInterval: 15_000,
  });

  return (
    <div className="h-full flex flex-col">
      <div className="h-14 flex items-center justify-between px-6 border-b border-[var(--color-outline)]">
        <div>
          <h1 className="text-lg font-bold">AI Insights</h1>
          <p className="text-xs text-[var(--color-on-surface-variant)]">{insights.length} insights across all meetings</p>
        </div>
        <div className="flex items-center gap-2">
          <Filter size={14} className="text-[var(--color-on-surface-variant)]" />
          <select
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
            className="h-8 px-3 rounded-lg bg-[var(--color-surface-hover)] border border-[var(--color-outline)] text-xs"
          >
            {insightTypes.map((t) => (
              <option key={t} value={t}>{t.replace('_', ' ').replace(/\b\w/g, (c) => c.toUpperCase())}</option>
            ))}
          </select>
        </div>
      </div>

      <div className="flex-1 overflow-y-auto p-6">
        {insights.length === 0 ? (
          <div className="h-full flex flex-col items-center justify-center text-center">
            <Lightbulb size={40} className="text-[var(--color-on-surface-variant)] opacity-30" />
            <p className="mt-4 text-sm font-medium">No insights yet</p>
            <p className="mt-1 text-xs text-[var(--color-on-surface-variant)]">AI insights will appear after meeting processing</p>
          </div>
        ) : (
          <div className="max-w-3xl mx-auto space-y-3">
            {insights.map((ins: Insight, i) => (
              <motion.div key={ins.id} initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.03 }}>
                <Card variant="elevated">
                  <div className="flex items-start justify-between mb-2">
                    <div className="flex items-center gap-2">
                      <Badge label={ins.insight_type} variant="primary" size="sm" />
                      {ins.meeting_title && (
                        <span className="text-xs text-[var(--color-on-surface-variant)]">{ins.meeting_title}</span>
                      )}
                    </div>
                    <span className="text-[10px] text-[var(--color-on-surface-variant)]">
                      {new Date(ins.created_at).toLocaleDateString()}
                    </span>
                  </div>
                  <p className="text-sm mt-2">
                    {String(ins.data?.summary || ins.data?.text || JSON.stringify(ins.data).slice(0, 200))}
                  </p>
                  <ConfidenceBar value={ins.confidence} label="Confidence" className="mt-3" />
                </Card>
              </motion.div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

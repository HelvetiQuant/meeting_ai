import { useQuery } from "@tanstack/react-query";
import { motion } from "framer-motion";
import { Sparkles, TrendingUp, Brain } from "lucide-react";
import { fetchInsights } from "../api/endpoints";
import type { Insight } from "../api/types";

const TYPE_ICON: Record<string, typeof Sparkles> = {
  summary: Brain,
  sales_intelligence: TrendingUp,
  sentiment: Sparkles,
};

export default function InsightsScreen() {
  const { data: insights, isLoading } = useQuery({
    queryKey: ["insights"],
    queryFn: fetchInsights,
  });

  return (
    <div className="flex h-full flex-col p-8">
      <header className="mb-6">
        <h1 className="text-2xl font-bold text-white">Insights</h1>
        <p className="text-sm text-slate-400">
          AI-generated intelligence across your meetings
        </p>
      </header>

      {isLoading ? (
        <div className="grid grid-cols-2 gap-4">
          {Array.from({ length: 4 }).map((_, i) => (
            <div key={i} className="skeleton h-40 rounded-2xl" />
          ))}
        </div>
      ) : insights && insights.length > 0 ? (
        <div className="grid grid-cols-2 gap-4 overflow-y-auto pr-2">
          {insights.map((it: Insight, i: number) => {
            const Icon = TYPE_ICON[it.insight_type] ?? Sparkles;
            return (
              <motion.div
                key={it.id}
                initial={{ opacity: 0, scale: 0.96 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ delay: i * 0.05 }}
                className="glass rounded-2xl p-5"
              >
                <div className="mb-3 flex items-center gap-2">
                  <div className="grid h-9 w-9 place-items-center rounded-lg bg-brand/20 text-brand">
                    <Icon size={18} />
                  </div>
                  <div>
                    <p className="text-sm font-semibold capitalize text-slate-100">
                      {it.insight_type.replace(/_/g, " ")}
                    </p>
                    <p className="text-xs text-slate-500">
                      {it.meeting_title ?? "Meeting"}
                    </p>
                  </div>
                </div>
                <pre className="max-h-40 overflow-y-auto whitespace-pre-wrap rounded-lg bg-bg/50 p-3 text-xs text-slate-300">
                  {JSON.stringify(it.data, null, 2)}
                </pre>
              </motion.div>
            );
          })}
        </div>
      ) : (
        <div className="flex flex-1 flex-col items-center justify-center text-slate-500">
          <Sparkles size={48} className="mb-3 opacity-40" />
          <p>No insights yet. Process a meeting to generate them.</p>
        </div>
      )}
    </div>
  );
}

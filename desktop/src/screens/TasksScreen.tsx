import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { motion, AnimatePresence } from "framer-motion";
import { Check, Circle, Flag } from "lucide-react";
import { fetchTasks, updateTask } from "../api/endpoints";
import type { Task } from "../api/types";

const PRIORITY_COLOR: Record<string, string> = {
  high: "text-red-400",
  medium: "text-amber-400",
  low: "text-slate-400",
};

const FILTERS = ["all", "pending", "in_progress", "done"] as const;
type Filter = (typeof FILTERS)[number];

export default function TasksScreen() {
  const qc = useQueryClient();
  const [filter, setFilter] = useState<Filter>("all");

  const { data: tasks, isLoading } = useQuery({
    queryKey: ["tasks"],
    queryFn: fetchTasks,
  });

  const toggle = useMutation({
    mutationFn: (t: Task) =>
      updateTask(t.id, { status: t.status === "done" ? "pending" : "done" }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["tasks"] }),
  });

  const filtered =
    tasks?.filter((t: Task) => filter === "all" || t.status === filter) ?? [];

  return (
    <div className="flex h-full flex-col p-8">
      <header className="mb-6">
        <h1 className="text-2xl font-bold text-white">Tasks</h1>
        <p className="text-sm text-slate-400">{filtered.length} items</p>
      </header>

      <div className="mb-4 flex gap-2">
        {FILTERS.map((f) => (
          <button
            key={f}
            onClick={() => setFilter(f)}
            className={`rounded-full px-4 py-1.5 text-xs font-medium capitalize transition ${
              filter === f
                ? "bg-brand text-white"
                : "bg-bg-card/60 text-slate-400 hover:text-slate-200"
            }`}
          >
            {f.replace("_", " ")}
          </button>
        ))}
      </div>

      {isLoading ? (
        <div className="space-y-2">
          {Array.from({ length: 5 }).map((_, i) => (
            <div key={i} className="skeleton h-16 rounded-xl" />
          ))}
        </div>
      ) : (
        <div className="flex-1 space-y-2 overflow-y-auto pr-2">
          <AnimatePresence>
            {filtered.map((t: Task, i: number) => (
              <motion.div
                key={t.id}
                layout
                initial={{ opacity: 0, x: -16 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: 16 }}
                transition={{ delay: i * 0.03 }}
                className="glass flex items-center gap-3 rounded-xl p-4"
              >
                <button
                  onClick={() => toggle.mutate(t)}
                  className="text-brand transition hover:scale-110"
                >
                  {t.status === "done" ? (
                    <Check size={20} className="text-emerald-400" />
                  ) : (
                    <Circle size={20} />
                  )}
                </button>
                <div className="flex-1">
                  <p
                    className={`text-sm ${
                      t.status === "done"
                        ? "text-slate-500 line-through"
                        : "text-slate-100"
                    }`}
                  >
                    {t.description}
                  </p>
                  {t.assignee_name && (
                    <p className="text-xs text-slate-500">{t.assignee_name}</p>
                  )}
                </div>
                <span
                  className={`flex items-center gap-1 text-xs ${
                    PRIORITY_COLOR[t.priority]
                  }`}
                >
                  <Flag size={12} /> {t.priority}
                </span>
              </motion.div>
            ))}
          </AnimatePresence>
          {filtered.length === 0 && (
            <p className="py-12 text-center text-slate-500">No tasks here.</p>
          )}
        </div>
      )}
    </div>
  );
}

import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { motion } from "framer-motion";
import { useNavigate } from "react-router-dom";
import { Plus, Clock, Tag, Calendar, Lock, Building2 } from "lucide-react";
import { fetchMeetings } from "../api/endpoints";
import type { Meeting } from "../api/types";
import NewMeetingModal from "../components/NewMeetingModal";

const STATUS_COLOR: Record<string, string> = {
  created: "bg-slate-500/20 text-slate-300",
  recording: "bg-red-500/20 text-red-300",
  processing: "bg-amber-500/20 text-amber-300",
  completed: "bg-emerald-500/20 text-emerald-300",
};

export default function MeetingsScreen() {
  const qc = useQueryClient();
  const navigate = useNavigate();
  const [modalOpen, setModalOpen] = useState(false);

  const { data: meetings, isLoading } = useQuery({
    queryKey: ["meetings"],
    queryFn: fetchMeetings,
  });

  return (
    <div className="flex h-full flex-col p-8">
      <header className="mb-6 flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Meetings</h1>
          <p className="text-sm text-slate-400">
            {meetings?.length ?? 0} total
          </p>
        </div>
        <div className="flex items-center gap-2">
          <motion.button
            whileHover={{ scale: 1.04 }}
            whileTap={{ scale: 0.96 }}
            onClick={() => setModalOpen(true)}
            className="flex items-center gap-2 rounded-xl bg-gradient-to-r from-brand to-accent px-4 py-2.5 text-sm font-semibold text-white shadow-glow"
          >
            <Plus size={16} />
            New Meeting
          </motion.button>
        </div>
      </header>

      {isLoading ? (
        <div className="grid grid-cols-2 gap-4 lg:grid-cols-3">
          {Array.from({ length: 6 }).map((_, i) => (
            <div key={i} className="skeleton h-32 rounded-2xl" />
          ))}
        </div>
      ) : meetings && meetings.length > 0 ? (
        <div className="grid grid-cols-2 gap-4 overflow-y-auto pr-2 lg:grid-cols-3">
          {meetings.map((m: Meeting, i: number) => (
            <motion.div
              key={m.id}
              initial={{ opacity: 0, y: 16 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: i * 0.04 }}
              whileHover={{ y: -4 }}
              onClick={() => navigate(`/live?meeting=${m.id}`)}
              className="glass cursor-pointer rounded-2xl p-5 transition hover:shadow-glow"
            >
              <div className="mb-3 flex items-start justify-between">
                <h3 className="line-clamp-2 text-sm font-semibold text-slate-100">
                  {m.title || "Untitled"}
                </h3>
                <div className="flex items-center gap-1.5">
                  {m.is_confidential && (
                    <span className="flex items-center gap-1 rounded-full bg-brand/20 px-2 py-0.5 text-[10px] font-medium text-brand-light">
                      <Lock size={10} />
                    </span>
                  )}
                  <span
                    className={`rounded-full px-2.5 py-1 text-[10px] font-medium ${
                      STATUS_COLOR[m.status] ?? STATUS_COLOR.created
                    }`}
                  >
                    {m.status}
                  </span>
                </div>
              </div>
              <div className="space-y-1.5 text-xs text-slate-500">
                {m.company && (
                  <p className="flex items-center gap-1.5">
                    <Building2 size={12} /> {m.company}
                    {m.department && ` · ${m.department}`}
                  </p>
                )}
                <p className="flex items-center gap-1.5">
                  <Tag size={12} /> {m.type}
                </p>
                <p className="flex items-center gap-1.5">
                  <Clock size={12} />
                  {m.duration_seconds
                    ? `${Math.round(m.duration_seconds / 60)} min`
                    : "—"}
                </p>
                <p className="flex items-center gap-1.5">
                  <Calendar size={12} />
                  {new Date(m.created_at).toLocaleDateString()}
                </p>
              </div>
            </motion.div>
          ))}
        </div>
      ) : (
        <div className="flex flex-1 flex-col items-center justify-center text-slate-500">
          <Calendar size={48} className="mb-3 opacity-40" />
          <p>No meetings yet. Start your first one.</p>
        </div>
      )}
      <NewMeetingModal open={modalOpen} onClose={() => setModalOpen(false)} />
    </div>
  );
}

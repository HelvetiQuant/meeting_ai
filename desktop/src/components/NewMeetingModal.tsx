import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { X, Lock, Loader2, Building2, Users, UserCog, Monitor, Smartphone, Globe, Upload } from "lucide-react";
import { createMeeting } from "../api/endpoints";
import { useNavigate } from "react-router-dom";

interface Props {
  open: boolean;
  onClose: () => void;
}

const SOURCE_OPTIONS = [
  { value: "desktop", label: "Desktop", icon: Monitor },
  { value: "phone", label: "Phone", icon: Smartphone },
  { value: "web", label: "Web", icon: Globe },
  { value: "upload", label: "Upload", icon: Upload },
];

export default function NewMeetingModal({ open, onClose }: Props) {
  const navigate = useNavigate();
  const [title, setTitle] = useState("");
  const [company, setCompany] = useState("");
  const [department, setDepartment] = useState("");
  const [personInCharge, setPersonInCharge] = useState("");
  const [source, setSource] = useState("desktop");
  const [isConfidential, setIsConfidential] = useState(false);
  const [passphrase, setPassphrase] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const wordCount = passphrase.trim().split(/\s+/).filter(Boolean).length;

  async function handleSubmit() {
    setError(null);
    if (isConfidential && wordCount !== 5) {
      setError("Passphrase must be exactly 5 words.");
      return;
    }
    setLoading(true);
    try {
      const meeting = await createMeeting({
        title: title || "Untitled meeting",
        company: company || undefined,
        department: department || undefined,
        person_in_charge: personInCharge || undefined,
        source,
        is_confidential: isConfidential,
        passphrase: isConfidential ? passphrase : undefined,
      });
      onClose();
      navigate(`/live?meeting=${meeting.id}`);
    } catch (err: any) {
      setError(err?.response?.data?.detail ?? "Failed to create meeting");
    } finally {
      setLoading(false);
    }
  }

  return (
    <AnimatePresence>
      {open && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm"
          onClick={onClose}
        >
          <motion.div
            initial={{ scale: 0.95, y: 20 }}
            animate={{ scale: 1, y: 0 }}
            exit={{ scale: 0.95, y: 20 }}
            onClick={(e) => e.stopPropagation()}
            className="w-full max-w-lg rounded-2xl border border-white/10 bg-bg-card p-6 shadow-2xl"
          >
            <div className="mb-4 flex items-center justify-between">
              <h2 className="text-lg font-semibold text-white">New Meeting</h2>
              <button onClick={onClose} className="text-slate-400 hover:text-white">
                <X size={20} />
              </button>
            </div>

            <div className="space-y-4">
              {/* Title */}
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-400">Title</label>
                <input
                  placeholder="Untitled meeting"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  className="w-full rounded-xl border border-white/10 bg-white/5 px-4 py-2.5 text-sm text-white outline-none focus:border-brand/60"
                />
              </div>

              {/* Archival fields */}
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="mb-1 flex items-center gap-1 text-xs font-medium text-slate-400">
                    <Building2 size={12} /> Company
                  </label>
                  <input
                    placeholder="Acme Corp"
                    value={company}
                    onChange={(e) => setCompany(e.target.value)}
                    className="w-full rounded-xl border border-white/10 bg-white/5 px-3 py-2 text-sm text-white outline-none focus:border-brand/60"
                  />
                </div>
                <div>
                  <label className="mb-1 flex items-center gap-1 text-xs font-medium text-slate-400">
                    <Users size={12} /> Department
                  </label>
                  <input
                    placeholder="Engineering"
                    value={department}
                    onChange={(e) => setDepartment(e.target.value)}
                    className="w-full rounded-xl border border-white/10 bg-white/5 px-3 py-2 text-sm text-white outline-none focus:border-brand/60"
                  />
                </div>
                <div>
                  <label className="mb-1 flex items-center gap-1 text-xs font-medium text-slate-400">
                    <UserCog size={12} /> Person in charge
                  </label>
                  <input
                    placeholder="John Doe"
                    value={personInCharge}
                    onChange={(e) => setPersonInCharge(e.target.value)}
                    className="w-full rounded-xl border border-white/10 bg-white/5 px-3 py-2 text-sm text-white outline-none focus:border-brand/60"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium text-slate-400">Source</label>
                  <select
                    value={source}
                    onChange={(e) => setSource(e.target.value)}
                    className="w-full rounded-xl border border-white/10 bg-white/5 px-3 py-2 text-sm text-white outline-none focus:border-brand/60"
                  >
                    {SOURCE_OPTIONS.map((s) => (
                      <option key={s.value} value={s.value} className="bg-bg-card">
                        {s.label}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              {/* Confidential toggle */}
              <div className="rounded-xl border border-white/10 bg-white/5 p-4">
                <label className="flex cursor-pointer items-center gap-3">
                  <button
                    type="button"
                    onClick={() => setIsConfidential(!isConfidential)}
                    className={`flex h-6 w-11 items-center rounded-full transition ${
                      isConfidential ? "bg-brand" : "bg-slate-600"
                    }`}
                  >
                    <motion.div
                      layout
                      className={`h-5 w-5 rounded-full bg-white shadow ${isConfidential ? "ml-5" : "ml-0.5"}`}
                    />
                  </button>
                  <div className="flex items-center gap-2">
                    <Lock size={14} className={isConfidential ? "text-brand" : "text-slate-500"} />
                    <span className="text-sm font-medium text-white">Confidential meeting</span>
                  </div>
                </label>

                <AnimatePresence>
                  {isConfidential && (
                    <motion.div
                      initial={{ height: 0, opacity: 0 }}
                      animate={{ height: "auto", opacity: 1 }}
                      exit={{ height: 0, opacity: 0 }}
                      className="overflow-hidden"
                    >
                      <div className="mt-3">
                        <label className="mb-1 block text-xs font-medium text-slate-400">
                          5-word passphrase (voice or text)
                        </label>
                        <input
                          placeholder="e.g. the quick brown fox jumps"
                          value={passphrase}
                          onChange={(e) => setPassphrase(e.target.value)}
                          className={`w-full rounded-xl border bg-white/5 px-4 py-2.5 text-sm text-white outline-none ${
                            passphrase && wordCount !== 5
                              ? "border-red-500/50 focus:border-red-500"
                              : "border-white/10 focus:border-brand/60"
                          }`}
                        />
                        <p className={`mt-1 text-xs ${wordCount === 5 ? "text-emerald-400" : "text-slate-500"}`}>
                          {wordCount === 5
                            ? "Valid passphrase"
                            : `${wordCount}/5 words`}
                        </p>
                      </div>
                    </motion.div>
                  )}
                </AnimatePresence>
              </div>

              {error && (
                <p className="text-sm text-red-400">{error}</p>
              )}

              {/* Actions */}
              <div className="flex justify-end gap-3 pt-2">
                <button
                  onClick={onClose}
                  className="rounded-xl px-4 py-2 text-sm text-slate-400 hover:text-white"
                >
                  Cancel
                </button>
                <motion.button
                  whileHover={{ scale: 1.03 }}
                  whileTap={{ scale: 0.97 }}
                  onClick={handleSubmit}
                  disabled={loading}
                  className="flex items-center gap-2 rounded-xl bg-gradient-to-r from-brand to-accent px-5 py-2 text-sm font-semibold text-white shadow-glow"
                >
                  {loading && <Loader2 size={16} className="animate-spin" />}
                  Create
                </motion.button>
              </div>
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}

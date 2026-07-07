import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { X, Lock, Loader2, AlertCircle } from "lucide-react";
import { unlockMeeting } from "../api/endpoints";
import type { TranscriptSegment, Insight } from "../api/types";

interface Props {
  meetingId: string;
  open: boolean;
  onClose: () => void;
  onUnlock: (transcript: TranscriptSegment[], insights: Insight[]) => void;
}

export default function UnlockModal({ meetingId, open, onClose, onUnlock }: Props) {
  const [passphrase, setPassphrase] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleUnlock() {
    setError(null);
    setLoading(true);
    try {
      const result = await unlockMeeting(meetingId, passphrase);
      onUnlock(result.transcript, result.insights);
      setPassphrase("");
      onClose();
    } catch (err: any) {
      setError(err?.response?.data?.detail ?? "Failed to unlock meeting");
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
            className="w-full max-w-md rounded-2xl border border-white/10 bg-bg-card p-6 shadow-2xl"
          >
            <div className="mb-4 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Lock size={20} className="text-brand" />
                <h2 className="text-lg font-semibold text-white">Unlock Confidential Meeting</h2>
              </div>
              <button onClick={onClose} className="text-slate-400 hover:text-white">
                <X size={20} />
              </button>
            </div>

            <p className="mb-4 text-sm text-slate-400">
              Enter the 5-word passphrase to decrypt and view this meeting's transcript and insights.
            </p>

            <div>
              <input
                type="password"
                placeholder="five word passphrase here"
                value={passphrase}
                onChange={(e) => setPassphrase(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && handleUnlock()}
                className="w-full rounded-xl border border-white/10 bg-white/5 px-4 py-2.5 text-sm text-white outline-none focus:border-brand/60"
                autoFocus
              />
            </div>

            {error && (
              <motion.div
                initial={{ opacity: 0, y: -5 }}
                animate={{ opacity: 1, y: 0 }}
                className="mt-3 flex items-center gap-2 text-sm text-red-400"
              >
                <AlertCircle size={14} />
                {error}
              </motion.div>
            )}

            <div className="mt-5 flex justify-end gap-3">
              <button
                onClick={onClose}
                className="rounded-xl px-4 py-2 text-sm text-slate-400 hover:text-white"
              >
                Cancel
              </button>
              <motion.button
                whileHover={{ scale: 1.03 }}
                whileTap={{ scale: 0.97 }}
                onClick={handleUnlock}
                disabled={loading || !passphrase.trim()}
                className="flex items-center gap-2 rounded-xl bg-gradient-to-r from-brand to-accent px-5 py-2 text-sm font-semibold text-white shadow-glow disabled:opacity-50"
              >
                {loading ? (
                  <Loader2 size={16} className="animate-spin" />
                ) : (
                  <Lock size={14} />
                )}
                Unlock
              </motion.button>
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}

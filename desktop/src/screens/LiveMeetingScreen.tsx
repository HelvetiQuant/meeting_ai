import { useEffect, useRef, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { useSearchParams } from "react-router-dom";
import { Mic, MicOff, Radio, Lock, Lightbulb, AlertTriangle, MessageSquare } from "lucide-react";
import Avatar, { AvatarState } from "../components/Avatar";
import { API_BASE_URL } from "../api/client";
import { useAuthStore } from "../store/authStore";
import { fetchMeeting, fetchTranscript, fetchInsights } from "../api/endpoints";
import type { Meeting, TranscriptSegment, Insight, Advice, AdviceSuggestion } from "../api/types";
import UnlockModal from "../components/UnlockModal";

interface LiveSegment {
  id: string;
  speaker: string;
  text: string;
}

export default function LiveMeetingScreen() {
  const [params] = useSearchParams();
  const meetingId = params.get("meeting");
  const token = useAuthStore((s) => s.accessToken);

  const [recording, setRecording] = useState(false);
  const [avatarState, setAvatarState] = useState<AvatarState>("idle");
  const [segments, setSegments] = useState<LiveSegment[]>([]);
  const [connected, setConnected] = useState(false);
  const [meeting, setMeeting] = useState<Meeting | null>(null);
  const [isLocked, setIsLocked] = useState(false);
  const [unlockOpen, setUnlockOpen] = useState(false);
  const [decryptedTranscript, setDecryptedTranscript] = useState<TranscriptSegment[] | null>(null);
  const [decryptedInsights, setDecryptedInsights] = useState<Insight[] | null>(null);
  const [advice, setAdvice] = useState<Advice | null>(null);

  const wsRef = useRef<WebSocket | null>(null);
  const mediaRef = useRef<MediaRecorder | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const feedRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    feedRef.current?.scrollTo({
      top: feedRef.current.scrollHeight,
      behavior: "smooth",
    });
  }, [segments]);

  useEffect(() => {
    return () => stopRecording();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (!meetingId) return;
    fetchMeeting(meetingId).then((m) => {
      setMeeting(m);
      if (m.is_confidential) {
        setIsLocked(true);
        setUnlockOpen(true);
      }
    }).catch(() => {});
  }, [meetingId]);

  function openSocket() {
    if (!meetingId) return;
    const wsBase = API_BASE_URL.replace(/^http/, "ws");
    const ws = new WebSocket(
      `${wsBase}/ws/meetings/${meetingId}/live?token=${token ?? ""}`
    );
    ws.onopen = () => setConnected(true);
    ws.onclose = () => setConnected(false);
    ws.onmessage = (event) => {
      try {
        const msg = JSON.parse(event.data);
        if (msg.type === "transcript") {
          setAvatarState("speaking");
          setSegments((prev) => [
            ...prev,
            {
              id: msg.id ?? crypto.randomUUID(),
              speaker: msg.speaker ?? "Speaker",
              text: msg.text ?? "",
            },
          ]);
          setTimeout(() => setAvatarState("listening"), 800);
        } else if (msg.type === "thinking") {
          setAvatarState("thinking");
        } else if (msg.type === "advice" && msg.advice) {
          setAdvice(msg.advice);
          setTimeout(() => setAvatarState("listening"), 1200);
        }
      } catch {
        /* ignore malformed frame */
      }
    };
    wsRef.current = ws;
  }

  async function startRecording() {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
      openSocket();

      const recorder = new MediaRecorder(stream, {
        mimeType: "audio/webm;codecs=opus",
      });
      recorder.ondataavailable = async (e) => {
        if (e.data.size > 0 && wsRef.current?.readyState === WebSocket.OPEN) {
          const buf = await e.data.arrayBuffer();
          wsRef.current.send(buf);
        }
      };
      recorder.start(1000); // 1s chunks
      mediaRef.current = recorder;
      setRecording(true);
      setAvatarState("listening");
    } catch (err) {
      console.error("Microphone access failed", err);
    }
  }

  function stopRecording() {
    mediaRef.current?.stop();
    streamRef.current?.getTracks().forEach((t) => t.stop());
    wsRef.current?.close();
    mediaRef.current = null;
    streamRef.current = null;
    wsRef.current = null;
    setRecording(false);
    setAvatarState("idle");
  }

  return (
    <div className="flex h-full">
      {/* Left — avatar + control */}
      <div className="flex w-2/5 flex-col items-center justify-center gap-8 border-r border-white/5 p-8">
        <Avatar state={avatarState} size={200} />

        <div className="text-center">
          <p className="text-lg font-semibold capitalize text-white">
            {avatarState === "idle" ? "Ready" : avatarState}
          </p>
          <p className="flex items-center justify-center gap-1.5 text-xs text-slate-500">
            <Radio
              size={12}
              className={connected ? "text-emerald-400" : "text-slate-600"}
            />
            {connected ? "Connected" : "Offline"}
          </p>
        </div>

        <motion.button
          whileHover={{ scale: 1.05 }}
          whileTap={{ scale: 0.95 }}
          onClick={recording ? stopRecording : startRecording}
          disabled={isLocked}
          className={`flex h-16 w-16 items-center justify-center rounded-full text-white shadow-glow transition ${
            recording
              ? "bg-red-500"
              : "bg-gradient-to-br from-brand to-accent"
          } ${isLocked ? "opacity-40" : ""}`}
        >
          {recording ? <MicOff size={26} /> : <Mic size={26} />}
        </motion.button>
      </div>

      {/* Right — live transcript + advice */}
      <div className="flex flex-1 flex-col p-8">
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-lg font-semibold text-white">
            {isLocked ? "Confidential Meeting" : "Live Transcript"}
          </h2>
          {isLocked && (
            <button
              onClick={() => setUnlockOpen(true)}
              className="flex items-center gap-2 rounded-xl bg-brand/20 px-3 py-1.5 text-xs font-medium text-brand-light hover:bg-brand/30"
            >
              <Lock size={14} />
              Unlock
            </button>
          )}
        </div>

        {isLocked ? (
          <div className="flex flex-1 flex-col items-center justify-center text-slate-500">
            <Lock size={48} className="mb-3 text-brand" />
            <p className="text-sm">This meeting is encrypted.</p>
            <p className="text-xs text-slate-600">
              Enter the 5-word passphrase to view transcript and insights.
            </p>
          </div>
        ) : (
          <>
            {/* Advice panel */}
            <AnimatePresence>
              {advice && (
                <motion.div
                  initial={{ opacity: 0, height: 0 }}
                  animate={{ opacity: 1, height: "auto" }}
                  exit={{ opacity: 0, height: 0 }}
                  className="mb-4 overflow-hidden rounded-2xl border border-brand/20 bg-brand/5 p-4"
                >
                  <div className="mb-2 flex items-center gap-2">
                    <Lightbulb size={16} className="text-brand-light" />
                    <span className="text-sm font-semibold text-brand-light">AI Co-pilot Advice</span>
                  </div>
                  <div className="space-y-2">
                    {advice.suggestions?.map((s: AdviceSuggestion, i: number) => (
                      <div key={i} className="flex items-start gap-2 text-sm text-slate-200">
                        <span className={`mt-0.5 rounded px-1.5 py-0.5 text-[10px] font-medium ${
                          s.urgency === "high" ? "bg-red-500/20 text-red-300" :
                          s.urgency === "medium" ? "bg-amber-500/20 text-amber-300" :
                          "bg-slate-500/20 text-slate-300"
                        }`}>
                          {s.urgency}
                        </span>
                        <span>{s.text}</span>
                      </div>
                    ))}
                    {advice.talking_points?.length > 0 && (
                      <div className="pt-1">
                        <p className="mb-1 flex items-center gap-1.5 text-xs font-medium text-slate-400">
                          <MessageSquare size={12} /> Talking points
                        </p>
                        <ul className="ml-4 list-disc text-sm text-slate-300">
                          {advice.talking_points.map((tp, i) => <li key={i}>{tp}</li>)}
                        </ul>
                      </div>
                    )}
                    {advice.watch_outs?.length > 0 && (
                      <div className="pt-1">
                        <p className="mb-1 flex items-center gap-1.5 text-xs font-medium text-slate-400">
                          <AlertTriangle size={12} /> Watch out
                        </p>
                        <ul className="ml-4 list-disc text-sm text-slate-300">
                          {advice.watch_outs.map((w, i) => <li key={i}>{w}</li>)}
                        </ul>
                      </div>
                    )}
                  </div>
                </motion.div>
              )}
            </AnimatePresence>

            <div
              ref={feedRef}
              className="flex-1 space-y-3 overflow-y-auto pr-2"
            >
              <AnimatePresence>
                {segments.map((s) => (
                  <motion.div
                    key={s.id}
                    initial={{ opacity: 0, y: 12 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="glass rounded-xl p-3"
                  >
                    <p className="mb-0.5 text-xs font-semibold text-brand-light">
                      {s.speaker}
                    </p>
                    <p className="text-sm text-slate-200">{s.text}</p>
                  </motion.div>
                ))}
              </AnimatePresence>
              {segments.length === 0 && (
                <p className="py-12 text-center text-sm text-slate-500">
                  Press the mic to start capturing the meeting.
                </p>
              )}
            </div>
          </>
        )}
      </div>

      {meetingId && (
        <UnlockModal
          meetingId={meetingId}
          open={unlockOpen}
          onClose={() => setUnlockOpen(false)}
          onUnlock={(transcript, insights) => {
            setIsLocked(false);
            setDecryptedTranscript(transcript);
            setDecryptedInsights(insights);
            setUnlockOpen(false);
          }}
        />
      )}
    </div>
  );
}

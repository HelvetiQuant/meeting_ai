import { useState, useRef, useEffect, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Mic, Pause, Square, Bookmark, StickyNote,
  Activity, Zap, AlertCircle, CheckCircle2, CheckSquare,
} from 'lucide-react';
import { Card } from '@/components/Card';
import { Button } from '@/components/Button';
import { Badge } from '@/components/Badge';
import { ConfidenceBar } from '@/components/ConfidenceBar';
import { meetingsApi } from '@/api';
import { getWsUrl } from '@/api/client';
import { speakerColors } from '@/design-system/tokens';
import { useNotifications } from '@/components/NotificationContainer';
import type { WsMessage } from '@/types';

interface LiveSegment {
  id: string;
  text: string;
  speaker: string;
  start: number;
  end: number;
  is_final: boolean;
  confidence: number;
}

export function LiveMeetingScreen() {
  const { meetingId } = useParams<{ meetingId: string }>();
  const navigate = useNavigate();
  const { show } = useNotifications();

  const [isRecording, setIsRecording] = useState(false);
  const [isPaused, setIsPaused] = useState(false);
  const [segments, setSegments] = useState<LiveSegment[]>([]);
  const [bookmarks, setBookmarks] = useState<number[]>([]);
  const [notes, setNotes] = useState('');
  const [aiAdvice, setAiAdvice] = useState<{ type: string; text: string; confidence: number }[]>([]);
  const [audioLevel, setAudioLevel] = useState(0);
  const [elapsed, setElapsed] = useState(0);

  const wsRef = useRef<WebSocket | null>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const audioContextRef = useRef<AudioContext | null>(null);
  const analyserRef = useRef<AnalyserNode | null>(null);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const transcriptEndRef = useRef<HTMLDivElement>(null);

  // Auto-scroll
  useEffect(() => {
    transcriptEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [segments]);

  // Timer
  useEffect(() => {
    if (isRecording && !isPaused) {
      timerRef.current = setInterval(() => setElapsed((e) => e + 1), 1000);
    } else {
      if (timerRef.current) clearInterval(timerRef.current);
    }
    return () => { if (timerRef.current) clearInterval(timerRef.current); };
  }, [isRecording, isPaused]);

  // WebSocket — wait for connection before sending audio
  const connectWs = useCallback((): Promise<WebSocket | null> => {
    return new Promise((resolve) => {
      if (!meetingId || meetingId === 'new') {
        resolve(null);
        return;
      }
      const token = localStorage.getItem('access_token');
      if (!token) {
        resolve(null);
        return;
      }
      const ws = new WebSocket(`${getWsUrl('/ws')}/meetings/${meetingId}/live?token=${token}`);
      ws.onopen = () => resolve(ws);
      ws.onerror = () => resolve(null);
      ws.onclose = (e) => {
        if (e.code === 4403) {
          show({
            type: 'warning',
            title: 'Live session blocked',
            message: 'All participants must approve transcription before starting',
          });
        }
      };
      ws.onmessage = (e) => {
        const data: WsMessage = JSON.parse(e.data);
        if (data.type === 'transcript') {
          const msg = data as Extract<WsMessage, { type: 'transcript' }>;
          setSegments((prev) => [
            ...prev,
            {
              id: crypto.randomUUID(),
              text: msg.text,
              speaker: msg.speaker,
              start: msg.start ?? 0,
              end: msg.end ?? 0,
              is_final: msg.is_final ?? true,
              confidence: 1.0,
            },
          ]);
        } else if (data.type === 'advice') {
          const msg = data as Extract<WsMessage, { type: 'advice' }>;
          const adviceType = String(msg.advice_type ?? 'suggestion');
          const text = String(msg.message ?? msg.text ?? '');
          if (!text) return;
          setAiAdvice((prev) => [
            ...prev,
            {
              type: adviceType,
              text,
              confidence: Number(msg.confidence ?? 0.8),
            },
          ]);
        }
      };
      wsRef.current = ws;
    });
  }, [meetingId, show]);

  // Audio recording
  const startRecording = async () => {
    try {
      if (meetingId && meetingId !== 'new') {
        const { data: meeting } = await meetingsApi.get(meetingId);
        const unapproved = meeting.participants.filter((p) => !p.transcription_approved);
        if (unapproved.length > 0) {
          show({
            type: 'warning',
            title: 'Cannot start live session',
            message: 'All participants must approve transcription before recording',
          });
          return;
        }
      }

      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const audioCtx = new AudioContext();
      const source = audioCtx.createMediaStreamSource(stream);
      const analyser = audioCtx.createAnalyser();
      analyser.fftSize = 256;
      source.connect(analyser);
      audioContextRef.current = audioCtx;
      analyserRef.current = analyser;

      if (!(await connectWs())) {
        show({ type: 'error', title: 'Cannot connect', message: 'WebSocket connection failed' });
        stream.getTracks().forEach((t) => t.stop());
        audioCtx.close();
        return;
      }

      const recorder = new MediaRecorder(stream, { mimeType: MediaRecorder.isTypeSupported('audio/webm;codecs=opus') ? 'audio/webm;codecs=opus' : undefined });
      const chunks: Blob[] = [];
      const pendingBuffers: ArrayBuffer[] = [];
      const flushPending = () => {
        if (wsRef.current?.readyState === WebSocket.OPEN) {
          pendingBuffers.splice(0).forEach((buf) => wsRef.current!.send(buf));
        }
      };
      recorder.ondataavailable = (e) => {
        if (e.data.size === 0) return;
        chunks.push(e.data);
        e.data.arrayBuffer().then((buffer) => {
          if (wsRef.current?.readyState === WebSocket.OPEN) {
            wsRef.current.send(buffer);
          } else {
            pendingBuffers.push(buffer);
          }
        });
      };
      wsRef.current?.addEventListener('open', flushPending);
      recorder.onstop = async () => {
        const blob = new Blob(chunks, { type: 'audio/webm' });
        if (meetingId && meetingId !== 'new') {
          const file = new File([blob], 'recording.webm', { type: 'audio/webm' });
          await meetingsApi.uploadAudio(meetingId, file);
        }
        stream.getTracks().forEach((t) => t.stop());
        audioCtx.close();
      };
      recorder.start(3000);
      mediaRecorderRef.current = recorder;
      setIsRecording(true);
      show({ type: 'success', title: 'Recording started' });
    } catch {
      show({ type: 'error', title: 'Microphone access denied', message: 'Please allow microphone access' });
    }
  };

  // Audio level animation
  useEffect(() => {
    if (!isRecording || !analyserRef.current) return;
    const dataArray = new Uint8Array(analyserRef.current.frequencyBinCount);
    const update = () => {
      if (!analyserRef.current) return;
      analyserRef.current.getByteFrequencyData(dataArray);
      const avg = dataArray.reduce((a, b) => a + b, 0) / dataArray.length;
      setAudioLevel(avg / 255);
      requestAnimationFrame(update);
    };
    update();
  }, [isRecording]);

  const stopRecording = () => {
    mediaRecorderRef.current?.stop();
    wsRef.current?.close();
    setIsRecording(false);
    show({ type: 'info', title: 'Recording stopped', message: 'Processing transcript...' });
  };

  const togglePause = () => {
    if (isPaused) {
      mediaRecorderRef.current?.resume();
      setIsPaused(false);
    } else {
      mediaRecorderRef.current?.pause();
      setIsPaused(true);
    }
  };

  const formatTime = (s: number) => `${Math.floor(s / 60)}:${(s % 60).toString().padStart(2, '0')}`;

  return (
    <div className="h-full flex">
      {/* Left: Transcript + Controls */}
      <div className="flex-1 flex flex-col">
        {/* Recording bar */}
        <div className="h-14 flex items-center justify-between px-4 border-b border-[var(--color-outline)] bg-[var(--color-surface)]">
          <div className="flex items-center gap-3">
            {isRecording && (
              <motion.div
                animate={{ opacity: [1, 0.3, 1] }}
                transition={{ duration: 1.5, repeat: Infinity }}
                className="w-2.5 h-2.5 rounded-full bg-[var(--color-error)]"
              />
            )}
            <span className="text-sm font-medium tabular-nums">{formatTime(elapsed)}</span>
            {isPaused && <Badge label="PAUSED" variant="warning" size="sm" />}
          </div>

          <div className="flex items-center gap-2">
            {/* Audio level */}
            {isRecording && (
              <div className="flex items-center gap-1 mr-2">
                {[0, 1, 2, 3, 4].map((i) => (
                  <div
                    key={i}
                    className="w-1 rounded-full transition-all"
                    style={{
                      height: `${4 + (audioLevel > i * 0.2 ? (i + 1) * 4 : 0)}px`,
                      backgroundColor: audioLevel > i * 0.2 ? 'var(--color-success)' : 'var(--color-outline)',
                    }}
                  />
                ))}
              </div>
            )}

            {!isRecording ? (
              <Button size="sm" icon={<Mic size={16} />} onClick={startRecording}>Start</Button>
            ) : (
              <>
                <Button size="sm" variant="outline" icon={<Pause size={16} />} onClick={togglePause}>
                  {isPaused ? 'Resume' : 'Pause'}
                </Button>
                <Button size="sm" variant="danger" icon={<Square size={16} />} onClick={stopRecording}>Stop</Button>
              </>
            )}
          </div>
        </div>

        {/* Transcript */}
        <div className="flex-1 overflow-y-auto p-6 space-y-3">
          {segments.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center text-center">
              <Mic size={48} className="text-[var(--color-on-surface-variant)] opacity-30" />
              <p className="mt-4 text-sm text-[var(--color-on-surface-variant)]">
                {isRecording ? 'Listening...' : 'Press Start to begin recording'}
              </p>
            </div>
          ) : (
            <AnimatePresence initial={false}>
              {segments.map((seg, i) => {
                const speakerIdx = (seg.speaker ? seg.speaker.charCodeAt(0) : 0) % speakerColors.length;
                const color = speakerColors[speakerIdx];
                const isBookmarked = bookmarks.includes(i);
                return (
                  <motion.div
                    key={seg.id}
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="flex gap-3 group"
                  >
                    <div className="flex flex-col items-center pt-1">
                      <div className="w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold" style={{ backgroundColor: `${color}20`, color }}>
                        {seg.speaker.slice(0, 2).toUpperCase()}
                      </div>
                      <span className="text-[10px] text-[var(--color-on-surface-variant)] mt-1 tabular-nums">
                        {formatTime(seg.start)}
                      </span>
                    </div>
                    <div className="flex-1">
                      <p className="text-sm leading-relaxed">{seg.text}</p>
                      <div className="flex items-center gap-2 mt-1.5 opacity-0 group-hover:opacity-100 transition-opacity">
                        <ConfidenceBar value={seg.confidence} className="w-32" />
                        <button
                          onClick={() => setBookmarks((b) => b.includes(i) ? b.filter((x) => x !== i) : [...b, i])}
                          className="text-[var(--color-on-surface-variant)] hover:text-[var(--color-warning)]"
                        >
                          <Bookmark size={14} fill={isBookmarked ? 'var(--color-warning)' : 'none'} />
                        </button>
                      </div>
                    </div>
                  </motion.div>
                );
              })}
            </AnimatePresence>
          )}
          <div ref={transcriptEndRef} />
        </div>

        {/* Notes */}
        <div className="border-t border-[var(--color-outline)] p-4">
          <div className="flex items-start gap-2">
            <StickyNote size={16} className="text-[var(--color-on-surface-variant)] mt-2" />
            <textarea
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Add a note..."
              className="flex-1 h-16 px-3 py-2 rounded-lg bg-[var(--color-surface-hover)] border border-[var(--color-outline)] text-sm text-[var(--color-on-surface)] placeholder:text-[var(--color-on-surface-variant)] focus:outline-none focus:border-[var(--color-primary)] resize-none"
            />
          </div>
        </div>
      </div>

      {/* Right: AI Insights Panel */}
      <div className="w-80 border-l border-[var(--color-outline)] bg-[var(--color-surface)] flex flex-col">
        <div className="h-12 flex items-center px-4 border-b border-[var(--color-outline)]">
          <Zap size={16} className="text-[var(--color-primary)]" />
          <span className="ml-2 text-sm font-semibold">AI Insights</span>
          <Badge label={`${aiAdvice.length}`} variant="primary" size="sm" className="ml-auto" />
        </div>

        <div className="flex-1 overflow-y-auto p-3 space-y-2">
          {aiAdvice.length === 0 ? (
            <div className="text-center py-12">
              <Activity size={32} className="mx-auto text-[var(--color-on-surface-variant)] opacity-30" />
              <p className="mt-3 text-xs text-[var(--color-on-surface-variant)]">
                AI advice will appear here during the meeting
              </p>
            </div>
          ) : (
            aiAdvice.map((advice, i) => (
              <motion.div
                key={i}
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
              >
                <Card className="p-3">
                  <div className="flex items-start gap-2">
                    {advice.type === 'task' ? <CheckSquare size={14} className="text-[var(--color-warning)] mt-0.5" /> :
                     advice.type === 'decision' ? <CheckCircle2 size={14} className="text-[var(--color-success)] mt-0.5" /> :
                     advice.type === 'risk' || advice.type === 'watch_out' ? <AlertCircle size={14} className="text-[var(--color-error)] mt-0.5" /> :
                     advice.type === 'talking_point' ? <Zap size={14} className="text-[var(--color-primary)] mt-0.5" /> :
                     <AlertCircle size={14} className="text-[var(--color-info)] mt-0.5" />}
                    <div className="flex-1">
                      <p className="text-xs">{advice.text}</p>
                      <ConfidenceBar value={advice.confidence} className="mt-2" />
                    </div>
                  </div>
                </Card>
              </motion.div>
            ))
          )}
        </div>

        {isRecording && (
          <div className="p-3 border-t border-[var(--color-outline)]">
            <Button variant="outline" size="sm" className="w-full" onClick={() => navigate(`/meetings/${meetingId}`)}>
              View Full Detail
            </Button>
          </div>
        )}
      </div>
    </div>
  );
}

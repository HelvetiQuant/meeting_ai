import { motion, AnimatePresence } from "framer-motion";
import { useMemo } from "react";

export type AvatarState = "idle" | "listening" | "thinking" | "speaking";

interface AvatarProps {
  state?: AvatarState;
  size?: number;
}

const STATE_COLOR: Record<AvatarState, string> = {
  idle: "#6366f1",
  listening: "#22d3ee",
  thinking: "#a855f7",
  speaking: "#34d399",
};

const STATE_ICON: Record<AvatarState, string> = {
  idle: "/icons/avatar-idle.png",
  listening: "/icons/avatar-listening.png",
  thinking: "/icons/avatar-thinking.png",
  speaking: "/icons/avatar-speaking.png",
};

/**
 * Animated AI assistant avatar — "Aria".
 * Reacts to 4 states with distinct motion: idle breathing, listening pulse,
 * thinking orbit, speaking waveform.
 */
export default function Avatar({ state = "idle", size = 140 }: AvatarProps) {
  const color = STATE_COLOR[state];

  // Pre-compute the speaking waveform bars
  const bars = useMemo(() => Array.from({ length: 5 }), []);

  return (
    <div
      className="relative flex items-center justify-center"
      style={{ width: size, height: size }}
    >
      {/* Outer glow rings */}
      {[0, 1, 2].map((i) => (
        <motion.div
          key={i}
          className="absolute rounded-full"
          style={{
            width: size,
            height: size,
            border: `1.5px solid ${color}`,
          }}
          animate={{
            scale: state === "listening" ? [1, 1.35, 1] : [1, 1.15, 1],
            opacity: [0.5, 0, 0.5],
          }}
          transition={{
            duration: state === "listening" ? 1.6 : 2.8,
            repeat: Infinity,
            ease: "easeInOut",
            delay: i * (state === "listening" ? 0.4 : 0.7),
          }}
        />
      ))}

      {/* Thinking orbiting dots */}
      <AnimatePresence>
        {state === "thinking" && (
          <motion.div
            className="absolute"
            style={{ width: size, height: size }}
            initial={{ opacity: 0 }}
            animate={{ opacity: 1, rotate: 360 }}
            exit={{ opacity: 0 }}
            transition={{
              rotate: { duration: 3, repeat: Infinity, ease: "linear" },
              opacity: { duration: 0.3 },
            }}
          >
            {[0, 120, 240].map((deg) => (
              <div
                key={deg}
                className="absolute left-1/2 top-1/2 h-2.5 w-2.5 rounded-full"
                style={{
                  background: color,
                  transform: `rotate(${deg}deg) translateY(-${size / 2}px)`,
                  boxShadow: `0 0 12px ${color}`,
                }}
              />
            ))}
          </motion.div>
        )}
      </AnimatePresence>

      {/* Core orb */}
      <motion.div
        className="relative flex items-center justify-center rounded-full"
        style={{
          width: size * 0.6,
          height: size * 0.6,
          background: `radial-gradient(circle at 35% 30%, ${color}, #0b0f1a 80%)`,
          boxShadow: `0 0 50px -8px ${color}`,
        }}
        animate={{
          scale:
            state === "speaking"
              ? [1, 1.06, 0.98, 1.04, 1]
              : state === "idle"
              ? [1, 1.04, 1]
              : 1,
        }}
        transition={{
          duration: state === "speaking" ? 0.6 : 3.5,
          repeat: Infinity,
          ease: "easeInOut",
        }}
      >
        {/* Inner content — generated AI avatar image */}
        <img
          src={STATE_ICON[state]}
          alt={`avatar-${state}`}
          className="absolute inset-0 h-full w-full rounded-full object-cover opacity-90"
        />
        {state === "speaking" && (
          <div className="absolute flex items-end gap-[3px]" style={{ height: size * 0.2 }}>
            {bars.map((_, i) => (
              <motion.span
                key={i}
                className="w-[3px] rounded-full"
                style={{ background: "#fff" }}
                animate={{ height: ["20%", "100%", "40%", "90%", "30%"] }}
                transition={{
                  duration: 0.7,
                  repeat: Infinity,
                  ease: "easeInOut",
                  delay: i * 0.08,
                }}
              />
            ))}
          </div>
        )}
      </motion.div>
    </div>
  );
}

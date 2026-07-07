import { Minus, Square, X } from "lucide-react";

export default function TitleBar() {
  const api = window.electronAPI;

  return (
    <div className="drag-region flex h-9 items-center justify-between px-3 bg-bg/80 border-b border-white/5 select-none">
      <div className="flex items-center gap-2">
        <img src="/icons/logo-mark.png" alt="MIP" className="h-4 w-4 rounded-sm" />
        <span className="text-xs font-semibold tracking-wide text-slate-300">
          Meeting Intelligence
        </span>
      </div>

      <div className="no-drag flex items-center gap-1">
        <button
          onClick={() => api?.minimize()}
          className="grid h-7 w-9 place-items-center rounded hover:bg-white/10 transition"
        >
          <Minus size={14} />
        </button>
        <button
          onClick={() => api?.maximize()}
          className="grid h-7 w-9 place-items-center rounded hover:bg-white/10 transition"
        >
          <Square size={11} />
        </button>
        <button
          onClick={() => api?.close()}
          className="grid h-7 w-9 place-items-center rounded hover:bg-red-500/80 transition"
        >
          <X size={14} />
        </button>
      </div>
    </div>
  );
}

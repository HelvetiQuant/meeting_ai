import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';

interface ConfidenceBarProps {
  value: number;
  label?: string;
  className?: string;
}

export function ConfidenceBar({ value, label, className }: ConfidenceBarProps) {
  const pct = Math.round(value * 100);
  const color = pct >= 80 ? 'var(--color-success)' : pct >= 50 ? 'var(--color-warning)' : 'var(--color-error)';

  return (
    <div className={twMerge(clsx('flex items-center gap-2', className))}>
      {label && <span className="text-[10px] text-[var(--color-on-surface-variant)]">{label}</span>}
      <div className="flex-1 h-1.5 rounded-full bg-[var(--color-surface-hover)] overflow-hidden">
        <div
          className="h-full rounded-full transition-all"
          style={{ width: `${pct}%`, backgroundColor: color, transitionDuration: '400ms' }}
        />
      </div>
      <span className="text-[10px] font-mono text-[var(--color-on-surface-variant)] tabular-nums">{pct}%</span>
    </div>
  );
}

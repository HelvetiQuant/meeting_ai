import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';

type BadgeVariant = 'default' | 'success' | 'warning' | 'error' | 'info' | 'primary';

interface BadgeProps {
  label: string;
  variant?: BadgeVariant;
  size?: 'sm' | 'md';
  icon?: React.ReactNode;
  className?: string;
}

export function Badge({ label, variant = 'default', size = 'sm', icon, className }: BadgeProps) {
  const variants: Record<BadgeVariant, string> = {
    default: 'bg-[var(--color-surface-hover)] text-[var(--color-on-surface-variant)]',
    success: 'bg-[var(--color-success)]/15 text-[var(--color-success)]',
    warning: 'bg-[var(--color-warning)]/15 text-[var(--color-warning)]',
    error: 'bg-[var(--color-error)]/15 text-[var(--color-error)]',
    info: 'bg-[var(--color-info)]/15 text-[var(--color-info)]',
    primary: 'bg-[var(--color-primary)]/15 text-[var(--color-primary)]',
  };

  const sizes = {
    sm: 'h-5 px-2 text-[10px]',
    md: 'h-6 px-2.5 text-xs',
  };

  return (
    <span
      className={twMerge(clsx(
        'inline-flex items-center gap-1 rounded-full font-medium',
        variants[variant],
        sizes[size],
        className,
      ))}
    >
      {icon}
      {label}
    </span>
  );
}

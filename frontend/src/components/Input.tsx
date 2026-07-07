import { forwardRef, type InputHTMLAttributes } from 'react';
import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';

interface InputProps extends InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  error?: string;
  icon?: React.ReactNode;
}

export const Input = forwardRef<HTMLInputElement, InputProps>(
  ({ label, error, icon, className, ...props }, ref) => {
    return (
      <div className="flex flex-col gap-1.5">
        {label && (
          <label className="text-xs font-medium text-[var(--color-on-surface-variant)]">
            {label}
          </label>
        )}
        <div className="flex items-center gap-2">
          <input
            ref={ref}
            className={twMerge(clsx(
              'flex-1 min-w-0 h-10 px-3 rounded-lg',
              'bg-[var(--color-surface-hover)] border border-[var(--color-outline)]',
              'text-[var(--color-on-surface)] placeholder:text-[var(--color-on-surface-variant)]',
              'focus:outline-none focus:border-[var(--color-primary)] focus:ring-1 focus:ring-[var(--color-primary)]',
              'transition-all',
              error && 'border-[var(--color-error)] focus:border-[var(--color-error)] focus:ring-[var(--color-error)]',
              className,
            ))}
            {...props}
          />
          {icon && (
            <div className="flex-shrink-0 text-[var(--color-on-surface-variant)]">
              {icon}
            </div>
          )}
        </div>
        {error && <span className="text-xs text-[var(--color-error)]">{error}</span>}
      </div>
    );
  },
);
Input.displayName = 'Input';

import { forwardRef, type ButtonHTMLAttributes } from 'react';
import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';
import { useTheme } from '@/design-system/ThemeProvider';

type Variant = 'primary' | 'secondary' | 'ghost' | 'danger' | 'outline';
type Size = 'sm' | 'md' | 'lg';

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
  size?: Size;
  icon?: React.ReactNode;
  loading?: boolean;
}

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  ({ variant = 'primary', size = 'md', icon, loading, className, children, disabled, ...props }, ref) => {
    const { tokens } = useTheme();

    const variants: Record<Variant, string> = {
      primary: 'bg-[var(--color-primary)] text-white hover:bg-[var(--color-primary-hover)] active:bg-[var(--color-primary-active)]',
      secondary: 'bg-[var(--color-surface-hover)] text-[var(--color-on-surface)] hover:bg-[var(--color-surface-active)]',
      ghost: 'bg-transparent text-[var(--color-on-surface-variant)] hover:bg-[var(--color-surface-hover)]',
      danger: 'bg-[var(--color-error)] text-white hover:opacity-90',
      outline: 'border border-[var(--color-outline)] text-[var(--color-on-surface)] hover:bg-[var(--color-surface-hover)]',
    };

    const sizes: Record<Size, string> = {
      sm: 'h-8 px-3 text-xs gap-1.5 rounded-md',
      md: 'h-10 px-4 text-sm gap-2 rounded-lg',
      lg: 'h-12 px-6 text-base gap-2.5 rounded-lg',
    };

    return (
      <button
        ref={ref}
        disabled={disabled || loading}
        className={twMerge(clsx(
          'inline-flex items-center justify-center font-medium transition-all',
          'focus-visible:outline-2 focus-visible:outline-[var(--color-primary)] focus-visible:outline-offset-2',
          'disabled:opacity-50 disabled:cursor-not-allowed',
          'active:scale-[0.98]',
          variants[variant],
          sizes[size],
          className,
        ))}
        style={{ transitionDuration: tokens.motion.durationFast }}
        {...props}
      >
        {loading ? (
          <svg className="animate-spin h-4 w-4" viewBox="0 0 24 24" fill="none">
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
          </svg>
        ) : icon}
        {children}
      </button>
    );
  },
);
Button.displayName = 'Button';

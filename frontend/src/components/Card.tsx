import { forwardRef, type HTMLAttributes } from 'react';
import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';

interface CardProps extends HTMLAttributes<HTMLDivElement> {
  variant?: 'default' | 'glass' | 'elevated' | 'floating';
  interactive?: boolean;
}

export const Card = forwardRef<HTMLDivElement, CardProps>(
  ({ variant = 'default', interactive, className, children, ...props }, ref) => {
    const variants = {
      default: 'bg-[var(--color-surface)] border border-[var(--color-outline)] shadow-soft',
      glass: 'glass shadow-elevated',
      elevated: 'bg-[var(--color-surface)] shadow-elevated border border-[var(--color-outline)]',
      floating: 'bg-[var(--color-surface)] shadow-floating border border-[var(--color-outline)]',
    };

    return (
      <div
        ref={ref}
        className={twMerge(clsx(
          'rounded-xl p-5 transition-all',
          variants[variant],
          interactive && 'cursor-pointer hover:shadow-elevated hover:border-[var(--color-primary)] hover:-translate-y-0.5',
          className,
        ))}
        style={{ transitionDuration: '250ms', transitionTimingFunction: 'cubic-bezier(0.2, 0, 0, 1)' }}
        {...props}
      >
        {children}
      </div>
    );
  },
);
Card.displayName = 'Card';

import { useEffect, useState } from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import { CheckCircle2, Info, AlertTriangle, XCircle, X } from 'lucide-react';
import { useNotificationStore, type ToastNotification } from '@/stores/notificationStore';

const icons = {
  success: <CheckCircle2 size={18} className="text-[var(--color-success)]" />,
  info: <Info size={18} className="text-[var(--color-info)]" />,
  warning: <AlertTriangle size={18} className="text-[var(--color-warning)]" />,
  error: <XCircle size={18} className="text-[var(--color-error)]" />,
};

export function NotificationContainer() {
  const { toasts, dismiss } = useNotificationStore();

  return (
    <div className="fixed bottom-6 right-6 z-[100] flex flex-col gap-2 pointer-events-none">
      <AnimatePresence>
        {toasts.map((toast) => (
          <Toast key={toast.id} toast={toast} onDismiss={() => dismiss(toast.id)} />
        ))}
      </AnimatePresence>
    </div>
  );
}

function Toast({ toast, onDismiss }: { toast: ToastNotification; onDismiss: () => void }) {
  return (
    <motion.div
      layout
      initial={{ opacity: 0, x: 400, scale: 0.9 }}
      animate={{ opacity: 1, x: 0, scale: 1 }}
      exit={{ opacity: 0, x: 400, scale: 0.9 }}
      transition={{ duration: 0.25, ease: [0.2, 0, 0, 1] }}
      className="glass shadow-floating rounded-xl p-4 min-w-[320px] max-w-[420px] pointer-events-auto"
    >
      <div className="flex items-start gap-3">
        {icons[toast.type]}
        <div className="flex-1 min-w-0">
          <p className="text-sm font-semibold text-[var(--color-on-surface)]">{toast.title}</p>
          {toast.message && <p className="text-xs text-[var(--color-on-surface-variant)] mt-0.5">{toast.message}</p>}
          {toast.actionLabel && toast.actionFn && (
            <button
              onClick={toast.actionFn}
              className="mt-2 text-xs font-medium text-[var(--color-primary)] hover:underline"
            >
              {toast.actionLabel}
            </button>
          )}
        </div>
        <button onClick={onDismiss} className="text-[var(--color-on-surface-variant)] hover:text-[var(--color-on-surface)]">
          <X size={16} />
        </button>
      </div>
    </motion.div>
  );
}

export function useNotifications() {
  const { show } = useNotificationStore();
  return { show };
}

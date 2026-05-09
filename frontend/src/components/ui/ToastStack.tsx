export type ToastItem = {
  id: number;
  type: 'success' | 'error';
  message: string;
};

interface ToastStackProps {
  toasts: ToastItem[];
  onDismiss: (id: number) => void;
}

export function ToastStack({ toasts, onDismiss }: ToastStackProps) {
  if (!toasts.length) return null;

  return (
    <div className="fixed top-5 right-5 z-50 space-y-3 w-[min(92vw,360px)]">
      {toasts.map((toast) => (
        <div
          key={toast.id}
          className={`rounded-lg border px-4 py-3 shadow-lg backdrop-blur text-sm ${
            toast.type === 'success'
              ? 'bg-emerald-500/15 border-emerald-400/40 text-emerald-100'
              : 'bg-red-500/15 border-red-400/40 text-red-100'
          }`}
        >
          <div className="flex items-start justify-between gap-3">
            <p className="leading-5">{toast.message}</p>
            <button
              type="button"
              className="text-xs opacity-80 hover:opacity-100"
              onClick={() => onDismiss(toast.id)}
            >
              Close
            </button>
          </div>
        </div>
      ))}
    </div>
  );
}

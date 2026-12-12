import React from "react";
import { AlertCircle, CheckCircle2, Info, X } from "lucide-react";

const STYLES = {
  error: {
    container: "bg-red-50 border-red-200 text-red-900",
    icon: AlertCircle,
    iconColor: "text-red-500",
  },
  success: {
    container: "bg-emerald-50 border-emerald-200 text-emerald-900",
    icon: CheckCircle2,
    iconColor: "text-emerald-500",
  },
  info: {
    container: "bg-indigo-50 border-indigo-200 text-indigo-900",
    icon: Info,
    iconColor: "text-indigo-500",
  },
};

export default function ToastContainer({ toasts, onDismiss }) {
  if (!toasts.length) return null;

  return (
    <div
      className="fixed top-4 right-4 z-50 flex flex-col gap-2.5 w-full max-w-sm pointer-events-none px-4 sm:px-0"
      aria-live="polite"
    >
      {toasts.map((toast) => {
        const cfg = STYLES[toast.type] || STYLES.info;
        const Icon = cfg.icon;
        return (
          <div
            key={toast.id}
            className={`pointer-events-auto flex items-start gap-3 rounded-xl border p-3.5 shadow-lg transition-all duration-200 ${cfg.container}`}
          >
            <Icon className={`h-5 w-5 shrink-0 mt-0.5 ${cfg.iconColor}`} />
            <div className="flex-1 min-w-0">
              {toast.title && <p className="text-xs font-semibold">{toast.title}</p>}
              <p className="text-xs leading-relaxed opacity-90 break-words">{toast.message}</p>
            </div>
            <button
              type="button"
              onClick={() => onDismiss(toast.id)}
              className="shrink-0 rounded-md p-1 opacity-60 hover:opacity-100 transition"
              aria-label="Dismiss notification"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        );
      })}
    </div>
  );
}

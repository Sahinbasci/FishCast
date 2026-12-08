"use client";

import { createContext, useCallback, useContext, useMemo, useRef, useState, type ReactNode } from "react";
import { AlertIcon, CheckIcon } from "@/components/ui/icons";

type ToastKind = "success" | "error" | "info";

interface ToastItem {
  id: number;
  kind: ToastKind;
  message: string;
}

interface ToastApi {
  success: (message: string) => void;
  error: (message: string) => void;
  info: (message: string) => void;
}

const ToastContext = createContext<ToastApi | null>(null);
const DISMISS_MS = 4200;

const KIND_STYLE: Record<ToastKind, { border: string; color: string }> = {
  success: { border: "rgba(34,197,94,0.4)", color: "var(--green-light)" },
  error: { border: "rgba(248,113,113,0.45)", color: "var(--red-light)" },
  info: { border: "rgba(34,211,238,0.4)", color: "var(--teal-primary)" },
};

/** Kısa geri bildirim mesajları (ekran okuyucular için canlı bölge). */
export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<ToastItem[]>([]);
  const nextId = useRef(1);

  const dismiss = useCallback((id: number) => {
    setToasts((current) => current.filter((toast) => toast.id !== id));
  }, []);

  const push = useCallback(
    (kind: ToastKind, message: string) => {
      const id = nextId.current++;
      setToasts((current) => [...current.slice(-2), { id, kind, message }]);
      window.setTimeout(() => dismiss(id), DISMISS_MS);
    },
    [dismiss],
  );

  const api = useMemo<ToastApi>(
    () => ({
      success: (message) => push("success", message),
      error: (message) => push("error", message),
      info: (message) => push("info", message),
    }),
    [push],
  );

  return (
    <ToastContext.Provider value={api}>
      {children}
      <div
        aria-live="polite"
        aria-atomic="false"
        className="pointer-events-none fixed inset-x-0 bottom-24 z-[1200] flex flex-col items-center gap-2 px-4 lg:bottom-8"
      >
        {toasts.map((toast) => (
          <div
            key={toast.id}
            role={toast.kind === "error" ? "alert" : "status"}
            className="toast-enter pointer-events-auto flex w-full max-w-md items-start gap-3 rounded-[var(--radius-lg)] border bg-[var(--bg-panel-strong)] px-4 py-3 text-sm font-semibold text-[var(--text-primary)] shadow-2xl"
            style={{ borderColor: KIND_STYLE[toast.kind].border }}
          >
            <span className="mt-0.5 shrink-0" style={{ color: KIND_STYLE[toast.kind].color }}>
              {toast.kind === "error" ? <AlertIcon width={18} height={18} /> : <CheckIcon width={18} height={18} />}
            </span>
            <span className="flex-1 leading-5">{toast.message}</span>
            <button
              type="button"
              aria-label="Bildirimi kapat"
              onClick={() => dismiss(toast.id)}
              className="-mr-1 rounded-full px-2 text-[var(--text-muted)] transition-colors hover:text-[var(--text-primary)]"
            >
              ×
            </button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast(): ToastApi {
  const context = useContext(ToastContext);
  if (!context) {
    throw new Error("useToast, ToastProvider içinde kullanılmalı.");
  }
  return context;
}

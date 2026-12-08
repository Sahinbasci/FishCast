"use client";

import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from "react";
import { dangerButtonClass, ghostButtonClass, primaryButtonClass, primaryButtonStyle } from "@/components/ui/styles";

interface ConfirmOptions {
  title: string;
  message: string;
  confirmLabel?: string;
  cancelLabel?: string;
  danger?: boolean;
}

type ConfirmFn = (options: ConfirmOptions) => Promise<boolean>;

const ConfirmContext = createContext<ConfirmFn | null>(null);

/**
 * Tarayıcının `window.confirm` kutusu yerine uygulamanın kendi onay penceresi.
 * Yerel `<dialog>` öğesi kullanılır: odak tuzağı, Esc ile kapanma ve arka planın
 * etkisizleşmesi tarayıcı tarafından sağlanır.
 */
export function ConfirmProvider({ children }: { children: ReactNode }) {
  const [options, setOptions] = useState<ConfirmOptions | null>(null);
  const dialogRef = useRef<HTMLDialogElement>(null);
  const resolverRef = useRef<((value: boolean) => void) | null>(null);

  const confirm = useCallback<ConfirmFn>((next) => {
    setOptions(next);
    return new Promise<boolean>((resolve) => {
      resolverRef.current = resolve;
    });
  }, []);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (options && dialog && !dialog.open) {
      dialog.showModal();
    }
  }, [options]);

  const settle = (value: boolean) => {
    resolverRef.current?.(value);
    resolverRef.current = null;
    dialogRef.current?.close();
    setOptions(null);
  };

  return (
    <ConfirmContext.Provider value={confirm}>
      {children}
      <dialog
        ref={dialogRef}
        aria-labelledby="confirm-title"
        aria-describedby="confirm-message"
        onCancel={(event) => {
          event.preventDefault();
          settle(false);
        }}
        onClick={(event) => {
          if (event.target === dialogRef.current) settle(false);
        }}
        className="confirm-dialog w-[min(92vw,460px)] rounded-[var(--radius-xl)] border border-white/10 bg-[var(--bg-panel-strong)] p-0 text-[var(--text-primary)] shadow-2xl"
      >
        {options && (
          <div className="p-6">
            <h2 id="confirm-title" className="text-xl font-bold tracking-[-0.03em]">
              {options.title}
            </h2>
            <p id="confirm-message" className="mt-3 text-sm leading-6 text-[var(--text-secondary)]">
              {options.message}
            </p>
            <div className="mt-6 flex flex-wrap justify-end gap-2">
              <button type="button" autoFocus onClick={() => settle(false)} className={ghostButtonClass}>
                {options.cancelLabel ?? "Vazgeç"}
              </button>
              {options.danger ? (
                <button type="button" onClick={() => settle(true)} className={dangerButtonClass}>
                  {options.confirmLabel ?? "Sil"}
                </button>
              ) : (
                <button type="button" onClick={() => settle(true)} className={primaryButtonClass} style={primaryButtonStyle}>
                  {options.confirmLabel ?? "Onayla"}
                </button>
              )}
            </div>
          </div>
        )}
      </dialog>
    </ConfirmContext.Provider>
  );
}

export function useConfirm(): ConfirmFn {
  const context = useContext(ConfirmContext);
  if (!context) {
    throw new Error("useConfirm, ConfirmProvider içinde kullanılmalı.");
  }
  return context;
}

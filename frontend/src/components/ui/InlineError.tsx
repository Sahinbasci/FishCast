"use client";

interface InlineErrorProps {
  title: string;
  message: string;
  actionLabel?: string;
  onAction?: () => void;
}

export default function InlineError({
  title,
  message,
  actionLabel,
  onAction,
}: InlineErrorProps) {
  return (
    <div className="card p-6">
      <div
        className="rounded-[var(--radius-lg)] p-4"
        style={{
          background: "rgba(239,68,68,0.08)",
          border: "1px solid rgba(248,113,113,0.22)",
        }}
      >
        <h3 className="text-base font-semibold text-[var(--text-primary)]">{title}</h3>
        <p className="mt-1 text-sm text-[var(--text-secondary)]">{message}</p>
        {actionLabel && onAction && (
          <button
            onClick={onAction}
            className="mt-4 rounded-[var(--radius-md)] px-4 py-2 text-sm font-semibold text-white"
            style={{ background: "var(--gradient-ocean)" }}
          >
            {actionLabel}
          </button>
        )}
      </div>
    </div>
  );
}

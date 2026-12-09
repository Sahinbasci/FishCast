/** Ortak form/düğme sınıfları (tasarım dilini tek yerde tutar). */

export const inputClass =
  "w-full rounded-[var(--radius-md)] border border-ink/10 bg-[var(--bg-input)] px-3.5 py-3 text-sm text-[var(--text-primary)] placeholder-[var(--text-dim)] outline-none transition-all focus:border-[var(--border-blue)] focus:bg-ink/[0.02] focus:ring-1 focus:ring-[var(--teal-primary)]/20";

export const primaryButtonClass =
  "rounded-[var(--radius-md)] px-4 py-3 text-sm font-bold text-white transition-all active:scale-[0.98] disabled:opacity-50";

/** Degrade (koyu mavi) zemin: yazı iki temada da beyaz kalır */
export const primaryButtonStyle = { background: "var(--gradient-ocean)" } as const;

export const ghostButtonClass =
  "rounded-[var(--radius-md)] border border-ink/10 px-4 py-2.5 text-sm font-semibold text-[var(--text-secondary)] transition-colors hover:bg-ink/[0.04] hover:text-[var(--text-primary)] disabled:opacity-50";

export const dangerButtonClass =
  "rounded-[var(--radius-md)] border border-[rgba(217,106,96,0.3)] px-4 py-2.5 text-sm font-semibold text-[var(--red-light)] transition-colors hover:bg-[rgba(217,106,96,0.08)] disabled:opacity-50";

export const pillClass =
  "rounded-full border border-ink/10 px-3 py-1 font-[var(--font-mono)] text-[11px] uppercase tracking-[0.22em] text-[var(--text-muted)]";

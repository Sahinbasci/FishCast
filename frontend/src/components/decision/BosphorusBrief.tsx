"use client";

import { createBosphorusBriefing } from "@/lib/briefing";
import type { DecisionResponseType } from "@/lib/types";

const STATUS_STYLES = {
  go: {
    badge: "border-[rgba(111,179,127,0.24)] bg-[rgba(111,179,127,0.12)] text-[var(--green-light)]",
    accent: "rgba(111,179,127,0.16)",
  },
  watch: {
    badge: "border-[rgba(210,176,122,0.24)] bg-[rgba(210,176,122,0.12)] text-[var(--amber-primary)]",
    accent: "rgba(210,176,122,0.15)",
  },
  hold: {
    badge: "border-[rgba(217,106,96,0.24)] bg-[rgba(217,106,96,0.12)] text-[var(--red-light)]",
    accent: "rgba(217,106,96,0.15)",
  },
} as const;

interface BosphorusBriefProps {
  decision: DecisionResponseType;
}

export default function BosphorusBrief({ decision }: BosphorusBriefProps) {
  const briefing = createBosphorusBriefing(decision);
  const styles = STATUS_STYLES[briefing.status];

  return (
    <section
      className="rounded-[var(--radius-xl)] border border-white/10 p-5"
      style={{ background: `linear-gradient(135deg, ${styles.accent}, rgba(255,255,255,0.02))` }}
    >
      <div className="flex flex-wrap items-center gap-2">
        <span className={`rounded-full border px-3 py-1 font-[var(--font-mono)] text-[11px] uppercase tracking-[0.22em] ${styles.badge}`}>
          Boğaz notu
        </span>
        {briefing.focusRegion && briefing.focusSpot && (
          <span className="text-sm text-[var(--text-secondary)]">
            {briefing.focusRegion} • {briefing.focusSpot}
          </span>
        )}
      </div>

      <div className="mt-4 grid gap-4 lg:grid-cols-[minmax(0,1fr)_260px] lg:items-center">
        <div>
          <h2 className="text-[1.8rem] font-bold tracking-[-0.05em] text-[var(--text-primary)] sm:text-[2.15rem]">
            {briefing.title}
          </h2>
          <p className="mt-2 text-sm leading-6 text-[var(--text-secondary)]">
            {briefing.summary}
          </p>

          <div className="mt-4 flex flex-wrap gap-2">
            {briefing.notes.slice(0, 2).map((note) => (
              <span key={note} className="rounded-full border border-white/10 bg-white/[0.04] px-3 py-1.5 text-sm text-[var(--text-secondary)]">
                {note}
              </span>
            ))}
          </div>
        </div>

        <div className="rounded-[var(--radius-lg)] border border-white/10 bg-[rgba(9,18,28,0.9)] p-4">
          <p className="eyebrow">İlk takım</p>
          <div className="mt-3 flex flex-wrap gap-2">
            {briefing.topTechniques.length > 0 ? (
              briefing.topTechniques.slice(0, 2).map((technique) => (
                <span
                  key={technique}
                  className="rounded-full border border-white/10 bg-white/[0.04] px-3 py-1.5 text-sm font-semibold text-[var(--text-primary)]"
                >
                  {technique}
                </span>
              ))
            ) : (
              <span className="text-sm text-[var(--text-muted)]">Takım önerisi yok.</span>
            )}
          </div>
          {briefing.focusWindow && (
            <div className="mt-3 text-sm text-[var(--text-secondary)]">
              {briefing.focusWindow}
            </div>
          )}
        </div>
      </div>
    </section>
  );
}

"use client";

import type { BestWindowType } from "@/lib/types";
import { withAlpha } from "@/lib/color";
import { getScoreBg, getScoreColor } from "@/lib/constants";

interface BestWindowsProps {
  windows: BestWindowType[];
}

function ClockIcon({ className }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <circle cx="12" cy="12" r="9" />
      <polyline points="12 7 12 12 15.5 14" />
    </svg>
  );
}

export default function BestWindows({ windows }: BestWindowsProps) {
  if (!windows.length) {
    return null;
  }

  return (
    <div className="grid gap-3 lg:grid-cols-2">
      {windows.map((windowItem, index) => {
        const bg = getScoreBg(windowItem.score0to100);
        const color = getScoreColor(windowItem.score0to100);

        return (
          <article key={`${windowItem.startLocal}_${windowItem.endLocal}_${index}`} className="card-interactive p-5">
            <div className="flex items-start justify-between gap-4">
              <div>
                <p className="eyebrow">Pencere {index + 1}</p>
                <div className="mt-3 flex items-center gap-2">
                  <ClockIcon className="h-4 w-4 text-[var(--text-muted)]" />
                  <span className="text-xl font-bold tracking-[-0.04em] text-[var(--text-primary)]">
                    {windowItem.startLocal} - {windowItem.endLocal}
                  </span>
                </div>
              </div>

              <span
                className="score-pill border border-ink/10 text-white"
                style={{ background: bg, boxShadow: `0 12px 30px ${withAlpha(color, 9)}` }}
              >
                {windowItem.score0to100}
              </span>
            </div>

            <div className="mt-4 h-px bg-ink/8" />

            <div className="mt-4 space-y-2">
              {windowItem.reasonsTR.slice(0, 2).map((reason) => (
                <div key={reason} className="flex items-start gap-2 text-sm leading-6 text-[var(--text-secondary)]">
                  <span className="mt-2 h-1.5 w-1.5 rounded-full bg-[var(--sand-primary)]" />
                  <span>{reason}</span>
                </div>
              ))}
            </div>

            <div className="mt-5 h-2 rounded-full bg-ink/[0.05]">
              <div
                className="h-full rounded-full transition-all duration-700"
                style={{
                  width: `${windowItem.score0to100}%`,
                  background: bg,
                  boxShadow: `0 0 10px ${withAlpha(color, 15)}`,
                }}
              />
            </div>
          </article>
        );
      })}
    </div>
  );
}

"use client";

import type { DaySummaryType } from "@/lib/types";

function WindIcon({ className }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round">
      <path d="M9.59 4.59A2 2 0 1 1 11 8H2" />
      <path d="M12.59 19.41A2 2 0 1 0 14 16H2" />
      <path d="M17.74 7.74A2.5 2.5 0 1 1 19.5 12H2" />
    </svg>
  );
}

function BarometerIcon({ className }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <circle cx="12" cy="12" r="9" />
      <path d="M12 8v4l3 2" />
    </svg>
  );
}

function ThermometerIcon({ className }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <path d="M14 14.76V5.5a2.5 2.5 0 0 0-5 0v9.26a4.5 4.5 0 1 0 5 0z" />
    </svg>
  );
}

function WaveIcon({ className }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <path d="M2 6c.6.5 1.2 1 2.5 1C7 7 7 5 9.5 5c2.6 0 2.4 2 5 2 2.5 0 2.5-2 5-2 1.3 0 1.9.5 2.5 1" />
      <path d="M2 12c.6.5 1.2 1 2.5 1 2.5 0 2.5-2 5-2 2.6 0 2.4 2 5 2 2.5 0 2.5-2 5-2 1.3 0 1.9.5 2.5 1" />
      <path d="M2 18c.6.5 1.2 1 2.5 1 2.5 0 2.5-2 5-2 2.6 0 2.4 2 5 2 2.5 0 2.5-2 5-2 1.3 0 1.9.5 2.5 1" />
    </svg>
  );
}

interface DaySummaryProps {
  summary: DaySummaryType;
}

export default function DaySummary({ summary }: DaySummaryProps) {
  const trendArrow =
    summary.pressureTrend === "falling"
      ? "\u2193"
      : summary.pressureTrend === "rising"
        ? "\u2191"
        : "\u2192";

  const metrics = [
    {
      label: "Rüzgâr",
      value: `${Math.round(summary.windSpeedKmhMin)}-${Math.round(summary.windSpeedKmhMax)}`,
      unit: "km/sa",
      note: summary.windDirectionTR,
      icon: <WindIcon className="h-5 w-5 text-[var(--teal-primary)]" />,
    },
    {
      label: "Basınç",
      value: `${Math.round(summary.pressureHpa)}${trendArrow}`,
      unit: "hPa",
      note: `3s ${summary.pressureChange3hHpa > 0 ? "+" : ""}${summary.pressureChange3hHpa.toFixed(1)}`,
      icon: <BarometerIcon className="h-5 w-5 text-[var(--sand-primary)]" />,
    },
    {
      label: "Hava",
      value: `${Math.round(summary.airTempCMin)}-${Math.round(summary.airTempCMax)}`,
      unit: "°C",
      note: "hava sıcaklığı",
      icon: <ThermometerIcon className="h-5 w-5 text-[var(--green-primary)]" />,
    },
    {
      label: "Su",
      value: summary.seaTempC ? summary.seaTempC.toFixed(1) : "—",
      unit: "°C",
      note: "su sıcaklığı",
      icon: <WaveIcon className="h-5 w-5 text-[var(--blue-light)]" />,
    },
  ];

  return (
    <div className="space-y-4">
      <div className="grid gap-3 sm:grid-cols-2">
        {metrics.map((metric) => (
          <article key={metric.label} className="metric-cell">
            <div className="flex items-center justify-between gap-3">
              <div>
                <p className="text-xs uppercase tracking-[0.18em] text-[var(--text-dim)]">{metric.label}</p>
                <p className="mt-3 text-3xl font-bold tracking-[-0.05em] text-[var(--text-primary)]">
                  {metric.value}
                  <span className="ml-1 text-base font-medium text-[var(--text-muted)]">{metric.unit}</span>
                </p>
                <p className="mt-2 text-sm text-[var(--text-secondary)]">{metric.note}</p>
              </div>
              <div className="flex h-11 w-11 items-center justify-center rounded-2xl border border-white/10 bg-white/[0.03]">
                {metric.icon}
              </div>
            </div>
          </article>
        ))}
      </div>

      {summary.dataIssues.length > 0 && (
        <div className="rounded-[var(--radius-lg)] border border-[rgba(210,176,122,0.24)] bg-[rgba(210,176,122,0.08)] px-4 py-3 text-sm leading-6 text-[var(--text-secondary)]">
          {summary.dataIssues.map((issue) => (
            <div key={issue}>{issue}</div>
          ))}
        </div>
      )}
    </div>
  );
}

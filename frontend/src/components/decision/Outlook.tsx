"use client";

import Link from "next/link";
import { WindIcon } from "@/components/ui/icons";
import { SkeletonCards } from "@/components/ui/Skeleton";
import { useOutlook } from "@/hooks/useInsights";
import { withAlpha } from "@/lib/color";
import { getScoreColor } from "@/lib/constants";
import type { OutlookDayType, OutlookSlotType } from "@/lib/types";

const STATUS: Record<OutlookDayType["status"], { label: string; className: string }> = {
  go: { label: "GO", className: "border-[rgba(34,197,94,0.28)] bg-[rgba(34,197,94,0.14)] text-[var(--green-light)]" },
  marginal: { label: "MARGINAL", className: "border-[rgba(245,158,11,0.28)] bg-[rgba(245,158,11,0.14)] text-[var(--amber-primary)]" },
  nogo: { label: "NO-GO", className: "border-[rgba(239,68,68,0.28)] bg-[rgba(239,68,68,0.14)] text-[var(--red-light)]" },
};

/** "2026-12-09" → "Çarşamba, 9 Aralık" (ilk gün için "Yarın"). */
export function formatOutlookDate(isoDate: string, index: number): { title: string; subtitle: string } {
  const date = new Date(`${isoDate}T12:00:00`);
  const weekday = date.toLocaleDateString("tr-TR", { weekday: "long" });
  const dayMonth = date.toLocaleDateString("tr-TR", { day: "numeric", month: "long" });
  return index === 0 ? { title: "Yarın", subtitle: `${weekday}, ${dayMonth}` } : { title: weekday, subtitle: dayMonth };
}

function range(min: number | null, max: number | null, unit: string): string {
  if (min === null || max === null) return "—";
  return min === max ? `${min} ${unit}` : `${min}–${max} ${unit}`;
}

function SlotRow({ slot, best }: { slot: OutlookSlotType; best: boolean }) {
  return (
    <li className={`flex items-center justify-between gap-3 rounded-[var(--radius-md)] border px-3 py-2.5 ${best ? "border-[rgba(34,211,238,0.3)] bg-[rgba(34,211,238,0.06)]" : "border-ink/8"}`}>
      <div className="min-w-0">
        <p className="text-xs font-semibold uppercase tracking-[0.14em] text-[var(--text-muted)]">
          {slot.labelTR} · {slot.timeLocal}
          {best && <span className="ml-2 text-[var(--teal-primary)]">en iyi</span>}
        </p>
        {slot.lead ? (
          <p className="mt-1 truncate text-sm font-semibold text-[var(--text-primary)]">
            <Link href={`/spot/${slot.lead.spotId}`} className="hover:text-[var(--blue-light)]">
              {slot.lead.nameTR}
            </Link>
            <span className="font-normal text-[var(--text-secondary)]">
              {" "}· {slot.lead.speciesNameTR}
              {slot.lead.techniqueNameTR ? ` · ${slot.lead.techniqueNameTR}` : ""}
            </span>
          </p>
        ) : (
          <p className="mt-1 truncate text-sm text-[var(--red-light)]">{slot.reasonsTR[0] || "Denize çıkış önerilmez"}</p>
        )}
      </div>
      {slot.lead ? (
        <span
          className="score-pill shrink-0 border border-ink/10"
          style={{ color: getScoreColor(slot.lead.score0to100), background: withAlpha(getScoreColor(slot.lead.score0to100), 10) }}
          aria-label={`Skor ${slot.lead.score0to100}`}
        >
          {slot.lead.score0to100}
        </span>
      ) : (
        <span className="score-pill shrink-0 border border-[rgba(239,68,68,0.3)] text-[var(--red-light)]">NO-GO</span>
      )}
    </li>
  );
}

function DayCard({ day, index }: { day: OutlookDayType; index: number }) {
  const { title, subtitle } = formatOutlookDate(day.date, index);
  const status = STATUS[day.status];

  return (
    <article className="card flex flex-col p-5">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h3 className="text-2xl font-bold capitalize tracking-[-0.04em] text-[var(--text-primary)]">{title}</h3>
          <p className="mt-1 text-sm capitalize text-[var(--text-muted)]">{subtitle}</p>
        </div>
        <span className={`rounded-full border px-3 py-1 font-[var(--font-mono)] text-[11px] uppercase tracking-[0.22em] ${status.className}`}>
          {status.label}
        </span>
      </div>

      <p className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-[var(--text-secondary)]">
        <span className="inline-flex items-center gap-1.5">
          <WindIcon width={16} height={16} className="text-[var(--text-muted)]" />
          {range(day.windSpeedKmhMin, day.windSpeedKmhMax, "km/sa")}
        </span>
        <span>{range(day.airTempCMin, day.airTempCMax, "°C")}</span>
      </p>

      <ul className="mt-4 grid gap-2">
        {day.slots.map((slot) => (
          <SlotRow key={slot.slot} slot={slot} best={slot.slot === day.bestSlot} />
        ))}
      </ul>

      <div className="mt-4 flex items-center gap-3 pt-1" title="Gün uzaklaştıkça tahmin belirsizleşir">
        <span className="text-xs text-[var(--text-muted)]">Tahmin güveni</span>
        <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-ink/[0.07]" role="img" aria-label={`Tahmin güveni yüzde ${Math.round(day.confidence0to1 * 100)}`}>
          <div className="h-full rounded-full bg-[var(--teal-primary)]" style={{ width: `${day.confidence0to1 * 100}%`, opacity: 0.4 + day.confidence0to1 * 0.6 }} />
        </div>
        <span className="font-[var(--font-mono)] text-xs text-[var(--text-secondary)]">%{Math.round(day.confidence0to1 * 100)}</span>
      </div>
    </article>
  );
}

/** Önümüzdeki 3 günün tahmine dayalı görünümü (sabah / öğle / akşam). */
export default function Outlook() {
  const { outlook, error, isLoading, retry } = useOutlook(3);

  return (
    <section aria-labelledby="outlook-title">
      <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="eyebrow">Planlama</p>
          <h2 id="outlook-title" className="mt-2 text-2xl font-bold tracking-[-0.05em] text-[var(--text-primary)]">
            Önümüzdeki günler
          </h2>
        </div>
        <p className="max-w-md text-sm leading-6 text-[var(--text-muted)]">
          Aynı karar motoru, saatlik hava ve deniz tahminiyle çalışır. Bu bir tahmindir; gün yaklaştıkça netleşir.
        </p>
      </div>

      {outlook ? (
        <div className="grid gap-4 lg:grid-cols-3">
          {outlook.days.map((day, index) => (
            <DayCard key={day.date} day={day} index={index} />
          ))}
        </div>
      ) : isLoading ? (
        <div role="status" aria-label="Görünüm yükleniyor" className="grid gap-4 lg:grid-cols-3">
          <SkeletonCards count={3} className="h-72 rounded-[var(--radius-xl)]" />
        </div>
      ) : error ? (
        <div className="card flex flex-wrap items-center justify-between gap-3 p-5 text-sm text-[var(--text-secondary)]">
          <span>Tahmin verisi şu anda alınamıyor; bugünün kararı etkilenmez.</span>
          <button type="button" onClick={() => void retry()} className="rounded-full border border-ink/10 px-4 py-2 font-semibold text-[var(--text-primary)] hover:bg-ink/[0.04]">
            Tekrar dene
          </button>
        </div>
      ) : null}
    </section>
  );
}

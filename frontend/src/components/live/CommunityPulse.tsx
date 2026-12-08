"use client";

import Link from "next/link";
import { Skeleton } from "@/components/ui/Skeleton";
import { useCommunityStats } from "@/hooks/useInsights";
import { SPECIES_NAMES_TR } from "@/lib/constants";
import type { CommunityStatsType } from "@/lib/types";

function DailyBars({ daily }: { daily: CommunityStatsType["daily"] }) {
  const peak = Math.max(1, ...daily.map((day) => day.reports));
  return (
    <div
      className="flex h-24 items-end gap-2"
      role="img"
      aria-label={`Son ${daily.length} günün rapor sayıları: ${daily.map((day) => day.reports).join(", ")}`}
    >
      {daily.map((day, index) => {
        const label = new Date(`${day.date}T12:00:00`).toLocaleDateString("tr-TR", { weekday: "short" });
        const isToday = index === daily.length - 1;
        return (
          <div key={day.date} className="flex flex-1 flex-col items-center gap-1.5" title={`${label}: ${day.reports} rapor, ${day.fish} balık`}>
            <div className="flex w-full flex-1 items-end">
              <div
                className="w-full rounded-t-md"
                style={{
                  height: `${Math.max(6, (day.reports / peak) * 100)}%`,
                  background: day.reports === 0 ? "rgba(255,255,255,0.06)" : isToday ? "var(--teal-primary)" : "rgba(34,211,238,0.42)",
                }}
              />
            </div>
            <span className={`text-[10px] uppercase ${isToday ? "font-bold text-[var(--text-primary)]" : "text-[var(--text-dim)]"}`}>{label}</span>
          </div>
        );
      })}
    </div>
  );
}

/** Son 7 günün anonim topluluk özeti: toplamlar, günlük dağılım, en hareketli meralar. */
export default function CommunityPulse() {
  const { stats, isLoading } = useCommunityStats(7);

  return (
    <div className="card p-6">
      <p className="eyebrow">Topluluk</p>
      <h2 className="mt-2 text-2xl font-bold tracking-[-0.05em] text-[var(--text-primary)]">Haftanın nabzı</h2>

      {!stats ? (
        isLoading ? (
          <div role="status" aria-label="İstatistikler yükleniyor" className="mt-5 space-y-3">
            <Skeleton className="h-16" />
            <Skeleton className="h-24" />
          </div>
        ) : (
          <p className="mt-5 text-sm text-[var(--text-muted)]">Topluluk özeti şu anda alınamıyor.</p>
        )
      ) : (
        <>
          <dl className="mt-5 grid grid-cols-3 gap-3">
            {[
              ["Rapor", stats.totalReports],
              ["Balık", stats.totalFish],
              ["Aktif mera", stats.activeSpots],
            ].map(([label, value]) => (
              <div key={label} className="metric-cell">
                <dt className="eyebrow">{label}</dt>
                <dd className="mt-3 text-2xl font-bold tracking-[-0.04em] text-[var(--text-primary)]">{value}</dd>
              </div>
            ))}
          </dl>

          <div className="mt-5">
            <DailyBars daily={stats.daily} />
          </div>

          {stats.totalReports === 0 ? (
            <p className="mt-5 text-sm leading-6 text-[var(--text-muted)]">
              Bu hafta henüz rapor yok. İlk raporu bırakan sen ol — skorlar topluluk sinyaliyle keskinleşir.
            </p>
          ) : (
            <div className="mt-5 grid gap-4 sm:grid-cols-2">
              <div>
                <p className="eyebrow">En hareketli meralar</p>
                <ol className="mt-3 space-y-2 text-sm">
                  {stats.topSpots.slice(0, 3).map((spot, index) => (
                    <li key={spot.spotId} className="flex items-center justify-between gap-3">
                      <Link href={`/spot/${spot.spotId}`} className="truncate font-semibold text-[var(--text-primary)] hover:text-[var(--blue-light)]">
                        <span className="mr-2 font-[var(--font-mono)] text-[var(--text-dim)]">{index + 1}</span>
                        {spot.spotNameTR}
                      </Link>
                      <span className="shrink-0 text-[var(--text-muted)]">{spot.reports} rapor</span>
                    </li>
                  ))}
                </ol>
              </div>
              <div>
                <p className="eyebrow">En çok çıkan türler</p>
                <ul className="mt-3 flex flex-wrap gap-2">
                  {Object.entries(stats.speciesCounts)
                    .sort((a, b) => b[1] - a[1])
                    .slice(0, 4)
                    .map(([species, count]) => (
                      <li key={species} className="rounded-full border border-white/10 px-3 py-1 text-xs font-semibold text-[var(--text-secondary)]">
                        {SPECIES_NAMES_TR[species] || species} <span className="text-[var(--text-muted)]">{count}</span>
                      </li>
                    ))}
                </ul>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}

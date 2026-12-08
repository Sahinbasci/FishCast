"use client";

import useSWR from "swr";
import { Skeleton } from "@/components/ui/Skeleton";
import { getUserStats, type IdentityHeaders } from "@/lib/api";
import { SPECIES_NAMES_TR } from "@/lib/constants";

interface CatchStatsProps {
  identity: IdentityHeaders;
  identityKey: string;
}

/** Av günlüğünün üstündeki kişisel özet: toplamlar ve tür dağılımı. */
export default function CatchStats({ identity, identityKey }: CatchStatsProps) {
  const { data: stats, isLoading } = useSWR(["user-stats", identityKey], () => getUserStats(identity), {
    revalidateOnFocus: false,
  });

  if (isLoading && !stats) {
    return <Skeleton className="h-36 rounded-[var(--radius-xl)]" />;
  }
  if (!stats || stats.totalReports === 0) {
    return null;
  }

  const species = Object.entries(stats.speciesCounts).sort((a, b) => b[1] - a[1]).slice(0, 5);
  const peak = Math.max(1, ...species.map(([, count]) => count));
  const metrics: [string, string][] = [
    ["Rapor", String(stats.totalReports)],
    ["Balık", String(stats.totalFish)],
    ["Aktif gün", String(stats.activeDays)],
    ["En büyük ort. boy", stats.largestAvgSizeCm ? `${stats.largestAvgSizeCm} cm` : "—"],
  ];

  return (
    <section aria-label="Av günlüğü özeti" className="card grid gap-6 p-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
      <div>
        <p className="eyebrow">Özet</p>
        <dl className="mt-4 grid grid-cols-2 gap-3">
          {metrics.map(([label, value]) => (
            <div key={label} className="metric-cell">
              <dt className="eyebrow">{label}</dt>
              <dd className="mt-3 text-2xl font-bold tracking-[-0.04em] text-[var(--text-primary)]">{value}</dd>
            </div>
          ))}
        </dl>
      </div>

      <div>
        <p className="eyebrow">Tür dağılımı</p>
        <ul className="mt-4 space-y-3">
          {species.map(([id, count]) => (
            <li key={id}>
              <div className="flex items-center justify-between text-sm">
                <span className="font-semibold text-[var(--text-primary)]">{SPECIES_NAMES_TR[id] || id}</span>
                <span className="text-[var(--text-muted)]">{count} adet</span>
              </div>
              <div className="mt-1.5 h-2 overflow-hidden rounded-full bg-white/[0.06]" aria-hidden="true">
                <div className="h-full rounded-full" style={{ width: `${(count / peak) * 100}%`, background: "var(--gradient-ocean)" }} />
              </div>
            </li>
          ))}
        </ul>
        {stats.topSpots[0] && (
          <p className="mt-4 text-sm text-[var(--text-secondary)]">
            En çok gittiğin mera: <b className="text-[var(--text-primary)]">{stats.topSpots[0].spotNameTR}</b> ({stats.topSpots[0].reports} rapor)
          </p>
        )}
      </div>
    </section>
  );
}

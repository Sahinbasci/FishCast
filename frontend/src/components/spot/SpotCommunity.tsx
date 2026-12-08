"use client";

import useSWR from "swr";
import { getSpotAggregate } from "@/lib/api";
import { SPECIES_NAMES_TR, TECHNIQUE_NAMES_TR } from "@/lib/constants";

function Chips({ counts, names, unit }: { counts: Record<string, number>; names: Record<string, string>; unit: string }) {
  return (
    <ul className="mt-3 flex flex-wrap gap-2">
      {Object.entries(counts)
        .sort((a, b) => b[1] - a[1])
        .map(([id, count]) => (
          <li key={id} className="rounded-full border border-white/10 px-3 py-1 text-xs font-semibold text-[var(--text-secondary)]">
            {names[id] || id} <span className="text-[var(--text-muted)]">{count} {unit}</span>
          </li>
        ))}
    </ul>
  );
}

/** Meranın son 24 saatlik anonim topluluk özeti. */
export default function SpotCommunity({ spotId }: { spotId: string }) {
  const { data } = useSWR(["spot-aggregate", spotId], () => getSpotAggregate(spotId), { revalidateOnFocus: false });

  if (!data) {
    return null;
  }

  return (
    <section aria-labelledby="spot-community-title" className="card p-5 lg:p-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="eyebrow">Topluluk · son 24 saat</p>
          <h2 id="spot-community-title" className="mt-3 text-2xl font-bold tracking-[-0.04em] text-[var(--text-primary)]">
            {data.totalReports > 0 ? `${data.totalReports} rapor geldi` : "Henüz rapor yok"}
          </h2>
        </div>
      </div>

      {data.totalReports === 0 ? (
        <p className="mt-3 text-sm leading-6 text-[var(--text-muted)]">
          Bu merada son 24 saatte rapor bırakılmadı. Sahadaysan aşağıdan ilk raporu sen bırak; skorlar topluluk sinyaliyle keskinleşir.
        </p>
      ) : (
        <div className="mt-4 grid gap-5 sm:grid-cols-2">
          <div>
            <p className="eyebrow">Türler</p>
            <Chips counts={data.speciesCounts} names={SPECIES_NAMES_TR} unit="adet" />
          </div>
          <div>
            <p className="eyebrow">Teknikler</p>
            <Chips counts={data.techniqueCounts} names={TECHNIQUE_NAMES_TR} unit="rapor" />
          </div>
        </div>
      )}
    </section>
  );
}

import Link from "next/link";
import FavoriteButton from "@/components/spot/FavoriteButton";
import ScoreGauge from "@/components/ui/ScoreGauge";
import { REGION_COLORS, REGION_NAMES_TR } from "@/lib/constants";
import type { SpotScoreSummary, SpotType } from "@/lib/types";

interface SpotCardProps {
  spot: SpotType;
  score?: SpotScoreSummary;
}

/** Meralar listesindeki kart: skor, bölge, öne çıkan türler ve favori yıldızı. */
export default function SpotCard({ spot, score }: SpotCardProps) {
  const regionColor = REGION_COLORS[spot.regionId] || "#7ca4c6";
  const isNoGo = score?.noGo.isNoGo ?? false;

  return (
    <article className="card-interactive relative flex flex-col p-5">
      <div className="flex items-start justify-between gap-4">
        <div className="min-w-0">
          <p className="eyebrow" style={{ color: regionColor }}>
            {REGION_NAMES_TR[spot.regionId] || spot.regionId}
          </p>
          <h2 className="mt-3 text-2xl font-bold tracking-[-0.04em] text-[var(--text-primary)]">
            <Link href={`/spot/${spot.id}`} className="after:absolute after:inset-0 after:rounded-[var(--radius-xl)]">
              {spot.name}
            </Link>
          </h2>
        </div>
        {score ? (
          <ScoreGauge score={score.overallScore} size="md" noGo={isNoGo} />
        ) : (
          <div className="skeleton h-14 w-14 rounded-full" aria-hidden="true" />
        )}
      </div>

      {spot.description && (
        <p className="mt-3 line-clamp-2 text-sm leading-6 text-[var(--text-secondary)]">{spot.description}</p>
      )}

      <div className="mt-4 flex flex-wrap gap-2">
        {isNoGo ? (
          <span className="rounded-full border border-[rgba(239,68,68,0.3)] bg-[rgba(239,68,68,0.1)] px-3 py-1 text-xs font-semibold text-[var(--red-light)]">
            Bugün NO-GO
          </span>
        ) : (
          score?.topSpecies.slice(0, 3).map((species) => (
            <span key={species.speciesId} className="rounded-full border border-white/10 px-3 py-1 text-xs font-semibold text-[var(--text-secondary)]">
              {species.speciesNameTR} <span className="text-[var(--text-muted)]">{species.score0to100}</span>
            </span>
          ))
        )}
        {spot.pelagicCorridor && (
          <span className="rounded-full border border-white/10 px-3 py-1 text-xs font-semibold text-[var(--teal-primary)]">Pelajik geçiş</span>
        )}
      </div>

      <div className="relative z-10 mt-4 flex items-center justify-between gap-3 pt-1">
        <span className="text-xs text-[var(--text-muted)]">Ayrıntı ve rapor için karta dokun</span>
        <FavoriteButton spotId={spot.id} spotName={spot.name} compact />
      </div>
    </article>
  );
}

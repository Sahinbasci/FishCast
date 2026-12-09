"use client";

import Link from "next/link";
import type { RegionDecisionType } from "@/lib/types";
import { REGION_COLORS, REGION_NAMES_TR } from "@/lib/constants";
import TargetCard from "./TargetCard";
import TechniqueTag from "./TechniqueTag";

function getWhyIcon(message: string) {
  const lower = message.toLocaleLowerCase("tr-TR");
  if (lower.includes("için uygun mera")) {
    return "Mera";
  }
  if (lower.includes("rüzgâr") || lower.includes("poyraz") || lower.includes("lodos")) {
    return "Rüzgâr";
  }
  if (lower.includes("pelajik") || lower.includes("göç")) {
    return "Göç";
  }
  if (lower.includes("korunaklı") || lower.includes("sakin")) {
    return "Siper";
  }
  if (lower.includes("su") || lower.includes("akıntı")) {
    return "Akıntı";
  }
  return "Not";
}

interface RegionCardProps {
  region: RegionDecisionType;
}

export default function RegionCard({ region }: RegionCardProps) {
  const spot = region.recommendedSpot;
  const regionColor = REGION_COLORS[region.regionId] || "#7ca4c6";
  const regionName = REGION_NAMES_TR[region.regionId] || region.regionId;
  const leadTarget = spot.targets[0];

  return (
    <article className="card-interactive overflow-hidden">
      <div className="h-1 w-full" style={{ background: `linear-gradient(90deg, ${regionColor}, transparent)` }} />
      <div className="space-y-5 p-5">
        <div className="flex items-start justify-between gap-4">
          <div className="min-w-0">
            <p className="eyebrow" style={{ color: regionColor }}>{regionName}</p>
            <Link
              href={`/spot/${spot.spotId}`}
              className="mt-3 inline-block break-words text-[1.6rem] font-bold leading-tight tracking-[-0.04em] text-[var(--text-primary)] transition-colors hover:text-[var(--blue-light)]"
            >
              {spot.nameTR}
            </Link>
            <p className="mt-2 text-sm text-[var(--text-secondary)]">
              {Math.round(spot.spotWindBandKmhMin)}–{Math.round(spot.spotWindBandKmhMax)} km/sa rüzgâr bandı
            </p>
          </div>

          {leadTarget && (
            <div className="shrink-0 rounded-[var(--radius-lg)] border border-ink/10 bg-[var(--bg-raised)] px-4 py-3 text-right">
              <p className="text-xs uppercase tracking-[0.18em] text-[var(--text-dim)]">Lider skor</p>
              <p className="mt-2 text-3xl font-bold tracking-[-0.05em]" style={{ color: regionColor }}>
                {leadTarget.score0to100}
              </p>
              <p className="text-xs text-[var(--text-secondary)]">{leadTarget.speciesNameTR}</p>
            </div>
          )}
        </div>

        <div className="grid gap-3">
          {spot.targets.slice(0, 2).map((target) => (
            <TargetCard key={target.speciesId} target={target} />
          ))}
        </div>

        {(spot.recommendedTechniques.length > 0 || spot.avoidTechniques.length > 0) && (
          <div className="grid gap-3 md:grid-cols-2">
            <div className="surface-note p-4">
              <p className="eyebrow">İlk tercih</p>
              <div className="mt-3 flex flex-wrap gap-2">
                {spot.recommendedTechniques.length > 0 ? (
                  spot.recommendedTechniques.slice(0, 2).map((technique) => (
                    <TechniqueTag
                      key={technique.techniqueId}
                      name={technique.techniqueNameTR}
                      type="recommended"
                      hint={technique.setupHintTR}
                    />
                  ))
                ) : (
                  <span className="text-sm text-[var(--text-muted)]">Takım önerisi yok.</span>
                )}
              </div>
            </div>

            <div className="surface-note p-4">
              <p className="eyebrow">Uzak dur</p>
              <div className="mt-3 flex flex-wrap gap-2">
                {spot.avoidTechniques.length > 0 ? (
                  spot.avoidTechniques.slice(0, 1).map((technique) => (
                    <TechniqueTag
                      key={technique.techniqueId}
                      name={technique.techniqueNameTR}
                      type="avoid"
                      reason={technique.reasonTR}
                    />
                  ))
                ) : (
                  <span className="text-sm text-[var(--text-muted)]">Belirgin kaçınma tekniği yok.</span>
                )}
              </div>
            </div>
          </div>
        )}

        {spot.reportSignals24h && spot.reportSignals24h.totalReports > 0 && (
          <div className="surface-note p-4">
            <div className="flex items-center justify-between gap-3">
              <p className="text-sm font-semibold text-[var(--text-primary)]">Topluluk sinyali</p>
              <span className="rounded-full border border-ink/10 px-2.5 py-1 text-[11px] font-semibold text-[var(--text-primary)]">
                {spot.reportSignals24h.totalReports} rapor
              </span>
            </div>
          </div>
        )}

        {spot.whyTR.length > 0 && (
          <div className="surface-note p-4">
            <p className="eyebrow">Neden burada?</p>
            <div className="mt-3 flex flex-wrap gap-2">
              {spot.whyTR.slice(0, 2).map((message) => (
                <div key={message} className="inline-flex items-center gap-2 rounded-full border border-ink/10 bg-ink/[0.03] px-3 py-1.5 text-sm text-[var(--text-secondary)]">
                  <span className="rounded-full border border-ink/10 px-2 py-0.5 text-[10px] uppercase tracking-[0.18em] text-[var(--text-muted)]">
                    {getWhyIcon(message)}
                  </span>
                  <span>{message}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </article>
  );
}

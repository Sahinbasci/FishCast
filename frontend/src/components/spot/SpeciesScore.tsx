import type { SpeciesScoreType } from "@/lib/types";
import ScoreGauge from "@/components/ui/ScoreGauge";
import ModeBadge from "@/components/ui/ModeBadge";
import ConfidenceDot from "@/components/ui/ConfidenceDot";
import TechniqueTag from "@/components/decision/TechniqueTag";
import { SEASON_STATUS_CONFIG } from "@/lib/constants";
import { withAlpha } from "@/lib/color";
import { describeSpotFit } from "@/lib/spotFit";

interface SpeciesScoreProps {
  species: SpeciesScoreType;
}

export default function SpeciesScoreRow({ species }: SpeciesScoreProps) {
  const seasonCfg = SEASON_STATUS_CONFIG[species.seasonStatus];
  const isDimmed = species.seasonStatus === "closed" || species.seasonStatus === "off";
  const fit = describeSpotFit(species.breakdown?.spotFit);
  const fitColor = fit?.tone === "positive" ? "var(--teal-primary)" : "var(--sand-primary)";

  return (
    <div className={`card p-5 ${isDimmed ? "opacity-45" : ""}`}>
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="eyebrow">Tür kartı</p>
          <div className="mt-3 flex items-center gap-2">
            <span className="text-lg font-semibold text-[var(--text-primary)]">{species.speciesNameTR}</span>
            <ModeBadge mode={species.mode} />
          </div>
        </div>
        <div className="flex-shrink-0">
          <ScoreGauge score={species.score0to100} size="lg" noGo={species.suppressedByNoGo} />
        </div>
      </div>

      <div className="mt-4 flex flex-wrap items-center gap-2">
        <ConfidenceDot confidence={species.confidence0to1} />
        {species.bestTime && (
          <span className="text-xs text-[var(--text-muted)]">En iyi zaman: {species.bestTime}</span>
        )}
        {seasonCfg && species.seasonStatus !== "active" && (
          <span
            className="rounded-full px-2 py-0.5 text-[11px] font-semibold"
            style={{
              color: seasonCfg.color,
              backgroundColor: seasonCfg.bg,
              border: `1px solid ${withAlpha(seasonCfg.color, 15)}`,
            }}
          >
            {seasonCfg.label}
          </span>
        )}
      </div>

      {(species.recommendedTechniques.length > 0 || species.avoidTechniques.length > 0) && (
        <div className="mt-4 flex flex-wrap gap-2">
          {species.recommendedTechniques.map((technique) => (
            <TechniqueTag key={technique.techniqueId} name={technique.techniqueNameTR} type="recommended" hint={technique.setupHintTR} />
          ))}
          {species.avoidTechniques.map((technique) => (
            <TechniqueTag key={technique.techniqueId} name={technique.techniqueNameTR} type="avoid" reason={technique.reasonTR} />
          ))}
        </div>
      )}

      {fit && seasonCfg?.showBreakdown !== false && (
        <div className="mt-5 border-t border-ink/8 pt-4">
          <div className="flex flex-wrap items-center gap-x-3 gap-y-2">
            <span className="eyebrow">Mera uyumu</span>
            <span
              className="rounded-full px-2.5 py-0.5 text-xs font-bold"
              style={{ color: fitColor, border: `1px solid ${fitColor}`, backgroundColor: "rgb(var(--ink) / 0.03)" }}
              aria-label={`Mera uyumu ${fit.label} puan`}
            >
              {fit.label}
            </span>
            <span className="text-xs text-[var(--text-muted)]">{fit.summary}</span>
          </div>
          {species.spotFitReasonsTR && species.spotFitReasonsTR.length > 0 && (
            <ul className="mt-3 flex flex-wrap gap-2">
              {species.spotFitReasonsTR.map((reason) => (
                <li
                  key={reason}
                  className="rounded-full border border-ink/10 px-3 py-1 text-xs font-semibold text-[var(--text-secondary)]"
                >
                  {reason}
                </li>
              ))}
            </ul>
          )}
        </div>
      )}

      {species.breakdown && seasonCfg?.showBreakdown !== false && (
        <div className="mt-4 grid grid-cols-5 gap-2 border-t border-ink/8 pt-4 text-xs">
          {[
            { label: "Basınç", value: species.breakdown.pressure },
            { label: "Rüzgâr", value: species.breakdown.wind },
            { label: "Su", value: species.breakdown.seaTemp },
            { label: "Solunar", value: species.breakdown.solunar },
            { label: "Zaman", value: species.breakdown.time },
          ].map((item) => (
            <div key={item.label} className="rounded-[var(--radius-md)] bg-ink/[0.02] px-2 py-2 text-center">
              <span className="block text-[10px] uppercase tracking-[0.16em] text-[var(--text-dim)]">{item.label}</span>
              <span className="mt-1 block font-semibold text-[var(--text-secondary)]">{(item.value * 100).toFixed(0)}%</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

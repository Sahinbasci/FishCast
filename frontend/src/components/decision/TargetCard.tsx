import type { DecisionTargetType } from "@/lib/types";
import ScoreGauge from "@/components/ui/ScoreGauge";
import ModeBadge from "@/components/ui/ModeBadge";
import ConfidenceDot from "@/components/ui/ConfidenceDot";

interface TargetCardProps {
  target: DecisionTargetType;
}

export default function TargetCard({ target }: TargetCardProps) {
  return (
    <div
      className="flex items-center gap-3.5 rounded-[var(--radius-lg)] p-3 transition-all hover:bg-white/[0.05]"
      style={{
        background: "rgba(255, 255, 255, 0.025)",
        border: "1px solid rgba(255, 255, 255, 0.08)",
      }}
    >
      <ScoreGauge score={target.score0to100} size="md" />
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2.5">
          <span className="truncate text-base font-semibold text-[var(--text-primary)]">
            {target.speciesNameTR}
          </span>
          <ModeBadge mode={target.mode} />
        </div>
        <div className="mt-2">
          <ConfidenceDot confidence={target.confidence0to1} />
        </div>
      </div>
    </div>
  );
}

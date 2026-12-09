import { withAlpha } from "@/lib/color";
import { MODE_CONFIG } from "@/lib/constants";

interface ModeBadgeProps {
  mode: string;
}

export default function ModeBadge({ mode }: ModeBadgeProps) {
  const config = MODE_CONFIG[mode] || MODE_CONFIG.chasing;
  return (
    <span
      className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[11px] font-semibold backdrop-blur-md"
      style={{
        backgroundColor: withAlpha(config.color, 9),
        color: config.color,
        border: `1px solid ${withAlpha(config.color, 18)}`,
        boxShadow: "inset 0 1px 0 rgb(var(--ink) / 0.05)",
      }}
    >
      <span
        className="w-1.5 h-1.5 rounded-full"
        style={{
          backgroundColor: config.color,
          boxShadow: `0 0 4px ${withAlpha(config.color, 38)}`,
        }}
      />
      {config.label}
    </span>
  );
}

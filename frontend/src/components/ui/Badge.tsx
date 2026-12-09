import { withAlpha } from "@/lib/color";

interface BadgeProps {
  label: string;
  color?: string;
  bgColor?: string;
}

export default function Badge({ label, color = "var(--blue-primary)" }: BadgeProps) {
  return (
    <span
      className="inline-flex items-center rounded-full px-3 py-1 text-xs font-semibold"
      style={{
        color,
        backgroundColor: withAlpha(color, 8),
        border: `1px solid ${withAlpha(color, 18)}`,
      }}
    >
      {label}
    </span>
  );
}

interface BadgeProps {
  label: string;
  color?: string;
  bgColor?: string;
}

export default function Badge({ label, color = "#3b82f6" }: BadgeProps) {
  return (
    <span
      className="inline-flex items-center rounded-full px-3 py-1 text-xs font-semibold"
      style={{
        color,
        backgroundColor: `${color}14`,
        border: `1px solid ${color}24`,
      }}
    >
      {label}
    </span>
  );
}

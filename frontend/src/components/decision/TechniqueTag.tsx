interface TechniqueTagProps {
  name: string;
  type: "recommended" | "avoid";
  hint?: string | null;
  reason?: string;
}

export default function TechniqueTag({ name, type, hint, reason }: TechniqueTagProps) {
  const isRecommended = type === "recommended";

  return (
    <div
      className="inline-flex cursor-default items-center gap-2 rounded-full px-3 py-1.5 text-xs font-semibold transition-colors"
      style={{
        color: isRecommended ? "var(--text-primary)" : "var(--red-light)",
        backgroundColor: isRecommended ? "rgba(255,255,255,0.05)" : "rgba(217,106,96,0.1)",
        border: `1px solid ${isRecommended ? "rgba(255,255,255,0.1)" : "rgba(217,106,96,0.18)"}`,
      }}
      title={hint || reason || ""}
    >
      <span
        className="h-2 w-2 rounded-full"
        style={{
          backgroundColor: isRecommended ? "var(--teal-primary)" : "var(--red-primary)",
          boxShadow: isRecommended
            ? "0 0 0 4px rgba(104,184,176,0.14)"
            : "0 0 0 4px rgba(217,106,96,0.12)",
        }}
      />
      <span>{name}</span>
    </div>
  );
}

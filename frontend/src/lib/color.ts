/**
 * Renklere saydamlık eklemek için tema dostu yardımcı.
 *
 * Eskiden renk dizgesinin sonuna onaltılık alfa ekleniyordu (`${"#60a5fa"}18`).
 * Renkler artık tema değişkeni (`var(--score-high)`) olduğundan bu çalışmaz;
 * `color-mix` hem hex hem de `var()` ile çalışır.
 */
export function withAlpha(color: string, percent: number): string {
  const clamped = Math.max(0, Math.min(100, percent));
  return `color-mix(in srgb, ${color} ${clamped}%, transparent)`;
}

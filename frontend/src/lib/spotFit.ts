/**
 * Mera uyumu (API 2.2 / contract 1.7): bir türün skoruna bu meranın kattığı ya da
 * götürdüğü puan. Hava bütün şehir için aynıdır; meraları ayrıştıran bileşen budur.
 */
export interface SpotFitView {
  /** "+4" / "−3" biçiminde işaretli puan */
  label: string;
  /** Okunabilir özet: "Bu tür için güçlü mera" */
  summary: string;
  tone: "positive" | "negative";
}

/** Puan 0 ya da tanımsızsa gösterilecek bir şey yoktur. */
export function describeSpotFit(points: number | undefined | null): SpotFitView | null {
  if (points === undefined || points === null || points === 0 || Number.isNaN(points)) {
    return null;
  }
  const positive = points > 0;
  const strong = Math.abs(points) >= 4;
  return {
    label: positive ? `+${points}` : `−${Math.abs(points)}`,
    summary: positive
      ? strong
        ? "Bu tür için güçlü mera"
        : "Bu tür için ortalamanın üstünde"
      : strong
        ? "Bu tür için zayıf mera"
        : "Bu tür için ortalamanın altında",
    tone: positive ? "positive" : "negative",
  };
}

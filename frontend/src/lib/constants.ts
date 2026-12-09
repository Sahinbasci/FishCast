/**
 * FishCast frontend constants.
 * API URL, region colors, species/technique Turkish names.
 */

/**
 * Local fallback intentionally uses 127.0.0.1 instead of localhost because
 * Safari may resolve localhost via IPv6 (::1) while the local API listens on IPv4.
 */
export const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000/api/v1";

/** Bölge renkleri (tema değişkenleri — globals.css) */
export const REGION_COLORS: Record<string, string> = {
  avrupa: "var(--region-avrupa)",
  anadolu: "var(--region-anadolu)",
  city_belt: "var(--region-city)",
};

/** Etiket renkleri (mera profili rozetleri) */
export const TAG_COLORS = {
  blue: "var(--tag-blue)",
  teal: "var(--tag-teal)",
  sand: "var(--tag-sand)",
  green: "var(--tag-green)",
} as const;

/** Region Türkçe adları */
export const REGION_NAMES_TR: Record<string, string> = {
  avrupa: "Avrupa Yakası",
  anadolu: "Anadolu Yakası",
  city_belt: "Şehir Hattı",
};

/** Tür Türkçe adları */
export const SPECIES_NAMES_TR: Record<string, string> = {
  istavrit: "İstavrit",
  cinekop: "Çinekop",
  sarikanat: "Sarıkanat",
  palamut: "Palamut",
  karagoz: "Karagöz",
  lufer: "Lüfer",
  levrek: "Levrek",
  kolyoz: "Kolyoz",
  mirmir: "Mırmır",
};

/** Teknik Türkçe adları */
export const TECHNIQUE_NAMES_TR: Record<string, string> = {
  capari: "Çapari",
  kursun_arkasi: "Kurşun Arkası",
  spin: "Spin",
  lrf: "LRF",
  surf: "Surf",
  yemli_dip: "Yemli Dip",
  shore_jig: "Shore Jig",
};

/** Skor rengi (tema değişkeni; aydınlık temada daha koyu tonlar — globals.css) */
export function getScoreColor(score: number): string {
  if (score >= 80) return "var(--score-high)";
  if (score >= 60) return "var(--score-good)";
  if (score >= 40) return "var(--score-mid)";
  return "var(--score-low)";
}

/**
 * Skor rengi, sabit hex olarak: Leaflet harita işaretleri gibi CSS değişkeni
 * okuyamayan SVG öznitelikleri için. Harita karoları iki temada da açık/koyu
 * kontrastlı olduğundan tek palet yeterli.
 */
export function getScoreHex(score: number): string {
  if (score >= 80) return "#3b82f6";
  if (score >= 60) return "#22c55e";
  if (score >= 40) return "#f59e0b";
  return "#ef4444";
}

/** Bölge rengi, sabit hex (harita işaretleri için; bkz. getScoreHex) */
export const REGION_HEX: Record<string, string> = {
  avrupa: "#3b82f6",
  anadolu: "#22c55e",
  city_belt: "#f59e0b",
};

/** Skor gradient background */
export function getScoreBg(score: number): string {
  if (score >= 80) return "linear-gradient(135deg, #0ea5e9, #2563eb)";
  if (score >= 60) return "linear-gradient(135deg, #16a34a, #22c55e)";
  if (score >= 40) return "linear-gradient(135deg, #d97706, #f59e0b)";
  return "linear-gradient(135deg, #dc2626, #ef4444)";
}

/** Mode badge bilgisi */
export const MODE_CONFIG: Record<string, { label: string; color: string; bg: string }> = {
  chasing: { label: "Aktif", color: "var(--mode-chasing)", bg: "rgba(34, 197, 94, 0.16)" },
  selective: { label: "Seçici", color: "var(--mode-selective)", bg: "rgba(245, 158, 11, 0.16)" },
  holding: { label: "Pasif", color: "var(--mode-holding)", bg: "rgba(239, 68, 68, 0.14)" },
};

/** SeasonStatus UI config — v1.3.2 */
export const SEASON_STATUS_CONFIG: Record<string, { label: string; color: string; bg: string; showBreakdown: boolean }> = {
  peak:     { label: "Sezon Zirvesi",               color: "var(--season-peak)",     bg: "rgba(34,197,94,0.12)",  showBreakdown: true },
  shoulder: { label: "Geçiş Dönemi",                color: "var(--season-shoulder)", bg: "rgba(6,182,212,0.12)",  showBreakdown: true },
  active:   { label: "Sezonda",                     color: "var(--season-active)",   bg: "rgba(245,158,11,0.12)", showBreakdown: true },
  off:      { label: "Sezon Dışı (Parça İhtimali)", color: "var(--season-off)",      bg: "rgba(139,92,246,0.12)", showBreakdown: false },
  closed:   { label: "Kapalı (Legacy)",             color: "var(--text-dim)",        bg: "rgb(var(--ink) / 0.05)", showBreakdown: false },
};

/** Harita varsayılan merkez (Istanbul Boğazı) */
export const MAP_CENTER: [number, number] = [41.06, 29.03];
export const MAP_ZOOM = 12;

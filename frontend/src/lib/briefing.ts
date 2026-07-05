import { REGION_NAMES_TR } from "./constants";
import type { DecisionResponseType } from "./types";

export interface BosphorusBriefing {
  status: "go" | "watch" | "hold";
  title: string;
  summary: string;
  notes: string[];
  topTechniques: string[];
  focusSpot?: string;
  focusRegion?: string;
  focusWindow?: string;
}

const NORTH_WINDS = new Set(["poyraz", "yildiz", "karayel", "yıldız"]);
const SOUTH_WINDS = new Set(["lodos", "kible", "kıble", "kesisleme", "keşişleme"]);

function normalizeWindName(value: string) {
  return value.toLocaleLowerCase("tr-TR");
}

export function createBosphorusBriefing(decision: DecisionResponseType): BosphorusBriefing {
  const topRegion = [...decision.regions].sort((left, right) => {
    const leftScore = left.recommendedSpot.targets[0]?.score0to100 ?? 0;
    const rightScore = right.recommendedSpot.targets[0]?.score0to100 ?? 0;
    return rightScore - leftScore;
  })[0];

  const bestScore = topRegion?.recommendedSpot.targets[0]?.score0to100 ?? 0;
  const windName = normalizeWindName(decision.daySummary.windDirectionTR);
  const windMax = decision.daySummary.windSpeedKmhMax;
  const topTechniques = topRegion?.recommendedSpot.recommendedTechniques.map((tech) => tech.techniqueNameTR) ?? [];
  const focusWindow = decision.bestWindows[0]
    ? `${decision.bestWindows[0].startLocal}-${decision.bestWindows[0].endLocal}`
    : undefined;

  let status: BosphorusBriefing["status"] = "watch";
  let title = "Bugün seçici bir av günü";
  let summary = "Saat ve takımı doğru seçersen kısa yoklamadan sonuç alınabilir.";

  if (decision.noGo.isNoGo) {
    status = "hold";
    title = "Bugün güvenlik önde";
    summary = "Rüzgâr ve deniz düzeni kıyıda ısrar etmek için uygun değil; korunaklı hatlar dışında risk alma.";
  } else if (decision.health?.status === "bad") {
    status = "watch";
    title = "Veri kırık, sahada göz teyidi şart";
    summary = "Model yön gösteriyor ama su rengi, çapariye vuran yem balığı ve akıntı hattını kıyıda mutlaka teyit et.";
  } else if (bestScore >= 70) {
    status = "go";
    title = "Boğaz fırsat veriyor";
    summary = "Planlı gidersen pencere açık; hedefi ve takımı dağıtmadan avlanmak bugün fark yaratır.";
  } else if (bestScore < 45) {
    status = "hold";
    title = "Israr günü değil";
    summary = "Uzun mesai yerine kısa keşif daha mantıklı; aktif balık yerine dipte sabır isteyen bir gün olabilir.";
  }

  if (!decision.noGo.isNoGo && NORTH_WINDS.has(windName) && windMax <= 18) {
    summary = "Kuzeyli rüzgâr hafif çalışıyor; Boğaz'da su daha düzgün akar, geçiş balığını ve çapari-LRF ritmini okumak kolaylaşır.";
  } else if (!decision.noGo.isNoGo && SOUTH_WINDS.has(windName) && windMax >= 18) {
    summary = "Güneyli rüzgâr yüklü; lodoslu düzende su bulanabilir, korunaklı koylar ve doğal yem daha emniyetli tercih olur.";
  } else if (!decision.noGo.isNoGo && decision.daySummary.pressureTrend === "falling" && decision.daySummary.pressureChange3hHpa <= -1) {
    summary = "Basınç kırılıyor; ilk majör pencereyi kaçırmadan suya girmek bugün en kritik avantaj.";
  } else if (!decision.noGo.isNoGo && decision.daySummary.pressureTrend === "rising" && decision.daySummary.pressureChange3hHpa >= 1) {
    summary = "Basınç yükseliyor; balık seçici olabilir, daha yavaş ve dipten kurulan bir plan daha mantıklı.";
  }

  const notes: string[] = [];
  if (topRegion) {
    notes.push(
      `Ana plan: ${REGION_NAMES_TR[topRegion.regionId] || topRegion.regionId} tarafında ${topRegion.recommendedSpot.nameTR}.`,
    );
  }
  if (focusWindow) {
    notes.push(`İlk bakılacak pencere: ${focusWindow}.`);
  }
  if (topTechniques.length > 0 && !decision.noGo.isNoGo) {
    notes.push(`İlk takım sırası: ${topTechniques.slice(0, 3).join(", ")}.`);
  }
  if (decision.health?.status === "bad") {
    notes.push("Su sıcaklığı fallback geldiği için kıyıda iki farklı derinliği denemeden yer değiştirme.");
  } else if (decision.health?.status === "degraded") {
    notes.push("Veri parçalı geldiği için ilk yarım saatte sahadaki reaksiyona göre takımı hızla güncelle.");
  }

  return {
    status,
    title,
    summary,
    notes,
    topTechniques,
    focusSpot: topRegion?.recommendedSpot.nameTR,
    focusRegion: topRegion ? (REGION_NAMES_TR[topRegion.regionId] || topRegion.regionId) : undefined,
    focusWindow,
  };
}

"use client";

import { useState, useSyncExternalStore } from "react";
import dynamic from "next/dynamic";
import Link from "next/link";
import { withAlpha } from "@/lib/color";
import { MAP_CENTER, MAP_ZOOM, REGION_COLORS, REGION_HEX, REGION_NAMES_TR, getScoreColor, getScoreHex } from "@/lib/constants";
import type { SpotScoreSummary, SpotType } from "@/lib/types";

const MapContainer = dynamic(
  () => import("react-leaflet").then((module) => module.MapContainer),
  { ssr: false },
);
const TileLayer = dynamic(
  () => import("react-leaflet").then((module) => module.TileLayer),
  { ssr: false },
);
const CircleMarker = dynamic(
  () => import("react-leaflet").then((module) => module.CircleMarker),
  { ssr: false },
);
const Popup = dynamic(
  () => import("react-leaflet").then((module) => module.Popup),
  { ssr: false },
);
const Tooltip = dynamic(
  () => import("react-leaflet").then((module) => module.Tooltip),
  { ssr: false },
);
const ZoomControl = dynamic(
  () => import("react-leaflet").then((module) => module.ZoomControl),
  { ssr: false },
);

interface SpotMapProps {
  spots: SpotType[];
  scores?: SpotScoreSummary[];
}

function subscribe() {
  return () => {};
}

export default function SpotMap({ spots, scores }: SpotMapProps) {
  const isHydrated = useSyncExternalStore(subscribe, () => true, () => false);
  const [selectedSpotId, setSelectedSpotId] = useState<string | null>(null);

  if (!isHydrated) {
    return (
      <div className="card flex h-[640px] items-center justify-center">
        <div className="text-center">
          <div className="mx-auto mb-3 flex h-12 w-12 items-center justify-center rounded-2xl border border-ink/10 bg-ink/[0.04]">
            <div className="h-5 w-5 animate-spin rounded-full border-2 border-ink/30 border-t-white" />
          </div>
          <span className="text-sm text-[var(--text-dim)]">Harita yükleniyor...</span>
        </div>
      </div>
    );
  }

  const scoreMap = new Map(scores?.map((entry) => [entry.spotId, entry]));
  const rankedSpots = [...spots].sort((left, right) => {
    const leftScore = scoreMap.get(left.id)?.overallScore || 0;
    const rightScore = scoreMap.get(right.id)?.overallScore || 0;
    return rightScore - leftScore;
  });
  const activeSpotId = rankedSpots.some((spot) => spot.id === selectedSpotId)
    ? selectedSpotId
    : rankedSpots[0]?.id || null;
  const selectedSpot = rankedSpots.find((spot) => spot.id === activeSpotId) || rankedSpots[0];
  const selectedScore = selectedSpot ? scoreMap.get(selectedSpot.id) : undefined;

  return (
    <div className="card overflow-hidden">
      <div className="grid gap-0 xl:grid-cols-[340px_minmax(0,1fr)]">
        <aside className="border-b border-ink/10 bg-[var(--bg-overlay)] p-5 xl:border-b-0 xl:border-r">
          <div className="flex items-start justify-between gap-3">
            <div>
              <p className="eyebrow">Rota listesi</p>
              <h3 className="mt-3 text-[1.65rem] font-bold tracking-[-0.05em] text-[var(--text-primary)]">
                Kıyı noktaları
              </h3>
            </div>
            <span className="rounded-full border border-ink/10 px-3 py-1 font-[var(--font-mono)] text-[11px] uppercase tracking-[0.22em] text-[var(--text-muted)]">
              {spots.length} mera
            </span>
          </div>

          <p className="mt-3 text-sm leading-6 text-[var(--text-secondary)]">
            Solda merayı seç, sağda konumu ve skoru aynı anda oku.
          </p>

          <div className="mt-5 max-h-[300px] space-y-2 overflow-y-auto pr-1 xl:max-h-[548px]">
            {rankedSpots.map((spot) => {
              const scoreData = scoreMap.get(spot.id);
              const topSpecies = scoreData?.topSpecies[0];
              const regionColor = REGION_COLORS[spot.regionId] || "#7ca4c6";
              const score = scoreData?.overallScore || 0;
              const active = selectedSpot?.id === spot.id;

              return (
                <button
                  key={spot.id}
                  type="button"
                  aria-label={`${spot.name} merasını seç`}
                  onClick={() => setSelectedSpotId(spot.id)}
                  className={`w-full rounded-[var(--radius-lg)] border p-4 text-left transition-all ${active ? "border-ink/16 bg-ink/[0.07]" : "border-ink/8 bg-ink/[0.025] hover:bg-ink/[0.05]"}`}
                >
                  <div className="flex items-start justify-between gap-3">
                    <div className="min-w-0">
                      <p className="text-base font-semibold text-[var(--text-primary)]">{spot.name}</p>
                      <p className="mt-1 text-xs uppercase tracking-[0.18em]" style={{ color: regionColor }}>
                        {REGION_NAMES_TR[spot.regionId] || spot.regionId}
                      </p>
                    </div>
                    <span
                      className="score-pill border border-ink/10"
                      style={{
                        color: getScoreColor(score),
                        background: withAlpha(getScoreColor(score), 10),
                      }}
                    >
                      {score}
                    </span>
                  </div>
                  <div className="mt-3 flex items-center justify-between gap-3 text-xs text-[var(--text-secondary)]">
                    <span>{topSpecies?.speciesNameTR || "Tür verisi bekleniyor"}</span>
                    <span>{spot.accuracy === "verified" ? "Doğrulandı" : "Kıyı referansı"}</span>
                  </div>
                </button>
              );
            })}
          </div>
        </aside>

        <div className="relative h-[460px] sm:h-[640px]">
          {selectedSpot && (
            <div className="pointer-events-none absolute left-3 right-3 top-3 z-[500] flex items-center justify-between gap-3 rounded-[var(--radius-lg)] border border-ink/10 bg-[var(--bg-overlay)] p-3 shadow-2xl sm:left-4 sm:right-4 sm:top-4 sm:items-start sm:gap-4 sm:rounded-[var(--radius-xl)] sm:p-4">
              <div className="pointer-events-auto min-w-0">
                <p className="eyebrow hidden sm:block">Seçili mera</p>
                <p className="truncate text-lg font-bold tracking-[-0.04em] text-[var(--text-primary)] sm:mt-3 sm:text-[1.8rem]">
                  {selectedSpot.name}
                </p>
                <p className="mt-2 hidden max-w-xl text-sm leading-6 text-[var(--text-secondary)] sm:block">
                  {REGION_NAMES_TR[selectedSpot.regionId] || selectedSpot.regionId} • {selectedSpot.description}
                </p>
              </div>

              <div className="pointer-events-auto flex shrink-0 items-center gap-2 sm:gap-3">
                {selectedScore && (
                  <div className="rounded-[var(--radius-md)] border border-ink/10 bg-ink/[0.03] px-3 py-1.5 text-right sm:rounded-[var(--radius-lg)] sm:px-4 sm:py-3">
                    <p className="hidden text-xs uppercase tracking-[0.18em] text-[var(--text-dim)] sm:block">Toplam skor</p>
                    <p className="text-xl font-bold tracking-[-0.05em] sm:mt-2 sm:text-3xl" style={{ color: getScoreColor(selectedScore.overallScore) }}>
                      {selectedScore.overallScore}
                    </p>
                  </div>
                )}
                <Link
                  href={`/spot/${selectedSpot.id}`}
                  className="rounded-full px-3 py-2 text-sm font-semibold text-white sm:px-4 sm:py-3"
                  style={{ background: "var(--gradient-ocean)" }}
                >
                  Detayı aç
                </Link>
              </div>
            </div>
          )}

          <div className="pointer-events-none absolute bottom-4 left-4 z-[500] hidden rounded-[var(--radius-md)] border border-ink/10 bg-[var(--bg-overlay)] p-3 text-xs text-[var(--text-secondary)] sm:block">
            <div className="mb-2 font-[var(--font-mono)] uppercase tracking-[0.22em] text-[var(--text-muted)]">
              Harita anahtarı
            </div>
            <div className="space-y-1">
              <div className="flex items-center gap-2">
                <span className="h-2.5 w-2.5 rounded-full bg-[#7ca4c6]" />
                <span>80+ güçlü</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="h-2.5 w-2.5 rounded-full bg-[#6fb37f]" />
                <span>60–79 dengeli</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="h-2.5 w-2.5 rounded-full bg-[#d7ab58]" />
                <span>40–59 temkinli</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="h-2.5 w-2.5 rounded-full bg-[#d96a60]" />
                <span>0–39 zayıf</span>
              </div>
            </div>
          </div>

          <MapContainer center={MAP_CENTER} zoom={MAP_ZOOM} className="h-full w-full" scrollWheelZoom={false} zoomControl={false}>
            <ZoomControl position="bottomright" />
            <TileLayer
              attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> katkıda bulunanlar'
              url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
              maxZoom={19}
            />
            {rankedSpots.map((spot) => {
              const scoreData = scoreMap.get(spot.id);
              const score = scoreData?.overallScore || 0;
              const active = selectedSpot?.id === spot.id;
              // Leaflet işaretleri SVG özniteliği kullanır (CSS değişkeni okumaz): sabit hex
              const pinColor = scoreData ? getScoreHex(score) : (REGION_HEX[spot.regionId] || "#7ca4c6");
              const topSpecies = scoreData?.topSpecies[0];

              return (
                <CircleMarker
                  key={spot.id}
                  center={[spot.lat, spot.lng]}
                  radius={active ? 11 : 8}
                  eventHandlers={{
                    click: () => {
                      setSelectedSpotId(spot.id);
                    },
                  }}
                  pathOptions={{
                    color: active ? "#f6f3ec" : "#09131d",
                    fillColor: pinColor,
                    fillOpacity: active ? 1 : 0.88,
                    weight: active ? 2.5 : 2,
                  }}
                >
                  <Tooltip direction="top" offset={[0, -8]} opacity={1}>
                    <div className="text-xs font-semibold">
                      {spot.name} • {score}
                    </div>
                  </Tooltip>
                  <Popup>
                    <div className="min-w-[200px] text-sm">
                      <div className="text-base font-bold text-[var(--text-primary)]">{spot.name}</div>
                      <div className="mt-1 text-xs text-[var(--text-muted)]">
                        {REGION_NAMES_TR[spot.regionId] || spot.regionId}
                      </div>
                      <div className="mt-3 flex items-center gap-2">
                        <span
                          className="score-pill border border-ink/10"
                          style={{
                            background: withAlpha(getScoreColor(score), 10),
                            color: getScoreColor(score),
                          }}
                        >
                          {score}
                        </span>
                        <span className="text-xs text-[var(--text-secondary)]">
                          {topSpecies?.speciesNameTR || "Tür bilgisi bekleniyor"}
                        </span>
                      </div>
                      <p className="mt-3 text-xs leading-5 text-[var(--text-secondary)]">
                        {spot.description}
                      </p>
                      <Link
                        href={`/spot/${spot.id}`}
                        className="mt-3 inline-flex text-xs font-semibold text-[var(--blue-light)] transition-colors hover:text-[var(--text-primary)]"
                      >
                        Mera detayına git →
                      </Link>
                    </div>
                  </Popup>
                </CircleMarker>
              );
            })}
          </MapContainer>
        </div>
      </div>
    </div>
  );
}

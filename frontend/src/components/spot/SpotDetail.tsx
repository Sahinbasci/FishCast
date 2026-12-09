"use client";

import { useEffect, useState } from "react";
import Badge from "@/components/ui/Badge";
import InlineError from "@/components/ui/InlineError";
import ScoreGauge from "@/components/ui/ScoreGauge";
import { getErrorMessage, getSpotScore } from "@/lib/api";
import { REGION_NAMES_TR, TAG_COLORS } from "@/lib/constants";
import type { SpotDetailScore, SpotType } from "@/lib/types";
import SpeciesScoreRow from "./SpeciesScore";

interface SpotDetailProps {
  spot: SpotType;
}

const DEPTH_TR: Record<string, string> = {
  shallow: "Sığ",
  medium: "Orta",
  deep: "Derin",
};

const CROWD_TR: Record<string, string> = {
  low: "Düşük",
  medium: "Orta",
  high: "Yüksek",
};

const FEATURE_TR: Record<string, string> = {
  kayalık: "Kayalık",
  kumlu: "Kumlu",
  akıntılı: "Akıntılı",
  sakin: "Sakin",
  derin: "Derin",
  sığ: "Sığ",
  gece_uygun: "Gece uygun",
  aydınlatmalı: "Aydınlatmalı",
  aile_uygun: "Aile dostu",
  korunaklı: "Korunaklı",
  kalabalık: "Kalabalık",
  ikonik: "İkonik",
  tarihi: "Tarihi",
  rüzgara_açık: "Rüzgâra açık",
  doğal: "Doğal hat",
};

export default function SpotDetail({ spot }: SpotDetailProps) {
  const [score, setScore] = useState<SpotDetailScore | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    async function loadScore() {
      setLoading(true);
      setError(null);
      try {
        const data = await getSpotScore(spot.id);
        if (!cancelled) {
          setScore(data);
        }
      } catch (err) {
        if (!cancelled) {
          setScore(null);
          setError(getErrorMessage(err, "Mera skoru alınamadı."));
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    void loadScore();

    return () => {
      cancelled = true;
    };
  }, [spot.id]);

  const weather = score?.weather as Record<string, unknown> | undefined;
  const leadSpecies = score?.speciesScores[0];
  const windDirection = typeof weather?.windDirectionTR === "string" ? weather.windDirectionTR : null;

  return (
    <div className="space-y-6">
      <section className="card p-6 lg:p-8">
        <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_200px]">
          <div>
            <p className="eyebrow">Mera profili</p>
            <h1 className="mt-4 text-4xl font-extrabold tracking-[-0.05em] text-[var(--text-primary)]">
              {spot.name}
            </h1>
            {spot.description && (
              <p className="mt-4 max-w-3xl text-base leading-8 text-[var(--text-secondary)]">
                {spot.description}
              </p>
            )}

            <div className="mt-5 flex flex-wrap gap-2">
              <Badge label={REGION_NAMES_TR[spot.regionId] || spot.regionId} color={TAG_COLORS.blue} />
              {/* Bölge adı yakayı zaten söylüyorsa (Avrupa/Anadolu Yakası) aynı rozeti iki kez gösterme */}
              {spot.regionId === "city_belt" && (
                <Badge label={spot.shore === "european" ? "Avrupa Yakası" : "Anadolu Yakası"} color={TAG_COLORS.teal} />
              )}
              <Badge label={`Kalabalık: ${CROWD_TR[spot.urbanCrowdRisk] || spot.urbanCrowdRisk}`} color={TAG_COLORS.sand} />
              <Badge label={`Derinlik: ${DEPTH_TR[spot.depth] || spot.depth}`} color={TAG_COLORS.green} />
            </div>

            <div className="mt-5 flex flex-wrap gap-2">
              {spot.features.map((feature) => (
                <span
                  key={feature}
                  className="rounded-full border border-ink/10 px-3 py-1 text-xs font-semibold text-[var(--text-secondary)]"
                >
                  {FEATURE_TR[feature] || feature}
                </span>
              ))}
            </div>

            <div className="mt-6 grid gap-3 sm:grid-cols-3">
              <div className="surface-note p-4">
                <p className="eyebrow">Koordinat</p>
                <p className="mt-3 text-sm font-semibold text-[var(--text-primary)]">
                  {spot.accuracy === "verified" ? "Doğrulanmış" : "Kıyı referansı"}
                </p>
              </div>
              <div className="surface-note p-4">
                <p className="eyebrow">Koridor</p>
                <p className="mt-3 text-sm font-semibold text-[var(--text-primary)]">
                  {spot.pelagicCorridor ? "Pelajik geçiş" : "Sabit kıyı oyunu"}
                </p>
              </div>
              <div className="surface-note p-4">
                <p className="eyebrow">Öne çıkan tür</p>
                <p className="mt-3 text-sm font-semibold text-[var(--text-primary)]">
                  {leadSpecies?.speciesNameTR || "Skor bekleniyor"}
                </p>
              </div>
            </div>
          </div>

          <div className="flex flex-col items-center justify-center rounded-[var(--radius-xl)] border border-ink/10 bg-[var(--bg-raised)] p-5">
            {score ? (
              <>
                <ScoreGauge score={score.overallScore} size="xl" noGo={score.noGo.isNoGo} />
                <p className="mt-4 text-center text-sm text-[var(--text-secondary)]">
                  {score.noGo.isNoGo ? "Bugün temkinli yaklaş" : "Toplam saha skoru"}
                </p>
              </>
            ) : (
              <div className="text-center text-sm text-[var(--text-muted)]">
                {loading ? "Skor hazırlanıyor..." : "Skor bilgisi yok"}
              </div>
            )}
          </div>
        </div>
      </section>

      {weather && (
        <section className="grid grid-cols-2 gap-3 xl:grid-cols-4">
          {[
            {
              label: "Rüzgâr",
              value: `${Number(weather.windSpeedKmh || 0).toFixed(0)} km/sa`,
              note: windDirection || "yön verisi yok",
            },
            {
              label: "Basınç",
              value: `${Number(weather.pressureHpa || 0).toFixed(0)} hPa`,
              note: "anlık basınç",
            },
            {
              label: "Su sıcaklığı",
              value: `${Number(weather.seaTempC || 0).toFixed(1)}°C`,
              note: "anlık su",
            },
            {
              label: "Hava sıcaklığı",
              value: `${Number(weather.airTempC || 0).toFixed(0)}°C`,
              note: "kıyı havası",
            },
          ].map((item) => (
            <div key={item.label} className="metric-cell">
              <p className="eyebrow">{item.label}</p>
              <p className="mt-3 text-2xl font-bold tracking-[-0.04em] text-[var(--text-primary)]">{item.value}</p>
              <p className="mt-2 text-sm text-[var(--text-secondary)]">{item.note}</p>
            </div>
          ))}
        </section>
      )}

      {loading ? (
        <div className="card p-8 text-center">
          <div className="mx-auto mb-3 flex h-12 w-12 items-center justify-center rounded-2xl border border-ink/10 bg-ink/[0.04]">
            <div className="h-5 w-5 animate-spin rounded-full border-2 border-ink/30 border-t-white" />
          </div>
          <p className="text-sm text-[var(--text-muted)]">Tür skorları hesaplanıyor...</p>
        </div>
      ) : score?.speciesScores ? (
        <section className="space-y-4">
          <div>
            <p className="eyebrow">Tür kırılımı</p>
            <h2 className="mt-3 text-2xl font-bold tracking-[-0.04em] text-[var(--text-primary)]">Bugün hangi balık önde?</h2>
          </div>
          <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
            {score.speciesScores.map((species) => (
              <SpeciesScoreRow key={species.speciesId} species={species} />
            ))}
          </div>
        </section>
      ) : error ? (
        <InlineError title="Mera skoru hazır değil" message={error} />
      ) : (
        <div className="card p-8 text-center text-[var(--text-muted)]">
          Skor verisi bulunamadı.
        </div>
      )}

      {score && (
        <section className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_340px]">
          <div className="card p-5">
            <p className="eyebrow">Neden bu skor?</p>
            <h2 className="mt-3 text-2xl font-bold tracking-[-0.04em] text-[var(--text-primary)]">Skoru etkileyen sinyaller</h2>

            <div className="mt-4 grid gap-3 sm:grid-cols-2">
              <div className="surface-note p-4 text-sm leading-6 text-[var(--text-secondary)]">
                <p className="eyebrow">Rüzgâr</p>
                <p className="mt-3">
                  {weather
                    ? `${Number(weather.windSpeedKmh || 0).toFixed(0)} km/sa ve ${windDirection || "yön"} akışı bu meranın maruziyetini belirliyor.`
                    : "Rüzgâr verisi bekleniyor."}
                </p>
              </div>
              <div className="surface-note p-4 text-sm leading-6 text-[var(--text-secondary)]">
                <p className="eyebrow">Basınç ve su</p>
                <p className="mt-3">
                  {weather
                    ? `${Number(weather.pressureHpa || 0).toFixed(0)} hPa basınç ve ${Number(weather.seaTempC || 0).toFixed(1)}°C su sıcaklığı tür davranışını yönlendiriyor.`
                    : "Basınç ve su verisi bekleniyor."}
                </p>
              </div>
            </div>

            {score.activeRules.length > 0 && (
              <div className="mt-5 space-y-3">
                {score.activeRules.map((rule) => (
                  <div key={rule.ruleId} className="surface-note flex gap-3 p-4">
                    <span className="mt-1 text-[var(--sand-primary)]">•</span>
                    <div>
                      <p className="text-sm font-semibold text-[var(--text-primary)]">{rule.messageTR}</p>
                      <p className="mt-1 text-xs text-[var(--text-muted)]">
                        Kural etkisi: {rule.appliedBonus > 0 ? `+${rule.appliedBonus}` : rule.appliedBonus}
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          <aside className="card p-5">
            <p className="eyebrow">Saha özeti</p>
            <div className="mt-4 space-y-3 text-sm text-[var(--text-secondary)]">
              <div className="surface-note p-4">
                <p className="text-sm font-semibold text-[var(--text-primary)]">Kıyı yönü</p>
                <p className="mt-2">{spot.shore === "european" ? "Avrupa hattı" : "Anadolu hattı"}</p>
              </div>
              <div className="surface-note p-4">
                <p className="text-sm font-semibold text-[var(--text-primary)]">Rota tipi</p>
                <p className="mt-2">{spot.pelagicCorridor ? "Geçiş ve pelajik takip" : "Daha sabit ve kıyı odaklı"}</p>
              </div>
              <div className="surface-note p-4">
                <p className="text-sm font-semibold text-[var(--text-primary)]">Koordinatlar</p>
                <p className="mt-2">
                  {spot.lat.toFixed(5)}, {spot.lng.toFixed(5)}
                </p>
              </div>
            </div>
          </aside>
        </section>
      )}
    </div>
  );
}

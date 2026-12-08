"use client";

import Link from "next/link";
import BosphorusBrief from "@/components/decision/BosphorusBrief";
import BestWindows from "@/components/decision/BestWindows";
import DaySummary from "@/components/decision/DaySummary";
import NoGoOverlay from "@/components/decision/NoGoOverlay";
import RegionCard from "@/components/decision/RegionCard";
import Outlook from "@/components/decision/Outlook";
import FavoritesRow from "@/components/home/FavoritesRow";
import CommunityPulse from "@/components/live/CommunityPulse";
import LiveFeed from "@/components/live/LiveFeed";
import SpotMap from "@/components/map/SpotMap";
import InlineError from "@/components/ui/InlineError";
import { useDecision } from "@/hooks/useDecision";
import { useScoresToday, useSpots } from "@/hooks/useSpots";
import { getErrorMessage } from "@/lib/api";
import { REGION_NAMES_TR } from "@/lib/constants";
import type { DecisionResponseType, SpotScoreSummary, SpotType } from "@/lib/types";

const HERO_STATUS = {
  go: "border-[rgba(34,197,94,0.28)] bg-[rgba(34,197,94,0.14)] text-[var(--green-light)]",
  watch: "border-[rgba(245,158,11,0.28)] bg-[rgba(245,158,11,0.14)] text-[var(--amber-primary)]",
  hold: "border-[rgba(239,68,68,0.28)] bg-[rgba(239,68,68,0.14)] text-[var(--red-light)]",
} as const;

interface HomePageClientProps {
  initialDecision: DecisionResponseType | null;
  initialSpots: SpotType[] | null;
  initialScores: SpotScoreSummary[] | null;
}

/** Renders the interactive homepage using server-primed data plus SWR revalidation. */
export default function HomePageClient({
  initialDecision,
  initialSpots,
  initialScores,
}: HomePageClientProps) {
  const { decision, error: decisionError, isLoading: decisionLoading, retry: retryDecision } = useDecision(initialDecision);
  const { spots, error: spotsError, retry: retrySpots } = useSpots(initialSpots);
  const { scores, error: scoresError, retry: retryScores } = useScoresToday(initialScores);

  const rankedRegions = decision?.regions
    ? [...decision.regions].sort((left, right) => {
      const leftScore = left.recommendedSpot.targets[0]?.score0to100 || 0;
      const rightScore = right.recommendedSpot.targets[0]?.score0to100 || 0;
      return rightScore - leftScore;
    })
    : [];
  const leadRegion = rankedRegions[0];
  const leadTarget = leadRegion?.recommendedSpot.targets[0];
  const leadWindow = decision?.bestWindows[0];
  const reportCount = decision?.regions.reduce(
    (total, region) => total + (region.recommendedSpot.reportSignals24h?.totalReports || 0),
    0,
  ) || 0;
  const statusKey = decision?.noGo.isNoGo
    ? "hold"
    : leadTarget && leadTarget.score0to100 >= 70
      ? "go"
      : "watch";

  if (decisionLoading && !decision) {
    return (
      <div className="flex min-h-[60vh] items-center justify-center">
        <div className="text-center">
          <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-2xl border border-white/10 bg-white/[0.04]">
            <div className="h-5 w-5 animate-spin rounded-full border-2 border-white/30 border-t-white" />
          </div>
          <p className="text-sm text-[var(--text-muted)]">Karar yükleniyor...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      {decision?.noGo.isNoGo && (
        <NoGoOverlay
          reasonsTR={decision.noGo.reasonsTR}
          shelteredExceptions={decision.noGo.shelteredExceptions}
        />
      )}

      <section className="card p-6 lg:p-8">
        <div className="flex flex-wrap items-center gap-3">
          <span className={`rounded-full border px-3 py-1 font-[var(--font-mono)] text-[11px] uppercase tracking-[0.22em] ${HERO_STATUS[statusKey]}`}>
            {statusKey === "go" ? "GO" : statusKey === "watch" ? "MARGINAL" : "NO-GO"}
          </span>
          <span className="rounded-full border border-white/10 px-3 py-1 font-[var(--font-mono)] text-[11px] uppercase tracking-[0.22em] text-[var(--text-muted)]">
            İstanbul kıyı karar hattı
          </span>
        </div>

        <div className="mt-6 grid gap-6 xl:grid-cols-[minmax(0,1.1fr)_360px]">
          <div>
            <p className="eyebrow">Bugünün planı</p>
            <h1 className="mt-3 text-4xl font-extrabold leading-[0.98] tracking-[-0.06em] text-[var(--text-primary)] sm:text-[4.2rem]">
              {leadRegion?.recommendedSpot.nameTR || "Bugün kıyı rotası"}.
            </h1>
            <p className="mt-3 text-lg font-semibold text-[var(--text-secondary)]">
              {leadTarget?.speciesNameTR || "Hedef tür"} için ilk takım {leadRegion?.recommendedSpot.recommendedTechniques[0]?.techniqueNameTR || "bekleniyor"}.
            </p>

            <div className="mt-6 grid gap-3 sm:grid-cols-3">
              <div className="metric-cell">
                <p className="eyebrow">Bölge</p>
                <p className="mt-3 text-xl font-semibold text-[var(--text-primary)]">
                  {leadRegion ? REGION_NAMES_TR[leadRegion.regionId] || leadRegion.regionId : "—"}
                </p>
              </div>
              <div className="metric-cell">
                <p className="eyebrow">İlk pencere</p>
                <p className="mt-3 text-xl font-semibold text-[var(--text-primary)]">
                  {leadWindow ? `${leadWindow.startLocal}-${leadWindow.endLocal}` : "—"}
                </p>
              </div>
              <div className="metric-cell">
                <p className="eyebrow">Topluluk</p>
                <p className="mt-3 text-xl font-semibold text-[var(--text-primary)]">{reportCount} rapor</p>
              </div>
            </div>

            <div className="mt-6 flex flex-wrap gap-3">
              <Link
                href="#harita"
                className="rounded-full px-5 py-3 text-sm font-semibold text-[var(--text-primary)]"
                style={{ background: "var(--gradient-ocean)" }}
              >
                Haritayı aç
              </Link>
              {leadRegion && (
                <Link
                  href={`/spot/${leadRegion.recommendedSpot.spotId}`}
                  className="rounded-full border border-white/10 px-5 py-3 text-sm font-semibold text-[var(--text-secondary)] transition-colors hover:bg-white/[0.04] hover:text-[var(--text-primary)]"
                >
                  Detaya git
                </Link>
              )}
            </div>
          </div>

          <div className="grid gap-3">
            <div className="metric-cell">
              <p className="eyebrow">Öne çıkan mera</p>
              <p className="mt-3 text-3xl font-bold tracking-[-0.05em] text-[var(--text-primary)]">
                {leadRegion?.recommendedSpot.nameTR || "—"}
              </p>
              <p className="mt-1 text-sm text-[var(--text-secondary)]">
                {leadRegion ? REGION_NAMES_TR[leadRegion.regionId] || leadRegion.regionId : "—"}
              </p>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div className="metric-cell">
                <p className="eyebrow">Tür</p>
                <p className="mt-3 text-2xl font-bold tracking-[-0.05em] text-[var(--text-primary)]">
                  {leadTarget?.speciesNameTR || "—"}
                </p>
                <p className="mt-1 text-sm text-[var(--text-secondary)]">
                  {leadTarget ? `${leadTarget.score0to100}/100` : "Skor yok"}
                </p>
              </div>
              <div className="metric-cell">
                <p className="eyebrow">Veri</p>
                <p className="mt-3 text-2xl font-bold tracking-[-0.05em] text-[var(--text-primary)]">
                  {decision?.health?.status === "good"
                    ? "Sağlam"
                    : decision?.health?.status === "degraded"
                      ? "Kısmi"
                      : "Temkinli"}
                </p>
                <p className="mt-1 text-sm text-[var(--text-secondary)]">
                  {decision?.daySummary.dataQuality === "live"
                    ? "Canlı veri"
                    : decision?.daySummary.dataQuality === "cached"
                      ? "Önbellekten"
                      : "Yedek veri"}
                </p>
              </div>
            </div>
          </div>
        </div>
      </section>

      <FavoritesRow scores={scores} />

      <section className="grid gap-6 xl:grid-cols-[minmax(0,0.9fr)_minmax(0,1.1fr)]">
        <div className="card p-6">
          <div className="mb-5 flex items-end justify-between gap-3">
            <div>
              <p className="eyebrow">Kısa not</p>
              <h2 className="mt-2 text-2xl font-bold tracking-[-0.05em] text-[var(--text-primary)]">Boğaz okuması</h2>
            </div>
          </div>
          {decision ? (
            <BosphorusBrief decision={decision} />
          ) : (
            <InlineError
              title="Karar verisi alınamadı"
              message={getErrorMessage(decisionError, "Boğaz kararı şu anda yüklenemiyor.")}
              actionLabel="Tekrar dene"
              onAction={() => {
                void retryDecision();
              }}
            />
          )}
        </div>

        <div className="card p-6">
          <div className="mb-5">
            <p className="eyebrow">Koşullar</p>
            <h2 className="mt-2 text-2xl font-bold tracking-[-0.05em] text-[var(--text-primary)]">Hava ve su</h2>
          </div>
          {decision?.daySummary ? (
            <DaySummary summary={decision.daySummary} />
          ) : (
            <InlineError
              title="Özet veriler alınamadı"
              message={getErrorMessage(decisionError, "Günlük özet şu anda hesaplanamıyor.")}
              actionLabel="Kararı yenile"
              onAction={() => {
                void retryDecision();
              }}
            />
          )}
        </div>
      </section>

      <section className="card p-6">
        <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
          <div>
            <p className="eyebrow">Zamanlama</p>
            <h2 className="mt-2 text-2xl font-bold tracking-[-0.05em] text-[var(--text-primary)]">Verimli pencereler</h2>
          </div>
        </div>
        {decision?.bestWindows && decision.bestWindows.length > 0 ? (
          <BestWindows windows={decision.bestWindows} />
        ) : (
          <div className="rounded-[var(--radius-lg)] border border-dashed border-white/10 p-8 text-center text-sm text-[var(--text-muted)]">
            Pencere verisi bekleniyor.
          </div>
        )}
      </section>

      <section id="canli" className="grid scroll-mt-28 gap-6 xl:grid-cols-[minmax(0,0.9fr)_minmax(0,1.1fr)]">
        <CommunityPulse />
        <LiveFeed />
      </section>

      <section>
        <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
          <div>
            <p className="eyebrow">Rota kartları</p>
            <h2 className="mt-2 text-2xl font-bold tracking-[-0.05em] text-[var(--text-primary)]">Bugün öne çıkan üç rota</h2>
          </div>
        </div>

        {decision?.regions ? (
          <div className="grid grid-cols-1 gap-4 xl:grid-cols-3">
            {decision.regions.slice(0, 3).map((region) => (
              <RegionCard key={region.regionId} region={region} />
            ))}
          </div>
        ) : (
          <InlineError
            title="Bölge önerileri hazır değil"
            message={getErrorMessage(decisionError, "Bölgesel taktikler şu anda oluşturulamıyor.")}
            actionLabel="Kararı yenile"
            onAction={() => {
              void retryDecision();
            }}
          />
        )}
      </section>

      <Outlook />

      <section id="harita" className="scroll-mt-28">
        <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
          <div>
            <p className="eyebrow">Harita</p>
            <h2 className="mt-2 text-2xl font-bold tracking-[-0.05em] text-[var(--text-primary)]">Meralar</h2>
          </div>
        </div>

        {spots ? (
          <SpotMap spots={spots} scores={scores} />
        ) : (
          <InlineError
            title="Harita verisi açılamadı"
            message={getErrorMessage(spotsError, "Mera listesi yüklenemedi.")}
            actionLabel="Haritayı yenile"
            onAction={() => {
              void retrySpots();
              void retryScores();
            }}
          />
        )}

        {scoresError && (
          <p className="mt-3 text-sm text-[var(--text-muted)]">
            Skor katmanı gecikti; harita meraları göstermeye devam ediyor.
          </p>
        )}
      </section>
    </div>
  );
}

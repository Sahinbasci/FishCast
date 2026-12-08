"use client";

import { useMemo, useState } from "react";
import useSWR from "swr";
import SpotCard from "@/components/spot/SpotCard";
import InlineError from "@/components/ui/InlineError";
import { SearchIcon } from "@/components/ui/icons";
import { SkeletonCards } from "@/components/ui/Skeleton";
import { inputClass, pillClass } from "@/components/ui/styles";
import { useAuth } from "@/contexts/AuthContext";
import { useScoresToday, useSpots } from "@/hooks/useSpots";
import { getErrorMessage, getFavorites } from "@/lib/api";
import { REGION_NAMES_TR } from "@/lib/constants";

type SortKey = "score" | "name";
const REGION_FILTERS = [["all", "Tümü"], ...Object.entries(REGION_NAMES_TR)] as const;

function chipClass(active: boolean) {
  return `nav-tab whitespace-nowrap ${active ? "nav-tab-active" : "nav-tab-inactive border-white/10"}`;
}

/** Meralar: 16 meranın bugünkü skorlarıyla aranabilir, filtrelenebilir listesi. */
export default function SpotsPage() {
  const { token } = useAuth();
  const { spots, error, retry } = useSpots();
  const { scores } = useScoresToday();
  const { data: favorites } = useSWR(token ? ["favorites", token] : null, () => getFavorites(token!), {
    revalidateOnFocus: false,
  });

  const [query, setQuery] = useState("");
  const [region, setRegion] = useState<string>("all");
  const [onlyFavorites, setOnlyFavorites] = useState(false);
  const [sort, setSort] = useState<SortKey>("score");

  const visible = useMemo(() => {
    const scoreOf = new Map(scores?.map((entry) => [entry.spotId, entry]));
    const favoriteIds = new Set(favorites?.map((favorite) => favorite.spotId));
    const needle = query.trim().toLocaleLowerCase("tr-TR");
    const filtered = (spots ?? []).filter(
      (spot) =>
        (region === "all" || spot.regionId === region) &&
        (!onlyFavorites || favoriteIds.has(spot.id)) &&
        (!needle || spot.name.toLocaleLowerCase("tr-TR").includes(needle)),
    );
    filtered.sort((a, b) =>
      sort === "name"
        ? a.name.localeCompare(b.name, "tr-TR")
        : (scoreOf.get(b.id)?.overallScore ?? -1) - (scoreOf.get(a.id)?.overallScore ?? -1) || a.name.localeCompare(b.name, "tr-TR"),
    );
    return filtered.map((spot) => ({ spot, score: scoreOf.get(spot.id) }));
  }, [spots, scores, favorites, query, region, onlyFavorites, sort]);

  return (
    <div className="space-y-6">
      <section className="card p-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <p className="eyebrow">Meralar</p>
            <h1 className="mt-3 text-3xl font-bold tracking-[-0.05em] text-[var(--text-primary)]">Boğaz&apos;ın 16 kıyı merası</h1>
            <p className="mt-3 max-w-2xl text-sm leading-6 text-[var(--text-secondary)]">
              Skorlar bugünün hava, deniz ve solunar verisiyle meranın yapısına (derinlik, akıntı, zemin) göre hesaplanır. Bir meraya dokunarak tür kırılımını gör ve rapor bırak.
            </p>
          </div>
          <span className={pillClass} aria-live="polite">
            {visible.length} / {spots?.length ?? 16} mera
          </span>
        </div>

        <div className="mt-6 grid gap-3 lg:grid-cols-[minmax(0,320px)_1fr_auto]">
          <label className="relative block">
            <span className="sr-only">Mera ara</span>
            <SearchIcon className="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 text-[var(--text-dim)]" width={18} height={18} />
            <input
              type="search"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Mera ara (ör. Bebek)"
              className={`${inputClass} pl-10`}
            />
          </label>

          <div className="no-scrollbar flex items-center gap-2 overflow-x-auto" role="group" aria-label="Bölge filtresi">
            {REGION_FILTERS.map(([id, label]) => (
              <button key={id} type="button" aria-pressed={region === id} onClick={() => setRegion(id)} className={chipClass(region === id)}>
                {label}
              </button>
            ))}
            {token && (
              <button type="button" aria-pressed={onlyFavorites} onClick={() => setOnlyFavorites((value) => !value)} className={chipClass(onlyFavorites)}>
                ★ Favorilerim
              </button>
            )}
          </div>

          <label className="flex items-center gap-2 text-sm text-[var(--text-muted)]">
            Sırala
            <select value={sort} onChange={(event) => setSort(event.target.value as SortKey)} className={`${inputClass} w-auto py-2.5`}>
              <option value="score">Skora göre</option>
              <option value="name">Ada göre</option>
            </select>
          </label>
        </div>
      </section>

      {error && !spots ? (
        <InlineError
          title="Meralar yüklenemedi"
          message={getErrorMessage(error, "Mera listesi şu anda alınamıyor.")}
          actionLabel="Tekrar dene"
          onAction={() => void retry()}
        />
      ) : !spots ? (
        <div role="status" aria-label="Meralar yükleniyor" className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          <SkeletonCards count={6} className="h-48 rounded-[var(--radius-xl)]" />
        </div>
      ) : visible.length === 0 ? (
        <div className="card p-8 text-center text-sm leading-6 text-[var(--text-muted)]">
          {onlyFavorites ? "Henüz favori meran yok. Bir kartın sağ altındaki ☆ simgesine dokunarak ekleyebilirsin." : "Bu filtrelerle eşleşen mera yok."}
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {visible.map(({ spot, score }) => (
            <SpotCard key={spot.id} spot={spot} score={score} />
          ))}
        </div>
      )}
    </div>
  );
}

"use client";

import Link from "next/link";
import useSWR from "swr";
import { useAuth } from "@/contexts/AuthContext";
import { getFavorites } from "@/lib/api";
import { getScoreColor } from "@/lib/constants";
import type { SpotScoreSummary } from "@/lib/types";

/** Giriş yapmış kullanıcının favori meraları, bugünkü skorlarıyla (favori yoksa hiç görünmez). */
export default function FavoritesRow({ scores }: { scores?: SpotScoreSummary[] }) {
  const { token } = useAuth();
  const { data: favorites } = useSWR(token ? ["favorites", token] : null, () => getFavorites(token!), {
    revalidateOnFocus: false,
  });

  if (!favorites || favorites.length === 0) {
    return null;
  }

  const scoreOf = new Map(scores?.map((entry) => [entry.spotId, entry]));

  return (
    <section aria-labelledby="favorites-title" className="card p-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 id="favorites-title" className="eyebrow">
          ★ Favori meraların bugün
        </h2>
        <Link href="/hesap" className="text-xs font-semibold text-[var(--text-muted)] hover:text-[var(--text-primary)]">
          Düzenle
        </Link>
      </div>
      <ul className="no-scrollbar mt-4 flex gap-3 overflow-x-auto">
        {favorites.map((favorite) => {
          const entry = scoreOf.get(favorite.spotId);
          const isNoGo = entry?.noGo.isNoGo ?? false;
          return (
            <li key={favorite.spotId} className="shrink-0">
              <Link
                href={`/spot/${favorite.spotId}`}
                className="metric-cell flex min-w-[190px] items-center justify-between gap-4 transition-colors hover:border-white/20"
              >
                <span className="min-w-0">
                  <span className="block truncate text-base font-semibold text-[var(--text-primary)]">{favorite.spotName}</span>
                  <span className="block truncate text-xs text-[var(--text-muted)]">
                    {isNoGo ? "Bugün NO-GO" : entry?.topSpecies[0]?.speciesNameTR ?? "Skor bekleniyor"}
                  </span>
                </span>
                {entry && !isNoGo && (
                  <span className="text-2xl font-bold tracking-[-0.04em]" style={{ color: getScoreColor(entry.overallScore) }}>
                    {entry.overallScore}
                  </span>
                )}
              </Link>
            </li>
          );
        })}
      </ul>
    </section>
  );
}

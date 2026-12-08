"use client";

import Link from "next/link";
import useSWR from "swr";
import InlineError from "@/components/ui/InlineError";
import { useAuth } from "@/contexts/AuthContext";
import { getErrorMessage, getFavorites, removeFavorite } from "@/lib/api";
import { REGION_NAMES_TR } from "@/lib/constants";

/** Favori meralar listesi (yıldızlanan meralar). */
export default function FavoritesPanel({ token }: { token: string }) {
  const { handleAuthError } = useAuth();
  const { data, error, isLoading, mutate } = useSWR(["favorites", token], () => getFavorites(token), {
    revalidateOnFocus: false,
    onError: handleAuthError,
  });

  const remove = async (spotId: string) => {
    await mutate(
      async (current) => {
        await removeFavorite(token, spotId);
        return current?.filter((f) => f.spotId !== spotId);
      },
      { optimisticData: (current) => current?.filter((f) => f.spotId !== spotId) ?? [], rollbackOnError: true },
    );
  };

  return (
    <section className="card p-6">
      <p className="eyebrow">Favori meralar</p>
      <h2 className="mt-2 text-2xl font-bold tracking-[-0.04em] text-[var(--text-primary)]">Kaydettiklerin</h2>

      {error ? (
        <div className="mt-4">
          <InlineError
            title="Favoriler yüklenemedi"
            message={getErrorMessage(error)}
            actionLabel="Tekrar dene"
            onAction={() => void mutate()}
          />
        </div>
      ) : isLoading ? (
        <p className="mt-4 text-sm text-[var(--text-muted)]">Yükleniyor...</p>
      ) : !data || data.length === 0 ? (
        <p className="mt-4 text-sm leading-6 text-[var(--text-muted)]">
          Henüz favori meran yok. Bir mera sayfasında ☆ simgesine dokunarak ekleyebilirsin.
        </p>
      ) : (
        <ul className="mt-4 grid gap-2 sm:grid-cols-2">
          {data.map((favorite) => (
            <li key={favorite.spotId} className="metric-cell flex items-center justify-between gap-3">
              <Link href={`/spot/${favorite.spotId}`} className="min-w-0">
                <p className="truncate text-base font-semibold text-[var(--text-primary)]">{favorite.spotName}</p>
                <p className="text-xs text-[var(--text-muted)]">
                  {REGION_NAMES_TR[favorite.regionId] || favorite.regionId}
                </p>
              </Link>
              <button
                type="button"
                aria-label={`${favorite.spotName} favorilerden çıkar`}
                onClick={() => void remove(favorite.spotId)}
                className="rounded-full px-2 py-1 text-lg text-[var(--amber-primary)] transition-colors hover:bg-white/[0.05]"
              >
                ★
              </button>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

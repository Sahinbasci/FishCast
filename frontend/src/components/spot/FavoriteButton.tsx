"use client";

import Link from "next/link";
import useSWR from "swr";
import { useToast } from "@/components/ui/Toast";
import { useAuth } from "@/contexts/AuthContext";
import { addFavorite, getFavorites, removeFavorite } from "@/lib/api";

const buttonClass =
  "inline-flex items-center gap-2 rounded-full border border-white/10 px-3 py-2 text-sm font-semibold transition-colors hover:bg-white/[0.04] disabled:opacity-50";

interface FavoriteButtonProps {
  spotId: string;
  spotName: string;
  /** Yalnızca yıldız (liste kartları için) */
  compact?: boolean;
}

/** Merayı favorilere ekleyen/çıkaran yıldız (giriş yoksa girişe yönlendirir). */
export default function FavoriteButton({ spotId, spotName, compact = false }: FavoriteButtonProps) {
  const { token, handleAuthError } = useAuth();
  const toast = useToast();
  const { data, mutate, isLoading } = useSWR(token ? ["favorites", token] : null, () => getFavorites(token!), {
    revalidateOnFocus: false,
    onError: handleAuthError,
  });

  if (!token) {
    return (
      <Link
        href="/hesap"
        className={`${buttonClass} text-[var(--text-muted)]`}
        title="Favorilere eklemek için giriş yap"
        aria-label={`${spotName} merasını favorilemek için giriş yap`}
      >
        <span aria-hidden="true">☆</span>
        {!compact && "Favorile"}
      </Link>
    );
  }

  const isFavorite = Boolean(data?.some((f) => f.spotId === spotId));

  const toggle = () =>
    mutate(
      async (current) => {
        if (isFavorite) {
          await removeFavorite(token, spotId);
          return current?.filter((f) => f.spotId !== spotId);
        }
        const added = await addFavorite(token, spotId);
        return [added, ...(current ?? [])];
      },
      {
        optimisticData: (current) =>
          isFavorite
            ? (current ?? []).filter((f) => f.spotId !== spotId)
            : [{ spotId, spotName, regionId: "", createdAt: new Date().toISOString() }, ...(current ?? [])],
        rollbackOnError: true,
        revalidate: false,
      },
    )
      .then(() => toast.success(isFavorite ? `${spotName} favorilerden çıkarıldı.` : `${spotName} favorilere eklendi.`))
      .catch((error) => {
        if (!handleAuthError(error)) toast.error("Favori güncellenemedi. Lütfen tekrar deneyin.");
      });

  return (
    <button
      type="button"
      onClick={() => void toggle()}
      disabled={isLoading}
      aria-pressed={isFavorite}
      aria-label={compact ? `${spotName} — ${isFavorite ? "favorilerden çıkar" : "favorilere ekle"}` : undefined}
      className={`${buttonClass} ${isFavorite ? "text-[var(--amber-primary)]" : "text-[var(--text-secondary)]"}`}
    >
      <span aria-hidden="true">{isFavorite ? "★" : "☆"}</span>
      {!compact && (isFavorite ? "Favorilerde" : "Favorile")}
    </button>
  );
}

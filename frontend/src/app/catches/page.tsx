"use client";

import Link from "next/link";
import { useSWRConfig } from "swr";
import useSWRInfinite from "swr/infinite";
import CatchItem from "@/components/report/CatchItem";
import CatchStats from "@/components/report/CatchStats";
import { SkeletonCards } from "@/components/ui/Skeleton";
import InlineError from "@/components/ui/InlineError";
import { ghostButtonClass, pillClass } from "@/components/ui/styles";
import { useAuth } from "@/contexts/AuthContext";
import { getErrorMessage, getMyReports } from "@/lib/api";
import type { CatchReportType, UserReportsResponseType } from "@/lib/types";

const PAGE_SIZE = 20;

/** Av günlüğü: kişinin raporları (sayfalı), düzenleme ve silme. */
export default function CatchesPage() {
  const { user, guestProfile, identity, loading: authLoading, isGuest, handleAuthError } = useAuth();
  const identityKey = user ? `user:${user.id}` : guestProfile ? `guest:${guestProfile.id}` : null;

  const { data, error, size, setSize, isLoading, isValidating, mutate } = useSWRInfinite<UserReportsResponseType>(
    (index, previous: UserReportsResponseType | null) =>
      identityKey && (!previous || previous.reports.length === PAGE_SIZE) ? ["my-reports", identityKey, index] : null,
    (key: [string, string, number]) => getMyReports(identity, { limit: PAGE_SIZE, offset: key[2] * PAGE_SIZE }),
    { revalidateOnFocus: false, onError: handleAuthError },
  );

  const reports = data?.flatMap((page) => page.reports) ?? [];
  const total = data?.[0]?.totalCount ?? 0;
  const hasMore = reports.length < total;

  const { mutate: mutateGlobal } = useSWRConfig();
  const updatePages = async (transform: (reports: CatchReportType[]) => CatchReportType[], delta = 0) => {
    await mutate(
      (pages) => pages?.map((page) => ({ ...page, reports: transform(page.reports), totalCount: page.totalCount + delta })),
      { revalidate: false },
    );
    // Özet kartı ve topluluk istatistikleri de güncellensin
    void mutateGlobal((key) => Array.isArray(key) && (key[0] === "user-stats" || key[0] === "stats/community"));
  };

  if (authLoading) {
    return (
      <div className="flex min-h-[60vh] items-center justify-center">
        <div className="h-6 w-6 animate-spin rounded-full border-2 border-white/40 border-t-white" />
      </div>
    );
  }

  const identityLabel = user?.displayName || guestProfile?.name || "Misafir Balıkçı";

  return (
    <div className="space-y-6">
      <section className="card p-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <p className="eyebrow">Av Günlüğü</p>
            <h1 className="mt-3 text-3xl font-bold tracking-[-0.05em] text-[var(--text-primary)]">Kayıtlarım</h1>
            <p className="mt-3 text-sm leading-6 text-[var(--text-secondary)]">
              {identityLabel} için tutulan av raporları, en yenisi en üstte.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <span className={pillClass}>{isGuest ? "Misafir modu" : "Hesaplı mod"}</span>
            <span className={pillClass}>{total} rapor</span>
            {!user && (
              <Link href="/hesap" className="rounded-full px-3 py-2 text-xs font-semibold text-[var(--text-primary)]" style={{ background: "var(--gradient-ocean)" }}>
                Giriş yap
              </Link>
            )}
          </div>
        </div>
      </section>

      {identityKey && <CatchStats identity={identity} identityKey={identityKey} />}

      {error ? (
        <InlineError
          title="Raporlar yüklenemedi"
          message={getErrorMessage(error, "Lütfen tekrar deneyin.")}
          actionLabel="Tekrar dene"
          onAction={() => void mutate()}
        />
      ) : isLoading ? (
        <div role="status" aria-label="Kayıtlar yükleniyor" className="grid gap-3">
          <SkeletonCards count={3} className="h-32 rounded-[var(--radius-xl)]" />
        </div>
      ) : reports.length === 0 ? (
        <div className="card p-8 text-center">
          <p className="text-[var(--text-muted)]">Henüz bu kimlikle rapor bırakılmamış.</p>
          <Link href="/spots" className="mt-2 inline-block text-sm text-[var(--blue-light)] hover:text-[var(--blue-bright)]">
            Bir mera seç ve ilk raporunu bırak →
          </Link>
        </div>
      ) : (
        <div className="grid gap-3">
          {reports.map((entry, index) => (
            <CatchItem
              key={entry.id || `${entry.spotId}_${index}`}
              entry={entry}
              identity={identity}
              onAuthError={handleAuthError}
              onChanged={(updated) => void updatePages((list) => list.map((r) => (r.id === updated.id ? updated : r)))}
              onDeleted={(id) => void updatePages((list) => list.filter((r) => r.id !== id), -1)}
            />
          ))}
          {hasMore && (
            <button type="button" onClick={() => void setSize(size + 1)} disabled={isValidating} className={`${ghostButtonClass} mx-auto mt-2`}>
              {isValidating ? "Yükleniyor..." : `Daha fazla yükle (${total - reports.length} kaldı)`}
            </button>
          )}
        </div>
      )}
    </div>
  );
}

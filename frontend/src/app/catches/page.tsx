"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useAuth } from "@/contexts/AuthContext";
import { getErrorMessage, getMyReports } from "@/lib/api";
import { SPECIES_NAMES_TR, TECHNIQUE_NAMES_TR } from "@/lib/constants";
import type { CatchReportType } from "@/lib/types";

export default function CatchesPage() {
  const {
    user,
    guestProfile,
    loading: authLoading,
    signInWithGoogle,
    signOut,
    isConfigured,
    isGuest,
  } = useAuth();
  const [catches, setCatches] = useState<CatchReportType[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (authLoading) {
      return;
    }
    if (!user && !guestProfile) {
      return;
    }

    let cancelled = false;

    async function loadCatches() {
      setLoading(true);
      setError(null);

      try {
        const token = user ? await user.getIdToken() : null;
        const data = await getMyReports({
          token,
          guestId: user ? undefined : guestProfile?.id,
          guestName: user ? undefined : guestProfile?.name,
        });

        if (!cancelled) {
          setCatches(data.reports || []);
        }
      } catch (err) {
        if (!cancelled) {
          setError(getErrorMessage(err, "Raporlar yüklenemedi. Lütfen tekrar deneyin."));
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    void loadCatches();

    return () => {
      cancelled = true;
    };
  }, [authLoading, guestProfile, user]);

  if (authLoading) {
    return (
      <div className="flex min-h-[60vh] items-center justify-center">
        <div className="w-6 h-6 border-2 border-white/40 border-t-white rounded-full animate-spin" />
      </div>
    );
  }

  const identityLabel = user?.displayName || user?.email || guestProfile?.name || "Misafir Balıkçı";

  return (
    <div className="space-y-6">
      <section className="card p-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <p className="eyebrow">
              Av Günlüğü
            </p>
            <h1 className="mt-3 text-3xl font-bold tracking-[-0.05em] text-[var(--text-primary)]">Kayıtlarım</h1>
            <p className="mt-3 text-sm leading-6 text-[var(--text-secondary)]">
              {identityLabel} için tutulan en güncel av raporları burada listelenir.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <span className="rounded-full border border-white/10 px-3 py-1 font-[var(--font-mono)] text-[11px] uppercase tracking-[0.22em] text-[var(--text-muted)]">
              {isGuest ? "Misafir modu" : "Hesaplı mod"}
            </span>
            <span className="rounded-full border border-white/10 px-3 py-1 font-[var(--font-mono)] text-[11px] uppercase tracking-[0.22em] text-[var(--text-muted)]">
              {catches.length} rapor
            </span>
            {!user && isConfigured && (
              <button
                onClick={() => {
                  void signInWithGoogle();
                }}
                className="rounded-full px-3 py-2 text-xs font-semibold text-[var(--text-primary)]"
                style={{ background: "var(--gradient-ocean)" }}
              >
                Google ile Bağla
              </button>
            )}
            {user && (
              <button
                onClick={() => {
                  void signOut();
                }}
                className="rounded-full border border-white/10 px-3 py-2 text-xs font-semibold text-[var(--text-secondary)] transition-colors hover:bg-white/5"
              >
                Çıkış Yap
              </button>
            )}
          </div>
        </div>
      </section>

      {error && (
        <div className="card border border-[rgba(217,106,96,0.24)] p-4">
          <p className="text-sm text-[var(--red-light)]">{error}</p>
        </div>
      )}

      {loading ? (
        <div className="card p-8 text-center">
          <div className="mx-auto mb-3 h-6 w-6 animate-spin rounded-full border-2 border-white/40 border-t-white" />
          <p className="text-[var(--text-muted)] text-sm">Kayıtlar yükleniyor...</p>
        </div>
      ) : catches.length === 0 && !error ? (
        <div className="card p-8 text-center">
          <p className="text-[var(--text-muted)]">Henüz bu kimlikle rapor bırakılmamış.</p>
          <Link href="/" className="text-[var(--blue-light)] text-sm mt-2 inline-block hover:text-[var(--blue-bright)]">
            Ana sayfaya dön →
          </Link>
        </div>
      ) : (
        <div className="grid gap-3">
          {catches.map((entry, index) => (
            <article key={entry.id || `${entry.spotId}_${index}`} className="card p-5">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-lg font-semibold tracking-[-0.03em] text-[var(--text-primary)]">
                      {SPECIES_NAMES_TR[entry.species] || entry.species}
                    </span>
                    <span className="rounded-full border border-white/10 px-2.5 py-1 font-[var(--font-mono)] text-[11px] uppercase tracking-[0.18em] text-[var(--text-muted)]">
                      {entry.quantity} adet
                    </span>
                    <span className="rounded-full border border-white/10 px-2.5 py-1 font-[var(--font-mono)] text-[11px] uppercase tracking-[0.18em] text-[var(--text-muted)]">
                      {TECHNIQUE_NAMES_TR[entry.technique] || entry.technique}
                    </span>
                  </div>
                  <p className="mt-2 text-sm leading-6 text-[var(--text-secondary)]">
                    {(entry.spotNameTR || entry.spotId)} • Ortalama boy {entry.avgSize}
                  </p>
                </div>
                <span className="font-[var(--font-mono)] text-[11px] uppercase tracking-[0.16em] text-[var(--text-dim)]">
                  {new Date(entry.timestamp).toLocaleString("tr-TR")}
                </span>
              </div>

              {entry.notes && (
                <p className="mt-3 text-sm leading-6 text-[var(--text-secondary)]">{entry.notes}</p>
              )}
            </article>
          ))}
        </div>
      )}
    </div>
  );
}

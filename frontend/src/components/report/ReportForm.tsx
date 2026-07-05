"use client";

import { useEffect, useState } from "react";
import { getErrorMessage, submitReport, toReportPayload } from "@/lib/api";
import { SPECIES_NAMES_TR, TECHNIQUE_NAMES_TR } from "@/lib/constants";
import { useAuth } from "@/contexts/AuthContext";
import type { ReportRequestType } from "@/lib/types";

interface ReportFormProps {
  spotId: string;
  spotName: string;
}

export default function ReportForm({ spotId, spotName }: ReportFormProps) {
  const {
    user,
    guestProfile,
    signInWithGoogle,
    getIdToken,
    isConfigured,
    activateGuestMode,
    isGuest,
  } = useAuth();
  const [species, setSpecies] = useState<ReportRequestType["species"] | "">("");
  const [technique, setTechnique] = useState<ReportRequestType["technique"] | "">("");
  const [quantity, setQuantity] = useState(1);
  const [avgSize, setAvgSize] = useState("");
  const [notes, setNotes] = useState("");
  const [guestName, setGuestName] = useState(guestProfile?.name || "Misafir Balıkçı");
  const [submitted, setSubmitted] = useState(false);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (guestProfile?.name) {
      setGuestName(guestProfile.name);
    }
  }, [guestProfile?.name]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");

    if (!species || !technique || !avgSize) {
      setError("Tur, teknik ve ortalama boy bilgisi gerekli.");
      return;
    }

    setSubmitting(true);
    try {
      const token = await getIdToken();
      const activeGuest = !user
        ? activateGuestMode(guestName || guestProfile?.name || "Misafir Balıkçı")
        : guestProfile;

      if (user && !token) {
        setError("Oturum süresi dolmuş. Lütfen tekrar giriş yapın.");
        return;
      }

      await submitReport(
        toReportPayload({
          spotId,
          species,
          technique,
          quantity,
          avgSizeCm: avgSize,
          notes: notes || null,
          photoUrl: null,
          bait: null,
        }),
        {
          token,
          guestId: user ? undefined : activeGuest?.id,
          guestName: user ? undefined : activeGuest?.name,
        },
      );

      setSubmitted(true);
    } catch (err) {
      setError(getErrorMessage(err, "Rapor gönderilemedi. Lütfen tekrar deneyin."));
    } finally {
      setSubmitting(false);
    }
  };

  if (submitted) {
    return (
      <div className="card p-6 text-center">
        <div
          className="mx-auto mb-3 flex h-12 w-12 items-center justify-center rounded-full"
          style={{ background: "var(--gradient-success)" }}
        >
          <span className="text-xl">&#x2705;</span>
        </div>
        <p className="font-semibold text-[var(--green-primary)]">Rapor başarıyla gönderildi!</p>
        <button
          onClick={() => {
            setSubmitted(false);
            setSpecies("");
            setTechnique("");
            setQuantity(1);
            setAvgSize("");
            setNotes("");
          }}
          className="mt-3 text-sm text-[var(--blue-light)] underline underline-offset-4 transition-colors hover:text-[var(--blue-bright)]"
        >
          Yeni rapor gönder
        </button>
      </div>
    );
  }

  const inputClass =
    "w-full rounded-[var(--radius-md)] border border-white/10 bg-[var(--bg-input)] px-3.5 py-3 text-sm text-[var(--text-primary)] placeholder-[var(--text-dim)] outline-none transition-all focus:border-[var(--border-blue)] focus:bg-white/[0.02] focus:ring-1 focus:ring-[var(--teal-primary)]/20";

  return (
    <form onSubmit={handleSubmit} className="card space-y-4 p-5 lg:p-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="eyebrow">Av raporu</p>
          <h3 className="mt-3 text-2xl font-bold tracking-[-0.04em] text-[var(--text-primary)]">{spotName}</h3>
          <p className="mt-2 text-sm leading-6 text-[var(--text-secondary)]">
            Saha gözlemini paylaş, topluluk sinyali güncellensin.
          </p>
        </div>
        <span className="rounded-full border border-white/10 px-3 py-1 font-[var(--font-mono)] text-[11px] uppercase tracking-[0.22em] text-[var(--text-muted)]">
          {user ? "Hesaplı mod" : isGuest ? "Misafir modu" : "Topluluk verisi"}
        </span>
      </div>

      {!user && (
        <div className="rounded-[var(--radius-lg)] border border-white/10 bg-white/[0.03] p-4 space-y-3">
          <p className="text-sm leading-6 text-[var(--text-secondary)]">
            Firebase kurulmadan da rapor bırakabilirsin. Dilersen misafir olarak devam et, dilersen hesabını bağla.
          </p>
          <div className="grid gap-3 sm:grid-cols-[1fr_auto]">
            <input
              value={guestName}
              onChange={(e) => setGuestName(e.target.value)}
              placeholder="Görünecek adın"
              className={inputClass}
              maxLength={48}
            />
            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => activateGuestMode(guestName)}
                className="rounded-[var(--radius-md)] border border-white/10 px-3 py-2.5 text-sm font-semibold text-[var(--text-primary)] transition-colors hover:bg-white/5"
              >
                Misafir Olarak Kal
              </button>
              {isConfigured && (
                <button
                  type="button"
                  onClick={() => {
                    void signInWithGoogle();
                  }}
                  className="rounded-[var(--radius-md)] px-3 py-2.5 text-sm font-semibold text-[var(--text-primary)]"
                  style={{ background: "var(--gradient-ocean)" }}
                >
                  Google ile Bağla
                </button>
              )}
            </div>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
        <select value={species} onChange={(e) => setSpecies(e.target.value as ReportRequestType["species"] | "")} required className={inputClass}>
          <option value="">Tür seçin</option>
          {Object.entries(SPECIES_NAMES_TR).map(([id, name]) => (
            <option key={id} value={id}>{name}</option>
          ))}
        </select>

        <select value={technique} onChange={(e) => setTechnique(e.target.value as ReportRequestType["technique"] | "")} required className={inputClass}>
          <option value="">Teknik seçin</option>
          {Object.entries(TECHNIQUE_NAMES_TR).map(([id, name]) => (
            <option key={id} value={id}>{name}</option>
          ))}
        </select>

        <input type="number" min={1} max={100} value={quantity} onChange={(e) => setQuantity(Number(e.target.value))} placeholder="Adet" required className={inputClass} />
        <input type="number" min={1} max={100} value={avgSize} onChange={(e) => setAvgSize(e.target.value)} placeholder="Ort. boy (cm)" required className={inputClass} />
      </div>

      <textarea value={notes} onChange={(e) => setNotes(e.target.value)} maxLength={500} placeholder="Notlar (opsiyonel)" className={`${inputClass} resize-none`} rows={2} />

      {error && (
        <div className="rounded-[var(--radius-md)] border border-[rgba(217,106,96,0.22)] bg-[rgba(217,106,96,0.08)] p-3.5">
          <p className="text-sm text-[var(--red-light)]">{error}</p>
        </div>
      )}

      <button
        type="submit"
        disabled={submitting}
        className="w-full rounded-[var(--radius-md)] py-3 text-sm font-bold text-[var(--text-primary)] transition-all active:scale-[0.98] disabled:opacity-50"
        style={{ background: "var(--gradient-ocean)" }}
      >
        {submitting ? "Gönderiliyor..." : user ? "Raporu Gönder" : "Misafir Olarak Gönder"}
      </button>
    </form>
  );
}

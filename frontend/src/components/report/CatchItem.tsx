"use client";

import { useState } from "react";
import { useConfirm } from "@/components/ui/ConfirmDialog";
import FormMessage from "@/components/ui/FormMessage";
import { useToast } from "@/components/ui/Toast";
import { dangerButtonClass, ghostButtonClass, inputClass, primaryButtonClass, primaryButtonStyle } from "@/components/ui/styles";
import { deleteReport, getErrorMessage, updateReport, type IdentityHeaders } from "@/lib/api";
import { SPECIES_NAMES_TR, TECHNIQUE_NAMES_TR } from "@/lib/constants";
import type { CatchReportType } from "@/lib/types";

interface CatchItemProps {
  entry: CatchReportType;
  identity: IdentityHeaders;
  onChanged: (updated: CatchReportType) => void;
  onDeleted: (id: string) => void;
  onAuthError: (error: unknown) => boolean;
}

const tagClass =
  "rounded-full border border-white/10 px-2.5 py-1 font-[var(--font-mono)] text-[11px] uppercase tracking-[0.18em] text-[var(--text-muted)]";

/** Av günlüğündeki tek rapor: görüntüleme, düzenleme ve silme. */
export default function CatchItem({ entry, identity, onChanged, onDeleted, onAuthError }: CatchItemProps) {
  const [editing, setEditing] = useState(false);
  const [quantity, setQuantity] = useState(entry.quantity);
  const [sizeCm, setSizeCm] = useState(entry.avgSize.replace("cm", ""));
  const [notes, setNotes] = useState(entry.notes ?? "");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const confirm = useConfirm();
  const toast = useToast();

  const run = async (action: () => Promise<void>) => {
    setBusy(true);
    setError("");
    try {
      await action();
    } catch (err) {
      setError(onAuthError(err) ? "Oturumun kapandı, tekrar giriş yap." : getErrorMessage(err, "İşlem başarısız."));
    } finally {
      setBusy(false);
    }
  };

  const save = () =>
    run(async () => {
      const updated = await updateReport(
        entry.id!,
        { quantity, avgSize: `${sizeCm}cm`, notes: notes.trim() || null },
        identity,
      );
      onChanged({ ...entry, ...updated });
      setEditing(false);
      toast.success("Rapor güncellendi.");
    });

  const remove = async () => {
    const approved = await confirm({
      title: "Rapor silinsin mi?",
      message: "Bu av raporu kalıcı olarak silinecek ve topluluk özetinden çıkarılacak.",
      confirmLabel: "Raporu sil",
      danger: true,
    });
    if (!approved) return;
    await run(async () => {
      await deleteReport(entry.id!, identity);
      onDeleted(entry.id!);
      toast.success("Rapor silindi.");
    });
  };

  return (
    <article className="card p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-lg font-semibold tracking-[-0.03em] text-[var(--text-primary)]">
              {SPECIES_NAMES_TR[entry.species] || entry.species}
            </span>
            <span className={tagClass}>{entry.quantity} adet</span>
            <span className={tagClass}>{TECHNIQUE_NAMES_TR[entry.technique] || entry.technique}</span>
          </div>
          <p className="mt-2 text-sm leading-6 text-[var(--text-secondary)]">
            {entry.spotNameTR || entry.spotId} • Ortalama boy {entry.avgSize}
            {entry.updatedAt ? " • düzenlendi" : ""}
          </p>
        </div>
        <time dateTime={entry.timestamp} className="font-[var(--font-mono)] text-[11px] uppercase tracking-[0.16em] text-[var(--text-dim)]">
          {new Date(entry.timestamp).toLocaleString("tr-TR", { dateStyle: "medium", timeStyle: "short" })}
        </time>
      </div>

      {!editing && entry.notes && <p className="mt-3 text-sm leading-6 text-[var(--text-secondary)]">{entry.notes}</p>}

      {editing ? (
        <form
          className="mt-4 grid gap-3 sm:grid-cols-[120px_140px_1fr]"
          onSubmit={(e) => {
            e.preventDefault();
            void save();
          }}
        >
          <input type="number" min={1} max={100} value={quantity} onChange={(e) => setQuantity(Number(e.target.value))} aria-label="Adet" className={inputClass} />
          <input type="number" min={1} max={300} value={sizeCm} onChange={(e) => setSizeCm(e.target.value)} aria-label="Ortalama boy (cm)" className={inputClass} />
          <input value={notes} onChange={(e) => setNotes(e.target.value)} maxLength={500} placeholder="Not" aria-label="Not" className={inputClass} />
          <div className="flex gap-2 sm:col-span-3">
            <button type="submit" disabled={busy} className={primaryButtonClass} style={primaryButtonStyle}>
              Kaydet
            </button>
            <button type="button" onClick={() => setEditing(false)} className={ghostButtonClass}>
              Vazgeç
            </button>
          </div>
        </form>
      ) : (
        entry.id && (
          <div className="mt-4 flex gap-2">
            <button type="button" onClick={() => setEditing(true)} className={ghostButtonClass}>
              Düzenle
            </button>
            <button type="button" onClick={() => void remove()} disabled={busy} className={dangerButtonClass}>
              Sil
            </button>
          </div>
        )
      )}

      {error && (
        <div className="mt-3">
          <FormMessage kind="error">{error}</FormMessage>
        </div>
      )}
    </article>
  );
}

"use client";

import { useState } from "react";
import { useConfirm } from "@/components/ui/ConfirmDialog";
import FormMessage from "@/components/ui/FormMessage";
import { useToast } from "@/components/ui/Toast";
import { dangerButtonClass } from "@/components/ui/styles";
import { useAuth } from "@/contexts/AuthContext";
import { deleteMe, getErrorMessage } from "@/lib/api";

/** Hesabı kalıcı olarak silme. */
export default function DangerZone({ token }: { token: string }) {
  const { logout, handleAuthError } = useAuth();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const confirm = useConfirm();
  const toast = useToast();

  const handleDelete = async () => {
    const confirmed = await confirm({
      title: "Hesabın silinsin mi?",
      message: "Hesabın, favorilerin ve tüm av raporların kalıcı olarak silinecek. Bu işlem geri alınamaz.",
      confirmLabel: "Hesabımı sil",
      danger: true,
    });
    if (!confirmed) {
      return;
    }
    setBusy(true);
    setError("");
    try {
      await deleteMe(token);
      logout();
      toast.success("Hesabın ve tüm verilerin silindi.");
    } catch (err) {
      if (!handleAuthError(err)) {
        setError(getErrorMessage(err, "Hesap silinemedi."));
      }
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="card border border-[rgba(217,106,96,0.18)] p-6">
      <p className="eyebrow">Tehlikeli bölge</p>
      <div className="mt-3 flex flex-wrap items-center justify-between gap-4">
        <p className="max-w-xl text-sm leading-6 text-[var(--text-secondary)]">
          Hesabını silersen favorilerin ve bu hesapla gönderdiğin tüm raporlar kalıcı olarak silinir.
        </p>
        <button type="button" onClick={() => void handleDelete()} disabled={busy} className={dangerButtonClass}>
          {busy ? "Siliniyor..." : "Hesabımı sil"}
        </button>
      </div>
      {error && (
        <div className="mt-4">
          <FormMessage kind="error">{error}</FormMessage>
        </div>
      )}
    </section>
  );
}

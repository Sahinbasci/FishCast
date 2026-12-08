"use client";

import { useState } from "react";
import FormMessage from "@/components/ui/FormMessage";
import { ghostButtonClass, inputClass, primaryButtonClass, primaryButtonStyle } from "@/components/ui/styles";
import { useAuth } from "@/contexts/AuthContext";
import { getErrorMessage, updateMe } from "@/lib/api";
import type { UserType } from "@/lib/types";

interface ProfilePanelProps {
  user: UserType;
  token: string;
}

/** Profil bilgileri, görünen ad ve parola değişikliği. */
export default function ProfilePanel({ user, token }: ProfilePanelProps) {
  const { setUser, handleAuthError, logout } = useAuth();
  const [displayName, setDisplayName] = useState(user.displayName);
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [message, setMessage] = useState<{ kind: "error" | "success"; text: string } | null>(null);
  const [busy, setBusy] = useState(false);

  const save = async (patch: Parameters<typeof updateMe>[1], successText: string) => {
    setBusy(true);
    setMessage(null);
    try {
      const updated = await updateMe(token, patch);
      setUser(updated);
      setCurrentPassword("");
      setNewPassword("");
      setMessage({ kind: "success", text: successText });
    } catch (err) {
      if (!handleAuthError(err)) {
        setMessage({ kind: "error", text: getErrorMessage(err, "Güncellenemedi.") });
      }
    } finally {
      setBusy(false);
    }
  };

  const memberSince = new Date(user.createdAt).toLocaleDateString("tr-TR", {
    day: "numeric",
    month: "long",
    year: "numeric",
  });

  return (
    <section className="card p-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="flex items-center gap-4">
          <span className="flex h-14 w-14 items-center justify-center rounded-full border border-white/10 bg-white/[0.05] text-xl font-bold text-[var(--text-primary)]">
            {user.displayName[0]?.toUpperCase() ?? "?"}
          </span>
          <div>
            <p className="eyebrow">Profil</p>
            <h1 className="mt-2 text-2xl font-bold tracking-[-0.04em] text-[var(--text-primary)]">{user.displayName}</h1>
            <p className="mt-1 text-sm text-[var(--text-muted)]">
              {user.email} · {memberSince} tarihinden beri
            </p>
          </div>
        </div>
        <button type="button" onClick={logout} className={ghostButtonClass}>
          Çıkış yap
        </button>
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-2">
        <form
          className="space-y-3"
          onSubmit={(e) => {
            e.preventDefault();
            void save({ displayName }, "Görünen ad güncellendi.");
          }}
        >
          <p className="eyebrow">Görünen ad</p>
          <input
            value={displayName}
            onChange={(e) => setDisplayName(e.target.value)}
            minLength={2}
            maxLength={80}
            required
            className={inputClass}
          />
          <button
            type="submit"
            disabled={busy || displayName.trim() === user.displayName}
            className={primaryButtonClass}
            style={primaryButtonStyle}
          >
            Adı kaydet
          </button>
        </form>

        <form
          className="space-y-3"
          onSubmit={(e) => {
            e.preventDefault();
            void save({ currentPassword, newPassword }, "Parola değiştirildi.");
          }}
        >
          <p className="eyebrow">Parola değiştir</p>
          <input
            type="password"
            value={currentPassword}
            onChange={(e) => setCurrentPassword(e.target.value)}
            placeholder="Mevcut parola"
            autoComplete="current-password"
            required
            className={inputClass}
          />
          <input
            type="password"
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
            placeholder="Yeni parola (en az 8 karakter)"
            autoComplete="new-password"
            minLength={8}
            required
            className={inputClass}
          />
          <button type="submit" disabled={busy} className={ghostButtonClass}>
            Parolayı değiştir
          </button>
        </form>
      </div>

      {message && (
        <div className="mt-4">
          <FormMessage kind={message.kind}>{message.text}</FormMessage>
        </div>
      )}
    </section>
  );
}

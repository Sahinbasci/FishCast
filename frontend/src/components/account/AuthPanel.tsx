"use client";

import { useState } from "react";
import FormMessage from "@/components/ui/FormMessage";
import { useToast } from "@/components/ui/Toast";
import { inputClass, primaryButtonClass, primaryButtonStyle } from "@/components/ui/styles";
import { useAuth } from "@/contexts/AuthContext";
import { getErrorMessage } from "@/lib/api";

type Mode = "login" | "register";

/** Giriş yap / hesap oluştur formu. */
export default function AuthPanel() {
  const { login, register } = useAuth();
  const toast = useToast();
  const [mode, setMode] = useState<Mode>("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const isRegister = mode === "register";

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    setError("");
    if (isRegister && password.length < 8) {
      setError("Parola en az 8 karakter olmalı.");
      return;
    }
    setBusy(true);
    try {
      if (isRegister) {
        await register(email, password, displayName);
        toast.success("Hesabın oluşturuldu. Hoş geldin!");
      } else {
        await login(email, password);
        toast.success("Giriş yapıldı.");
      }
    } catch (err) {
      setError(getErrorMessage(err, "İşlem tamamlanamadı. Lütfen tekrar deneyin."));
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="card mx-auto max-w-xl p-6 lg:p-8">
      <p className="eyebrow">Hesap</p>
      <h1 className="mt-3 text-3xl font-bold tracking-[-0.05em] text-[var(--text-primary)]">
        {isRegister ? "Hesap oluştur" : "Giriş yap"}
      </h1>
      <p className="mt-3 text-sm leading-6 text-[var(--text-secondary)]">
        Hesapla raporların tüm cihazlarında seninle gelir; favori meralarını kaydedebilirsin.
        Giriş yapmadan da misafir olarak rapor bırakabilirsin.
      </p>

      <div role="tablist" className="mt-6 grid grid-cols-2 gap-1 rounded-full border border-white/8 bg-white/[0.03] p-1">
        {(["login", "register"] as const).map((tab) => (
          <button
            key={tab}
            type="button"
            role="tab"
            aria-selected={mode === tab}
            onClick={() => {
              setMode(tab);
              setError("");
            }}
            className={`nav-tab ${mode === tab ? "nav-tab-active" : "nav-tab-inactive"}`}
          >
            {tab === "login" ? "Giriş yap" : "Hesap oluştur"}
          </button>
        ))}
      </div>

      <form onSubmit={handleSubmit} className="mt-6 space-y-3">
        {isRegister && (
          <label className="block">
            <span className="eyebrow">Görünen ad</span>
            <input
              value={displayName}
              onChange={(e) => setDisplayName(e.target.value)}
              required
              minLength={2}
              maxLength={80}
              autoComplete="nickname"
              placeholder="Kıyı Avcısı"
              className={`${inputClass} mt-2`}
            />
          </label>
        )}
        <label className="block">
          <span className="eyebrow">E-posta</span>
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
            autoComplete="email"
            placeholder="ornek@eposta.com"
            className={`${inputClass} mt-2`}
          />
        </label>
        <label className="block">
          <span className="eyebrow">Parola</span>
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
            minLength={isRegister ? 8 : 1}
            autoComplete={isRegister ? "new-password" : "current-password"}
            placeholder={isRegister ? "En az 8 karakter" : "Parolan"}
            className={`${inputClass} mt-2`}
          />
        </label>

        {error && <FormMessage kind="error">{error}</FormMessage>}

        <button type="submit" disabled={busy} className={`${primaryButtonClass} w-full`} style={primaryButtonStyle}>
          {busy ? "Bekleyin..." : isRegister ? "Hesabı oluştur" : "Giriş yap"}
        </button>
      </form>
    </section>
  );
}

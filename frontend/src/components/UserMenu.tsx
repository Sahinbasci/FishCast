"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useAuth } from "@/contexts/AuthContext";

/** Sağ üstteki kimlik menüsü (masaüstü). */
export default function UserMenu() {
  const { user, guestProfile, loading, logout } = useAuth();
  const [open, setOpen] = useState(false);
  const rootRef = useRef<HTMLDivElement>(null);

  // Menü dışına tıklayınca ya da Esc'ye basınca kapan
  useEffect(() => {
    if (!open) return;
    const onPointer = (event: MouseEvent) => {
      if (!rootRef.current?.contains(event.target as Node)) setOpen(false);
    };
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") setOpen(false);
    };
    document.addEventListener("mousedown", onPointer);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onPointer);
      document.removeEventListener("keydown", onKey);
    };
  }, [open]);

  if (loading) {
    return <div className="h-11 w-11 animate-pulse rounded-full bg-white/10" />;
  }

  const displayName = user?.displayName || guestProfile?.name || "Misafir Balıkçı";
  const itemClass =
    "rounded-[var(--radius-md)] border border-white/8 px-3 py-2.5 text-sm font-semibold text-[var(--text-primary)] transition-colors hover:bg-white/[0.04]";

  return (
    <div className="relative" ref={rootRef}>
      <button
        type="button"
        aria-haspopup="menu"
        aria-expanded={open}
        aria-label="Kullanıcı menüsü"
        onClick={() => setOpen((value) => !value)}
        className="flex items-center gap-3 rounded-full border border-white/10 bg-white/[0.04] px-2.5 py-2 text-left transition-colors hover:bg-white/[0.07]"
      >
        <span className="flex h-9 w-9 items-center justify-center rounded-full border border-white/10 bg-white/[0.05] text-sm font-bold text-[var(--text-primary)]">
          {displayName[0]?.toUpperCase() ?? "M"}
        </span>
        <span className="max-w-[170px] truncate text-sm font-semibold text-[var(--text-primary)]">{displayName}</span>
      </button>

      {open && (
        <div
          role="menu"
          className="absolute right-0 top-14 z-50 w-72 rounded-[var(--radius-lg)] border border-white/10 bg-[var(--bg-panel-strong)] p-3 shadow-2xl"
        >
          <div className="rounded-[var(--radius-md)] border border-white/8 bg-white/[0.03] p-3">
            <p className="eyebrow">Kimlik</p>
            <p className="mt-3 text-sm font-semibold text-[var(--text-primary)]">{displayName}</p>
            <p className="mt-1 text-xs text-[var(--text-muted)]">
              {user ? user.email : "Misafir kimliği — raporların bu cihazda tutulur"}
            </p>
          </div>

          <div className="mt-3 grid gap-2" onClick={() => setOpen(false)}>
            <Link href="/hesap" role="menuitem" className={itemClass}>
              {user ? "Hesabım ve favorilerim" : "Giriş yap / Hesap oluştur"}
            </Link>
            <Link href="/catches" role="menuitem" className={itemClass}>
              Av günlüğüm
            </Link>
            {user && (
              <button
                type="button"
                role="menuitem"
                onClick={logout}
                className={`${itemClass} text-left text-[var(--red-light)]`}
              >
                Çıkış yap
              </button>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

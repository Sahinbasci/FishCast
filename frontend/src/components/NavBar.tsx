"use client";

import { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useAuth } from "@/contexts/AuthContext";

interface NavItem {
  href: string;
  label: string;
}

function isActive(pathname: string, href: string): boolean {
  if (href === "/") {
    return pathname === "/";
  }
  return pathname.startsWith(href);
}

export default function NavBar() {
  const {
    user,
    guestProfile,
    loading,
    signInWithGoogle,
    signOut,
    isConfigured,
    isGuest,
  } = useAuth();
  const [menuOpen, setMenuOpen] = useState(false);
  const pathname = usePathname();

  const navItems: NavItem[] = [
    { href: "/", label: "Karar Masası" },
    { href: "/spot/tarabya", label: "Mera Detayı" },
    { href: "/catches", label: "Av Günlüğü" },
  ];

  const displayName = user?.displayName || user?.email || guestProfile?.name || "Misafir Balıkçı";

  return (
    <header className="nav-glass sticky top-0 z-40">
      <div className="mx-auto max-w-[1440px] px-4 sm:px-6 lg:px-8">
        <div className="flex min-h-[78px] items-center gap-4">
          <Link href="/" className="flex min-w-0 items-center gap-3">
            <div
              className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl border border-white/10"
              style={{ background: "linear-gradient(135deg, rgba(86,122,142,0.85), rgba(67,108,99,0.92))" }}
            >
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2.1" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                <path d="M6.5 12C6.5 12 8 9 12 9C16 9 17.5 12 17.5 12" />
                <path d="M12 9V3" />
                <path d="M12 9C12 9 10 13 7 16" />
                <path d="M12 9C12 9 14 13 17 16" />
              </svg>
            </div>

            <div className="min-w-0">
              <p className="eyebrow truncate">İstanbul Kıyı Karar Hattı</p>
              <p className="truncate text-[1.95rem] font-extrabold tracking-[-0.04em] text-[var(--text-primary)] sm:text-[2.15rem]">
                FishCast
              </p>
            </div>
          </Link>

          <div className="ml-auto hidden items-center gap-2 lg:flex">
            <nav className="flex items-center gap-1 rounded-full border border-white/8 bg-white/[0.03] p-1">
              {navItems.map((item) => {
                const active = isActive(pathname, item.href);
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    className={`nav-tab ${active ? "nav-tab-active" : "nav-tab-inactive"}`}
                  >
                    {item.label}
                  </Link>
                );
              })}
            </nav>

            <span className="rounded-full border border-white/10 px-3 py-2 font-[var(--font-mono)] text-[11px] uppercase tracking-[0.22em] text-[var(--text-muted)]">
              {isGuest ? "Misafir Modu" : "Canlı Akış"}
            </span>

            {loading ? (
              <div className="h-11 w-11 animate-pulse rounded-full bg-white/10" />
            ) : (
              <div className="relative">
                <button
                  type="button"
                  aria-label="Kullanıcı menüsünü aç"
                  onClick={() => setMenuOpen((value) => !value)}
                  className="flex items-center gap-3 rounded-full border border-white/10 bg-white/[0.04] px-2.5 py-2 text-left transition-colors hover:bg-white/[0.07]"
                >
                  <span className="flex h-9 w-9 items-center justify-center rounded-full border border-white/10 bg-white/[0.05] text-sm font-bold text-[var(--text-primary)]">
                    {(displayName || "M")[0].toUpperCase()}
                  </span>
                  <span className="max-w-[170px] truncate text-sm font-semibold text-[var(--text-primary)]">
                    {displayName}
                  </span>
                </button>

                {menuOpen && (
                  <div className="absolute right-0 top-14 w-72 rounded-[var(--radius-lg)] border border-white/10 bg-[var(--bg-panel-strong)] p-3 shadow-2xl">
                    <div className="rounded-[var(--radius-md)] border border-white/8 bg-white/[0.03] p-3">
                      <p className="eyebrow">Kimlik</p>
                      <p className="mt-3 text-sm font-semibold text-[var(--text-primary)]">{displayName}</p>
                      <p className="mt-1 text-xs text-[var(--text-muted)]">
                        {user ? "Google hesabı bağlı" : "Misafir kimliği aktif"}
                      </p>
                    </div>

                    <div className="mt-3 grid gap-2">
                      <Link
                        href="/catches"
                        onClick={() => setMenuOpen(false)}
                        className="rounded-[var(--radius-md)] border border-white/8 px-3 py-2.5 text-sm font-semibold text-[var(--text-primary)] transition-colors hover:bg-white/[0.04]"
                      >
                        Av günlüğünü aç
                      </Link>
                      {!user && isConfigured && (
                        <button
                          type="button"
                          onClick={() => {
                            void signInWithGoogle();
                            setMenuOpen(false);
                          }}
                          className="rounded-[var(--radius-md)] px-3 py-2.5 text-left text-sm font-semibold text-[var(--text-primary)]"
                          style={{ background: "var(--gradient-ocean)" }}
                        >
                          Google ile bağlan
                        </button>
                      )}
                      {user && (
                        <button
                          type="button"
                          onClick={() => {
                            void signOut();
                            setMenuOpen(false);
                          }}
                          className="rounded-[var(--radius-md)] border border-white/8 px-3 py-2.5 text-left text-sm font-semibold text-[var(--red-light)] transition-colors hover:bg-white/[0.04]"
                        >
                          Çıkış yap
                        </button>
                      )}
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>

        <div className="flex items-center gap-2 overflow-x-auto pb-3 lg:hidden">
          {navItems.map((item) => {
            const active = isActive(pathname, item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`nav-tab whitespace-nowrap ${active ? "nav-tab-active" : "nav-tab-inactive"}`}
              >
                {item.label}
              </Link>
            );
          })}
          <span className="ml-auto whitespace-nowrap rounded-full border border-white/10 px-3 py-2 font-[var(--font-mono)] text-[11px] uppercase tracking-[0.22em] text-[var(--text-muted)]">
            {isGuest ? "Misafir" : "Canlı"}
          </span>
        </div>
      </div>
    </header>
  );
}

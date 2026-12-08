"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import UserMenu from "@/components/UserMenu";
import { useAuth } from "@/contexts/AuthContext";

interface NavItem {
  href: string;
  label: string;
}

const NAV_ITEMS: NavItem[] = [
  { href: "/", label: "Karar Masası" },
  { href: "/spot/tarabya", label: "Mera Detayı" },
  { href: "/catches", label: "Av Günlüğü" },
];

function isActive(pathname: string, href: string): boolean {
  if (href === "/") {
    return pathname === "/";
  }
  return pathname.startsWith(href.split("/").slice(0, 2).join("/"));
}

/** Üst gezinme çubuğu: masaüstünde sekmeler + kullanıcı menüsü, mobilde kaydırılabilir sekmeler. */
export default function NavBar() {
  const { user, guestProfile, isGuest } = useAuth();
  const pathname = usePathname();
  const initial = (user?.displayName || guestProfile?.name || "M")[0]?.toUpperCase();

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

          <Link
            href="/hesap"
            aria-label={user ? "Hesabım" : "Giriş yap"}
            className="ml-auto flex items-center gap-2 rounded-full border border-white/10 bg-white/[0.04] py-1.5 pl-1.5 pr-3 text-sm font-semibold text-[var(--text-primary)] lg:hidden"
          >
            <span className="flex h-8 w-8 items-center justify-center rounded-full border border-white/10 bg-white/[0.05] text-xs font-bold">
              {initial}
            </span>
            {user ? "Hesabım" : "Giriş"}
          </Link>

          <div className="ml-auto hidden items-center gap-2 lg:flex">
            <nav aria-label="Ana gezinme" className="flex items-center gap-1 rounded-full border border-white/8 bg-white/[0.03] p-1">
              {NAV_ITEMS.map((item) => (
                <Link
                  key={item.href}
                  href={item.href}
                  aria-current={isActive(pathname, item.href) ? "page" : undefined}
                  className={`nav-tab ${isActive(pathname, item.href) ? "nav-tab-active" : "nav-tab-inactive"}`}
                >
                  {item.label}
                </Link>
              ))}
            </nav>

            <Link
              href="/#canli"
              className="flex items-center gap-2 rounded-full border border-white/10 px-3 py-2 font-[var(--font-mono)] text-[11px] uppercase tracking-[0.22em] text-[var(--text-muted)] transition-colors hover:text-[var(--text-primary)]"
            >
              <span className="h-2 w-2 animate-pulse rounded-full bg-[var(--green-light)]" aria-hidden="true" />
              {isGuest ? "Misafir · Canlı" : "Canlı Akış"}
            </Link>

            <UserMenu />
          </div>
        </div>

        <nav aria-label="Mobil gezinme" className="flex items-center gap-2 overflow-x-auto pb-3 lg:hidden">
          {NAV_ITEMS.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              aria-current={isActive(pathname, item.href) ? "page" : undefined}
              className={`nav-tab whitespace-nowrap ${isActive(pathname, item.href) ? "nav-tab-active" : "nav-tab-inactive"}`}
            >
              {item.label}
            </Link>
          ))}
        </nav>
      </div>
    </header>
  );
}

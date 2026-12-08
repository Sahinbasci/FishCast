"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { CompassIcon, NotebookIcon, PinIcon, UserIcon } from "@/components/ui/icons";
import { useAuth } from "@/contexts/AuthContext";

const ITEMS = [
  { href: "/", label: "Karar", match: (path: string) => path === "/", Icon: CompassIcon },
  { href: "/spots", label: "Meralar", match: (path: string) => path.startsWith("/spot"), Icon: PinIcon },
  { href: "/catches", label: "Günlük", match: (path: string) => path.startsWith("/catches"), Icon: NotebookIcon },
  { href: "/hesap", label: "Hesap", match: (path: string) => path.startsWith("/hesap"), Icon: UserIcon },
];

/** Mobilde başparmak erişimindeki alt gezinme çubuğu (lg ve üstünde gizli). */
export default function BottomNav() {
  const pathname = usePathname();
  const { user } = useAuth();

  return (
    <nav aria-label="Alt gezinme" className="bottom-nav fixed inset-x-0 bottom-0 z-40 lg:hidden">
      <ul className="mx-auto grid max-w-lg grid-cols-4">
        {ITEMS.map(({ href, label, match, Icon }) => {
          const active = match(pathname);
          return (
            <li key={href}>
              <Link
                href={href}
                aria-current={active ? "page" : undefined}
                className={`flex min-h-[60px] flex-col items-center justify-center gap-1 text-[11px] font-semibold transition-colors ${active ? "text-[var(--teal-primary)]" : "text-[var(--text-muted)] hover:text-[var(--text-primary)]"}`}
              >
                <Icon />
                {href === "/hesap" && !user ? "Giriş" : label}
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}

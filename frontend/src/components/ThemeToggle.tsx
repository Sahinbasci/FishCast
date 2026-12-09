"use client";

import { useEffect, useSyncExternalStore } from "react";
import {
  THEME_STORAGE_KEY,
  applyTheme,
  otherTheme,
  readDocumentTheme,
  resolveTheme,
  setTheme,
  type Theme,
} from "@/lib/theme";

/** <html data-theme> değişince (bu sekmede ya da başka sekmede) yeniden çizilir. */
function subscribe(onChange: () => void): () => void {
  const observer = new MutationObserver(onChange);
  observer.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });

  // Başka sekmede seçim değişirse bu sekme de uyar
  const onStorage = (event: StorageEvent) => {
    if (event.key === THEME_STORAGE_KEY) {
      applyTheme(resolveTheme(event.newValue, window.matchMedia("(prefers-color-scheme: light)").matches));
    }
  };
  window.addEventListener("storage", onStorage);
  return () => {
    observer.disconnect();
    window.removeEventListener("storage", onStorage);
  };
}

const getServerSnapshot = (): Theme | null => null;

function SunIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <circle cx="12" cy="12" r="4" />
      <path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41" />
    </svg>
  );
}

function MoonIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M21 12.79A9 9 0 1 1 11.21 3a7 7 0 0 0 9.79 9.79z" />
    </svg>
  );
}

/** Üst çubuktaki koyu / aydınlık tema anahtarı. */
export default function ThemeToggle({ className = "" }: { className?: string }) {
  const theme = useSyncExternalStore<Theme | null>(subscribe, readDocumentTheme, getServerSnapshot);

  // Next'in ürettiği <meta name="theme-color"> ilk betikten sonra eklenir; rengi burada eşitlenir
  useEffect(() => {
    if (theme) {
      applyTheme(theme);
    }
  }, [theme]);

  const next = theme ? otherTheme(theme) : null;
  const label = next === "light" ? "Aydınlık temaya geç" : next === "dark" ? "Koyu temaya geç" : "Tema";

  return (
    <button
      type="button"
      onClick={() => theme && setTheme(otherTheme(theme))}
      aria-label={label}
      title={label}
      className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-full border border-ink/10 bg-ink/[0.04] text-[var(--text-secondary)] transition-colors hover:bg-ink/[0.08] hover:text-[var(--text-primary)] ${className}`}
    >
      {/* Sunucuda tema bilinmez: hidrasyon tamamlanana kadar boş, aynı boyutta düğme */}
      {theme === "dark" ? <SunIcon /> : theme === "light" ? <MoonIcon /> : <span className="h-[18px] w-[18px]" />}
    </button>
  );
}

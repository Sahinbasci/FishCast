/**
 * Koyu / aydınlık tema.
 *
 * Tema `<html data-theme="dark|light">` ile seçilir; bütün renkler globals.css'teki
 * değişkenlerden okunur. Kullanıcının seçimi localStorage'da saklanır; hiç seçim
 * yapılmadıysa işletim sisteminin tercihi (prefers-color-scheme) geçerlidir.
 */

export type Theme = "dark" | "light";

export const THEME_STORAGE_KEY = "fishcast-theme";

/** Tarayıcı çubuğunun (mobil adres çubuğu, PWA) rengi */
export const THEME_COLORS: Record<Theme, string> = {
  dark: "#04070f",
  light: "#eef3f8",
};

export function isTheme(value: unknown): value is Theme {
  return value === "dark" || value === "light";
}

/** Kayıtlı seçim varsa o; yoksa sistem tercihi. */
export function resolveTheme(saved: string | null | undefined, prefersLight: boolean): Theme {
  if (isTheme(saved)) {
    return saved;
  }
  return prefersLight ? "light" : "dark";
}

export function otherTheme(theme: Theme): Theme {
  return theme === "dark" ? "light" : "dark";
}

/** Sayfadaki geçerli tema (sunucuda ya da öznitelik yoksa koyu). */
export function readDocumentTheme(): Theme {
  if (typeof document === "undefined") {
    return "dark";
  }
  const value = document.documentElement.dataset.theme;
  return isTheme(value) ? value : "dark";
}

/** Temayı belgeye uygular: <html data-theme> ve tarayıcı çubuğu rengi. */
export function applyTheme(theme: Theme, root: HTMLElement = document.documentElement): void {
  root.dataset.theme = theme;
  root.style.colorScheme = theme;
  const meta = root.ownerDocument.querySelector('meta[name="theme-color"]');
  meta?.setAttribute("content", THEME_COLORS[theme]);
}

/** Seçimi kaydeder ve uygular; renkler kısa bir geçişle değişir. */
export function setTheme(theme: Theme): void {
  try {
    window.localStorage.setItem(THEME_STORAGE_KEY, theme);
  } catch {
    // Gizli sekme / depolama kapalı: seçim yalnızca bu sayfa için geçerli olur
  }
  const root = document.documentElement;
  root.classList.add("theme-transition");
  applyTheme(theme, root);
  window.setTimeout(() => root.classList.remove("theme-transition"), 250);
}

/**
 * İlk boyamadan önce <head> içinde çalışan betik: kullanıcı sayfayı yanlış temada
 * bir an bile görmesin. React yüklenmeden çalıştığı için bağımsız ve küçük tutulur;
 * mantığı `resolveTheme` ile aynıdır (testte karşılaştırılır).
 */
export const THEME_INIT_SCRIPT = `(function(){try{var k=${JSON.stringify(THEME_STORAGE_KEY)};var s=null;try{s=localStorage.getItem(k)}catch(e){}var t=(s==="dark"||s==="light")?s:(window.matchMedia&&window.matchMedia("(prefers-color-scheme: light)").matches?"light":"dark");var r=document.documentElement;r.dataset.theme=t;r.style.colorScheme=t;}catch(e){}})();`;

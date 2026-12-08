/**
 * Oturum (JWT) saklama — tarayıcı localStorage.
 *
 * Token, süresiyle birlikte saklanır; süresi dolmuş token hiç okunmaz.
 * Not: API ayrı bir alan adında (fishcast-api.vercel.app) çalıştığı için
 * httpOnly çerez yerine Bearer token kullanılır.
 */

export interface StoredSession {
  token: string;
  expiresAt: number;
}

const STORAGE_KEY = "fishcast_session";
/** Süre dolmadan bu kadar önce oturumu geçersiz say (saat kayması payı). */
const EXPIRY_SKEW_MS = 60_000;

function storage(): Storage | null {
  try {
    return typeof window === "undefined" ? null : window.localStorage;
  } catch {
    return null;
  }
}

/** Geçerli oturumu döner; yoksa, bozuksa ya da süresi dolmuşsa null (ve temizler). */
export function readSession(now: number = Date.now()): StoredSession | null {
  const store = storage();
  const raw = store?.getItem(STORAGE_KEY);
  if (!raw) {
    return null;
  }
  try {
    const parsed = JSON.parse(raw) as Partial<StoredSession>;
    if (typeof parsed.token !== "string" || typeof parsed.expiresAt !== "number") {
      throw new Error("invalid session");
    }
    if (parsed.expiresAt - EXPIRY_SKEW_MS <= now) {
      store?.removeItem(STORAGE_KEY);
      return null;
    }
    return { token: parsed.token, expiresAt: parsed.expiresAt };
  } catch {
    store?.removeItem(STORAGE_KEY);
    return null;
  }
}

/** API'nin döndürdüğü token'ı `expires_in` (saniye) ile birlikte saklar. */
export function saveSession(token: string, expiresInSeconds: number, now: number = Date.now()): StoredSession {
  const session = { token, expiresAt: now + expiresInSeconds * 1000 };
  storage()?.setItem(STORAGE_KEY, JSON.stringify(session));
  return session;
}

export function clearSession(): void {
  storage()?.removeItem(STORAGE_KEY);
}

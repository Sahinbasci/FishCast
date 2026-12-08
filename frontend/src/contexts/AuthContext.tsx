"use client";

/**
 * Kimlik durumu: FishCast API'nin JWT oturumu + misafir modu.
 *
 * - Giriş: POST /auth/token → token localStorage'da (süresiyle) saklanır.
 * - Açılışta token varsa GET /users/me ile doğrulanır; geçersizse oturum kapanır.
 * - Giriş yapılmamışsa rapor gönderimi misafir kimliğiyle (X-Guest-Id) yapılır.
 */

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import {
  getMe,
  isUnauthorized,
  login as apiLogin,
  registerAccount,
  type IdentityHeaders,
} from "@/lib/api";
import { clearGuestProfile, ensureGuestProfile, readGuestProfile, type GuestProfile } from "@/lib/guest";
import { clearSession, readSession, saveSession } from "@/lib/session";
import type { UserType } from "@/lib/types";

interface AuthState {
  user: UserType | null;
  token: string | null;
  loading: boolean;
  guestProfile: GuestProfile | null;
  isGuest: boolean;
  /** API çağrılarına eklenecek kimlik başlıkları (kullanıcı > misafir). */
  identity: IdentityHeaders;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, displayName: string) => Promise<void>;
  logout: () => void;
  setUser: (user: UserType) => void;
  /** Hata 401 ise oturumu kapatır ve true döner (çağıran kendi mesajını gösterebilir). */
  handleAuthError: (error: unknown) => boolean;
  activateGuestMode: (name?: string) => GuestProfile;
  clearGuestMode: () => void;
}

const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<UserType | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [guestProfile, setGuestProfile] = useState<GuestProfile | null>(null);

  const logout = useCallback(() => {
    clearSession();
    setToken(null);
    setUser(null);
  }, []);

  // Açılış: misafir profili + kayıtlı oturumun doğrulanması (yalnızca tarayıcıda)
  useEffect(() => {
    let cancelled = false;
    const session = readSession();
    const guest = readGuestProfile() ?? ensureGuestProfile();

    async function restore() {
      if (!session) {
        return;
      }
      try {
        const me = await getMe(session.token);
        if (!cancelled) {
          setToken(session.token);
          setUser(me);
        }
      } catch (error) {
        if (isUnauthorized(error)) {
          clearSession();
        }
      }
    }

    void restore().finally(() => {
      if (!cancelled) {
        setGuestProfile(guest);
        setLoading(false);
      }
    });
    return () => {
      cancelled = true;
    };
  }, []);

  const login = useCallback(async (email: string, password: string) => {
    const result = await apiLogin(email, password);
    const me = await getMe(result.access_token);
    saveSession(result.access_token, result.expires_in);
    setToken(result.access_token);
    setUser(me);
  }, []);

  const register = useCallback(
    async (email: string, password: string, displayName: string) => {
      await registerAccount({ email, password, displayName });
      await login(email, password);
    },
    [login],
  );

  const handleAuthError = useCallback(
    (error: unknown) => {
      if (token && isUnauthorized(error)) {
        logout();
        return true;
      }
      return false;
    },
    [logout, token],
  );

  const activateGuestMode = useCallback((name?: string) => {
    const profile = ensureGuestProfile(name);
    setGuestProfile(profile);
    return profile;
  }, []);

  const clearGuestMode = useCallback(() => {
    clearGuestProfile();
    setGuestProfile(null);
  }, []);

  const value = useMemo<AuthState>(() => {
    const identity: IdentityHeaders = token
      ? { token }
      : { guestId: guestProfile?.id, guestName: guestProfile?.name };
    return {
      user,
      token,
      loading,
      guestProfile,
      isGuest: !user && Boolean(guestProfile),
      identity,
      login,
      register,
      logout,
      setUser,
      handleAuthError,
      activateGuestMode,
      clearGuestMode,
    };
  }, [user, token, loading, guestProfile, login, register, logout, handleAuthError, activateGuestMode, clearGuestMode]);

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthState {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth, AuthProvider içinde kullanılmalı.");
  }
  return context;
}

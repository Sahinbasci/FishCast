"use client";

import {
  createContext,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";
import {
  onAuthStateChanged,
  signInWithPopup,
  signOut as firebaseSignOut,
  GoogleAuthProvider,
  type User,
} from "firebase/auth";
import { auth, isFirebaseConfigured } from "@/lib/firebase";
import {
  clearGuestProfile,
  ensureGuestProfile,
  readGuestProfile,
  type GuestProfile,
} from "@/lib/guest";

interface AuthState {
  user: User | null;
  guestProfile: GuestProfile | null;
  loading: boolean;
  signInWithGoogle: () => Promise<void>;
  signOut: () => Promise<void>;
  getIdToken: () => Promise<string | null>;
  activateGuestMode: (name?: string) => GuestProfile | null;
  clearGuestMode: () => void;
  isGuest: boolean;
  isConfigured: boolean;
}

const AuthContext = createContext<AuthState>({
  user: null,
  guestProfile: null,
  loading: true,
  signInWithGoogle: async () => {},
  signOut: async () => {},
  getIdToken: async () => null,
  activateGuestMode: () => null,
  clearGuestMode: () => {},
  isGuest: false,
  isConfigured: false,
});

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(Boolean(auth));
  const [guestProfile, setGuestProfile] = useState<GuestProfile | null>(null);

  useEffect(() => {
    const nextProfile = readGuestProfile() ?? ensureGuestProfile();
    const timerId = window.setTimeout(() => {
      setGuestProfile(nextProfile);
    }, 0);

    return () => {
      window.clearTimeout(timerId);
    };
  }, []);

  useEffect(() => {
    if (!auth) {
      return;
    }
    const unsubscribe = onAuthStateChanged(auth, (u) => {
      setUser(u);
      setLoading(false);
    });
    return unsubscribe;
  }, []);

  const signInWithGoogle = async () => {
    if (!auth) return;
    const provider = new GoogleAuthProvider();
    await signInWithPopup(auth, provider);
  };

  const signOut = async () => {
    if (!auth) return;
    await firebaseSignOut(auth);
  };

  const getIdToken = async (): Promise<string | null> => {
    if (!user) return null;
    return user.getIdToken();
  };

  const activateGuestMode = (name?: string) => {
    const profile = ensureGuestProfile(name);
    setGuestProfile(profile);
    return profile;
  };

  const clearGuestMode = () => {
    clearGuestProfile();
    setGuestProfile(null);
  };

  const isGuest = !user && Boolean(guestProfile);

  return (
    <AuthContext.Provider
      value={{
        user,
        guestProfile,
        loading,
        signInWithGoogle,
        signOut,
        getIdToken,
        activateGuestMode,
        clearGuestMode,
        isGuest,
        isConfigured: isFirebaseConfigured,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}

export interface GuestProfile {
  id: string;
  name: string;
  createdAt: string;
}

const STORAGE_KEY = "fishcast_guest_profile";

function createGuestId() {
  if (typeof crypto !== "undefined" && "randomUUID" in crypto) {
    return `guest_${crypto.randomUUID()}`;
  }

  return `guest_${Math.random().toString(36).slice(2, 10)}`;
}

function sanitizeName(name?: string | null) {
  const value = (name || "Misafir Balıkçı").trim();
  return value.slice(0, 48) || "Misafir Balıkçı";
}

export function readGuestProfile(): GuestProfile | null {
  if (typeof window === "undefined") {
    return null;
  }

  const raw = window.localStorage.getItem(STORAGE_KEY);
  if (!raw) {
    return null;
  }

  try {
    const parsed = JSON.parse(raw) as GuestProfile;
    if (!parsed?.id || !parsed?.name) {
      return null;
    }
    return {
      id: parsed.id,
      name: sanitizeName(parsed.name),
      createdAt: parsed.createdAt || new Date().toISOString(),
    };
  } catch {
    return null;
  }
}

export function persistGuestProfile(profile: GuestProfile) {
  if (typeof window === "undefined") {
    return profile;
  }

  window.localStorage.setItem(STORAGE_KEY, JSON.stringify(profile));
  return profile;
}

export function ensureGuestProfile(name?: string | null) {
  const existing = readGuestProfile();
  if (existing) {
    if (name && existing.name !== sanitizeName(name)) {
      return persistGuestProfile({ ...existing, name: sanitizeName(name) });
    }
    return existing;
  }

  return persistGuestProfile({
    id: createGuestId(),
    name: sanitizeName(name),
    createdAt: new Date().toISOString(),
  });
}

export function clearGuestProfile() {
  if (typeof window === "undefined") {
    return;
  }

  window.localStorage.removeItem(STORAGE_KEY);
}

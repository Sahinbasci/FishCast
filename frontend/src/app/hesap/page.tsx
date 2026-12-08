"use client";

import AuthPanel from "@/components/account/AuthPanel";
import DangerZone from "@/components/account/DangerZone";
import FavoritesPanel from "@/components/account/FavoritesPanel";
import ProfilePanel from "@/components/account/ProfilePanel";
import { useAuth } from "@/contexts/AuthContext";

/** Hesap sayfası: giriş/kayıt ya da profil + favoriler + hesap silme. */
export default function AccountPage() {
  const { user, token, loading } = useAuth();

  if (loading) {
    return (
      <div className="flex min-h-[50vh] items-center justify-center">
        <div className="h-6 w-6 animate-spin rounded-full border-2 border-white/40 border-t-white" />
      </div>
    );
  }

  if (!user || !token) {
    return <AuthPanel />;
  }

  return (
    <div className="space-y-6">
      <ProfilePanel key={user.id} user={user} token={token} />
      <FavoritesPanel token={token} />
      <DangerZone token={token} />
    </div>
  );
}

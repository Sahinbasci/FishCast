"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { getErrorMessage, getSpot } from "@/lib/api";
import type { SpotType } from "@/lib/types";
import SpotDetail from "@/components/spot/SpotDetail";
import ReportForm from "@/components/report/ReportForm";
import FavoriteButton from "@/components/spot/FavoriteButton";
import SpotCommunity from "@/components/spot/SpotCommunity";
import { PageSkeleton } from "@/components/ui/Skeleton";
import InlineError from "@/components/ui/InlineError";

export default function SpotPage() {
  const params = useParams();
  const spotId = params.id as string;
  const [spot, setSpot] = useState<SpotType | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    async function loadSpot() {
      setLoading(true);
      setError(null);
      try {
        const data = await getSpot(spotId);
        if (!cancelled) {
          setSpot(data);
        }
      } catch (err) {
        if (!cancelled) {
          setSpot(null);
          setError(getErrorMessage(err, "Mera bulunamadı."));
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    void loadSpot();
    return () => {
      cancelled = true;
    };
  }, [spotId]);

  if (loading) {
    return <PageSkeleton />;
  }

  if (error || !spot) {
    return (
      <InlineError
        title="Mera sayfası açılamadı"
        message={error || "Mera bulunamadı."}
      />
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link href="/spots" className="inline-flex items-center gap-2 rounded-full border border-white/10 px-3 py-2 text-sm text-[var(--text-muted)] transition-colors hover:bg-white/[0.04] hover:text-[var(--blue-light)]">
          <span aria-hidden="true">&larr;</span>
          <span>Tüm meralar</span>
        </Link>
        <FavoriteButton spotId={spot.id} spotName={spot.name} />
      </div>
      <SpotDetail spot={spot} />
      <SpotCommunity spotId={spot.id} />
      <ReportForm spotId={spot.id} spotName={spot.name} />
    </div>
  );
}

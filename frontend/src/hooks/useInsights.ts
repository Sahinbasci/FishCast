"use client";

import useSWR from "swr";
import { getCommunityStats, getOutlook } from "@/lib/api";
import type { CommunityStatsType, OutlookResponseType } from "@/lib/types";

/** Önümüzdeki günlerin görünümü (10 dk'da bir yenilenir; sunucu 30 dk önbellekler). */
export function useOutlook(days = 3) {
  const { data, error, isLoading, mutate } = useSWR<OutlookResponseType>(
    ["decision/outlook", days],
    () => getOutlook(days),
    { refreshInterval: 600_000, revalidateOnFocus: false, errorRetryCount: 1 },
  );
  return { outlook: data, error, isLoading, retry: mutate };
}

/** Son 7 günün anonim topluluk özeti. */
export function useCommunityStats(days = 7) {
  const { data, error, isLoading, mutate } = useSWR<CommunityStatsType>(
    ["stats/community", days],
    () => getCommunityStats(days),
    { refreshInterval: 120_000, revalidateOnFocus: false, errorRetryCount: 1 },
  );
  return { stats: data, error, isLoading, refresh: mutate };
}

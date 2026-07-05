"use client";

import useSWR from "swr";
import { getScoresToday, getSpots } from "@/lib/api";
import type { SpotType, SpotScoreSummary } from "@/lib/types";

/** Spots fetch with SWR */
export function useSpots(initialSpots?: SpotType[] | null) {
  const { data, error, isLoading, mutate } = useSWR<SpotType[]>(
    "spots",
    getSpots,
    {
      fallbackData: initialSpots ?? undefined,
      revalidateOnFocus: false,
      shouldRetryOnError: true,
      errorRetryCount: 2,
    },
  );
  return { spots: data, error, isLoading, retry: mutate };
}

/** Scores today fetch with SWR (3 min polling) */
export function useScoresToday(initialScores?: SpotScoreSummary[] | null) {
  const { data, error, isLoading, mutate } = useSWR<SpotScoreSummary[]>(
    "scores/today",
    getScoresToday,
    {
      fallbackData: initialScores ?? undefined,
      refreshInterval: 180000,
      revalidateOnFocus: false,
      shouldRetryOnError: true,
      errorRetryCount: 2,
      keepPreviousData: true,
    },
  );
  return { scores: data, error, isLoading, retry: mutate };
}

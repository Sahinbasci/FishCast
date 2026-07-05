"use client";

import useSWR from "swr";
import { getDecision } from "@/lib/api";
import type { DecisionResponseType } from "@/lib/types";

/** Decision fetch with SWR (3 min polling) */
export function useDecision(initialDecision?: DecisionResponseType | null) {
  const { data, error, isLoading, mutate } = useSWR<DecisionResponseType>(
    "decision/today",
    getDecision,
    {
      fallbackData: initialDecision ?? undefined,
      refreshInterval: 180000,
      revalidateOnFocus: false,
      shouldRetryOnError: true,
      errorRetryCount: 2,
      keepPreviousData: true,
    },
  );
  return { decision: data, error, isLoading, retry: mutate };
}

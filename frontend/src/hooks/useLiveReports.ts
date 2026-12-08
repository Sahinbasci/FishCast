"use client";

import { useEffect, useState } from "react";
import { liveReportsUrl } from "@/lib/api";
import { LiveReportEventSchema } from "@/lib/schemas";
import type { LiveReportEventType } from "@/lib/types";

export type LiveStatus = "connecting" | "open" | "reconnecting" | "unsupported";

/** Yeni olayı listenin başına ekler; aynı raporu iki kez eklemez, en fazla `max` tutar. */
export function mergeLiveEvent(
  current: LiveReportEventType[],
  incoming: LiveReportEventType,
  max: number,
): LiveReportEventType[] {
  if (current.some((event) => event.id === incoming.id)) {
    return current;
  }
  return [incoming, ...current].slice(0, max);
}

/**
 * `GET /reports/live` (Server-Sent Events) aboneliği.
 * Tarayıcı bağlantı koparsa `Last-Event-ID` ile otomatik yeniden bağlanır.
 */
export function useLiveReports(max = 8) {
  const [events, setEvents] = useState<LiveReportEventType[]>([]);
  const [status, setStatus] = useState<LiveStatus>("connecting");

  useEffect(() => {
    if (typeof EventSource === "undefined") {
      const timer = window.setTimeout(() => setStatus("unsupported"), 0);
      return () => window.clearTimeout(timer);
    }

    const source = new EventSource(liveReportsUrl());
    source.addEventListener("ready", () => setStatus("open"));
    source.addEventListener("report", (message) => {
      try {
        const parsed = LiveReportEventSchema.safeParse(JSON.parse((message as MessageEvent<string>).data));
        if (parsed.success) {
          setEvents((current) => mergeLiveEvent(current, parsed.data, max));
        }
      } catch {
        // Bozuk olay: yok say
      }
    });
    source.onerror = () => setStatus("reconnecting");
    return () => source.close();
  }, [max]);

  return { events, status };
}

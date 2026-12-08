"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useSWRConfig } from "swr";
import { useLiveReports, type LiveStatus } from "@/hooks/useLiveReports";
import { SPECIES_NAMES_TR, TECHNIQUE_NAMES_TR } from "@/lib/constants";

const STATUS_LABEL: Record<LiveStatus, { text: string; color: string }> = {
  connecting: { text: "Bağlanıyor", color: "var(--amber-primary)" },
  open: { text: "Canlı", color: "var(--green-light)" },
  reconnecting: { text: "Yeniden bağlanıyor", color: "var(--amber-primary)" },
  unsupported: { text: "Tarayıcı desteklemiyor", color: "var(--text-dim)" },
};

/** "5 dk önce" biçiminde göreli zaman. */
export function timeAgo(iso: string, now: number): string {
  const minutes = Math.max(0, Math.round((now - new Date(iso).getTime()) / 60_000));
  if (minutes < 1) return "az önce";
  if (minutes < 60) return `${minutes} dk önce`;
  const hours = Math.round(minutes / 60);
  return hours < 24 ? `${hours} sa önce` : new Date(iso).toLocaleDateString("tr-TR");
}

/** Topluluktan gelen av raporlarının anlık akışı (SSE). */
export default function LiveFeed() {
  const { events, status } = useLiveReports(8);
  const [now, setNow] = useState(() => Date.now());

  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 30_000);
    return () => window.clearInterval(timer);
  }, []);

  // "/#canli" ile doğrudan açılışta, harita vb. yerleştikten sonra bölüme kaydır
  useEffect(() => {
    if (window.location.hash !== "#canli") return;
    const timer = window.setTimeout(() => {
      document.getElementById("canli")?.scrollIntoView({ behavior: "smooth", block: "start" });
    }, 300);
    return () => window.clearTimeout(timer);
  }, []);

  // Akışa yeni rapor düştüğünde haftalık topluluk özetini de tazele
  const { mutate } = useSWRConfig();
  const newestId = events[0]?.id;
  useEffect(() => {
    if (newestId) {
      void mutate((key) => Array.isArray(key) && key[0] === "stats/community");
    }
  }, [newestId, mutate]);

  const badge = STATUS_LABEL[status];

  return (
    <div className="card p-6">
      <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="eyebrow">Şu anda</p>
          <h2 className="mt-2 text-2xl font-bold tracking-[-0.05em] text-[var(--text-primary)]">Canlı akış</h2>
        </div>
        <span className="flex items-center gap-2 font-[var(--font-mono)] text-[11px] uppercase tracking-[0.22em]" style={{ color: badge.color }}>
          <span className={`h-2 w-2 rounded-full ${status === "open" ? "animate-pulse" : ""}`} style={{ background: badge.color }} aria-hidden="true" />
          {badge.text}
        </span>
      </div>

      {events.length === 0 ? (
        <p className="rounded-[var(--radius-lg)] border border-dashed border-white/10 p-6 text-center text-sm leading-6 text-[var(--text-muted)]">
          Son saatlerde rapor yok. Sahadaysan ilk sinyali sen ver —{" "}
          <Link href="/spots" className="text-[var(--blue-light)] hover:text-[var(--blue-bright)]">
            bir mera seç ve rapor bırak
          </Link>
          .
        </p>
      ) : (
        <ul className="grid gap-2" aria-live="polite">
          {events.map((event) => (
            <li key={event.id} className="metric-cell flex flex-wrap items-center justify-between gap-2">
              <div className="min-w-0">
                <p className="text-sm font-semibold text-[var(--text-primary)]">
                  {event.quantity} {SPECIES_NAMES_TR[event.species] || event.species}{" "}
                  <span className="font-normal text-[var(--text-secondary)]">· {event.avgSize}</span>
                </p>
                <p className="text-xs text-[var(--text-muted)]">
                  <Link href={`/spot/${event.spotId}`} className="hover:text-[var(--blue-light)]">
                    {event.spotNameTR}
                  </Link>{" "}
                  · {TECHNIQUE_NAMES_TR[event.technique] || event.technique}
                </p>
              </div>
              <time dateTime={event.timestamp} className="font-[var(--font-mono)] text-[11px] text-[var(--text-dim)]">
                {timeAgo(event.timestamp, now)}
              </time>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

import { timeAgo } from "@/components/live/LiveFeed";
import type { LiveReportEventType } from "@/lib/types";
import { mergeLiveEvent } from "./useLiveReports";

const event = (id: string): LiveReportEventType => ({
  id,
  spotId: "bebek",
  spotNameTR: "Bebek",
  species: "istavrit",
  quantity: 3,
  avgSize: "15cm",
  technique: "lrf",
  timestamp: "2026-12-08T10:00:00Z",
});

describe("mergeLiveEvent", () => {
  it("prepends new events and caps the list", () => {
    const list = ["a", "b", "c"].reduce<LiveReportEventType[]>((acc, id) => mergeLiveEvent(acc, event(id), 2), []);
    expect(list.map((e) => e.id)).toEqual(["c", "b"]);
  });

  it("ignores duplicates (reconnect backlog replays)", () => {
    const list = [event("a")];
    expect(mergeLiveEvent(list, event("a"), 5)).toBe(list);
  });
});

describe("timeAgo", () => {
  const base = new Date("2026-12-08T10:00:00Z").getTime();

  it.each([
    [10_000, "az önce"],
    [5 * 60_000, "5 dk önce"],
    [3 * 3_600_000, "3 sa önce"],
  ])("formats %i ms as %s", (delta, expected) => {
    expect(timeAgo("2026-12-08T10:00:00Z", base + delta)).toBe(expected);
  });
});

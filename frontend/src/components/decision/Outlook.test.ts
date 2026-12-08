import { formatOutlookDate } from "./Outlook";

describe("formatOutlookDate", () => {
  it("labels the first day as Yarın with the weekday as subtitle", () => {
    expect(formatOutlookDate("2026-12-09", 0)).toEqual({ title: "Yarın", subtitle: "Çarşamba, 9 Aralık" });
  });

  it("uses the weekday as title for later days", () => {
    expect(formatOutlookDate("2026-12-10", 1)).toEqual({ title: "Perşembe", subtitle: "10 Aralık" });
  });
});

import { createBosphorusBriefing } from "./briefing";
import type { DecisionResponseType } from "./types";

function makeDecision(overrides?: Partial<DecisionResponseType>): DecisionResponseType {
  return {
    meta: {
      contractVersion: "1.4.2",
      generatedAt: "2026-03-17T00:00:00+03:00",
      timezone: "Europe/Istanbul",
    },
    daySummary: {
      windSpeedKmhMin: 6,
      windSpeedKmhMax: 14,
      windDirDeg: 45,
      windDirectionTR: "poyraz",
      pressureHpa: 1015,
      pressureChange3hHpa: -1.2,
      pressureTrend: "falling",
      airTempCMin: 8,
      airTempCMax: 12,
      seaTempC: 11.2,
      cloudCoverPct: 25,
      waveHeightM: 0.3,
      dataQuality: "live",
      dataIssues: [],
    },
    bestWindows: [
      {
        startLocal: "06:10",
        endLocal: "08:10",
        score0to100: 86,
        confidence0to1: 0.8,
        reasonsTR: ["Major solunar periyodu"],
      },
    ],
    regions: [
      {
        regionId: "avrupa",
        recommendedSpot: {
          spotId: "emirgan",
          nameTR: "Emirgan",
          spotWindBandKmhMin: 6,
          spotWindBandKmhMax: 16,
          whyTR: ["Pelajik koridorda"],
          targets: [
            {
              speciesId: "istavrit",
              speciesNameTR: "Istavrit",
              score0to100: 78,
              confidence0to1: 0.78,
              mode: "chasing",
              bestWindowIndex: 0,
            },
          ],
          recommendedTechniques: [
            {
              techniqueId: "capari",
              techniqueNameTR: "Capari",
              setupHintTR: null,
            },
            {
              techniqueId: "lrf",
              techniqueNameTR: "LRF",
              setupHintTR: null,
            },
          ],
          avoidTechniques: [],
          reportSignals24h: null,
        },
      },
    ],
    noGo: {
      isNoGo: false,
      reasonsTR: [],
      shelteredExceptions: [],
    },
    health: {
      status: "good",
      reasonsCode: [],
      reasonsTR: [],
      reasons: [],
      normalized: {
        windSpeedKmhRaw: 10,
        windCardinalDerived: "NE",
        pressureTrendDerived: "falling",
      },
    },
    ...overrides,
  };
}

describe("createBosphorusBriefing", () => {
  it("highlights a north-wind opportunity", () => {
    const briefing = createBosphorusBriefing(makeDecision());
    expect(briefing.status).toBe("go");
    expect(briefing.summary).toContain("Kuzeyli rüzgâr");
    expect(briefing.notes[0]).toContain("Emirgan");
  });

  it("downgrades to watch mode when data health is bad", () => {
    const briefing = createBosphorusBriefing(
      makeDecision({
        health: {
          status: "bad",
          reasonsCode: ["data_quality_fallback"],
          reasonsTR: ["fallback"],
          reasons: ["fallback"],
          normalized: {
            windSpeedKmhRaw: 10,
            windCardinalDerived: "NE",
            pressureTrendDerived: "stable",
          },
        },
      }),
    );

    expect(briefing.status).toBe("watch");
    expect(briefing.title).toContain("Veri");
  });

  it("switches to hold when no-go is active", () => {
    const briefing = createBosphorusBriefing(
      makeDecision({
        noGo: {
          isNoGo: true,
          reasonsTR: ["Yuksek dalga"],
          shelteredExceptions: [],
        },
      }),
    );

    expect(briefing.status).toBe("hold");
    expect(briefing.summary).toContain("uygun değil");
  });
});

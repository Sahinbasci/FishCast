import { ApiError, getDecision } from "./api";

describe("api client", () => {
  beforeEach(() => {
    Object.defineProperty(globalThis, "fetch", {
      configurable: true,
      value: jest.fn(),
    });
  });

  afterEach(() => {
    jest.restoreAllMocks();
  });

  function mockJsonResponse(payload: unknown, status = 200) {
    return {
      ok: status >= 200 && status < 300,
      status,
      statusText: status === 200 ? "OK" : "ERROR",
      json: jest.fn().mockResolvedValue(payload),
    } as unknown as Response;
  }

  it("parses a valid decision response", async () => {
    const response = {
      meta: {
        contractVersion: "1.4.2",
        generatedAt: "2026-03-17T00:00:00+03:00",
        timezone: "Europe/Istanbul",
      },
      daySummary: {
        windSpeedKmhMin: 8,
        windSpeedKmhMax: 14,
        windDirDeg: 45,
        windDirectionTR: "poyraz",
        pressureHpa: 1015,
        pressureChange3hHpa: -1.2,
        pressureTrend: "falling",
        airTempCMin: 9,
        airTempCMax: 13,
        seaTempC: 11.4,
        cloudCoverPct: 35,
        waveHeightM: 0.4,
        dataQuality: "live",
        dataIssues: [],
      },
      bestWindows: [
        {
          startLocal: "06:10",
          endLocal: "08:10",
          score0to100: 84,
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
                score0to100: 73,
                confidence0to1: 0.74,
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
    };

    jest.spyOn(global, "fetch").mockResolvedValue(mockJsonResponse(response));

    await expect(getDecision()).resolves.toMatchObject({
      daySummary: expect.objectContaining({ windDirectionTR: "poyraz" }),
      regions: expect.arrayContaining([
        expect.objectContaining({ regionId: "avrupa" }),
      ]),
    });
  });

  it("throws a contract error when the payload shape is broken", async () => {
    jest.spyOn(global, "fetch").mockResolvedValue(mockJsonResponse({ nope: true }));

    await expect(getDecision()).rejects.toEqual(
      expect.objectContaining<Partial<ApiError>>({
        kind: "contract",
      }),
    );
  });
});

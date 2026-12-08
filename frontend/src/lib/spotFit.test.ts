import { describeSpotFit } from "./spotFit";
import { SpotDetailScoreSchema } from "./schemas";
import sample from "./__fixtures__/score-spot.json";

describe("describeSpotFit", () => {
  it("hides the row when there is no effect", () => {
    expect(describeSpotFit(0)).toBeNull();
    expect(describeSpotFit(undefined)).toBeNull();
    expect(describeSpotFit(null)).toBeNull();
  });

  it("labels strong and mild positive fit", () => {
    expect(describeSpotFit(5)).toEqual({ label: "+5", summary: "Bu tür için güçlü mera", tone: "positive" });
    expect(describeSpotFit(2)).toEqual({ label: "+2", summary: "Bu tür için ortalamanın üstünde", tone: "positive" });
  });

  it("labels strong and mild negative fit with a real minus sign", () => {
    expect(describeSpotFit(-6)).toEqual({ label: "−6", summary: "Bu tür için zayıf mera", tone: "negative" });
    expect(describeSpotFit(-1)).toEqual({ label: "−1", summary: "Bu tür için ortalamanın altında", tone: "negative" });
  });
});

describe("mera uyumu sözleşmesi", () => {
  it("backend örneğindeki puan ve gerekçeler şemadan geçince kaybolmaz", () => {
    const parsed = SpotDetailScoreSchema.parse(sample);
    expect(parsed.speciesScores.length).toBeGreaterThan(0);
    for (const species of parsed.speciesScores) {
      expect(typeof species.breakdown?.spotFit).toBe("number");
      expect(Array.isArray(species.spotFitReasonsTR)).toBe(true);
      expect((species.spotFitReasonsTR ?? []).length > 0).toBe(species.breakdown?.spotFit !== 0);
    }
  });
});

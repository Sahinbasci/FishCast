/**
 * Sözleşme testi: backend'in ürettiği gerçek yanıt örnekleri (src/lib/__fixtures__)
 * frontend'in Zod şemalarından geçmeli.
 *
 * Örnekleri yenilemek için (backend klasöründen):
 *   python scripts/export_contract_samples.py ../frontend/src/lib/__fixtures__
 */
import { readFileSync } from "fs";
import { join } from "path";
import { z, type ZodType } from "zod";
import {
  CommunityStatsSchema,
  DecisionResponse,
  FavoriteSchema,
  OutlookResponse,
  SpotAggregateSchema,
  SpotDetailScoreSchema,
  SpotSchema,
  SpotScoreSummarySchema,
  UserReportsResponseSchema,
  UserSchema,
  UserStatsSchema,
} from "./schemas";

const SAMPLES: [string, ZodType][] = [
  ["decision-today", DecisionResponse],
  ["decision-outlook", OutlookResponse],
  ["scores-today", z.array(SpotScoreSummarySchema)],
  ["score-spot", SpotDetailScoreSchema],
  ["spots", z.array(SpotSchema)],
  ["stats-community", CommunityStatsSchema],
  ["user-stats", UserStatsSchema],
  ["user-reports", UserReportsResponseSchema],
  ["spot-aggregate", SpotAggregateSchema],
  ["favorites", z.array(FavoriteSchema)],
  ["me", UserSchema],
];

function load(name: string): unknown {
  return JSON.parse(readFileSync(join(__dirname, "__fixtures__", `${name}.json`), "utf8"));
}

describe("backend yanıt örnekleri frontend şemalarına uyar", () => {
  it.each(SAMPLES)("%s", (name, schema) => {
    const result = schema.safeParse(load(name));
    expect(result.success ? [] : result.error.issues.slice(0, 3)).toEqual([]);
  });

  it("görünüm örneği üç gün ve gün başına üç dilim içerir", () => {
    const outlook = OutlookResponse.parse(load("decision-outlook"));
    expect(outlook.days).toHaveLength(3);
    expect(outlook.days.every((day) => day.slots.length === 3)).toBe(true);
  });
});

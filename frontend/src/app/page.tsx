import HomePageClient from "@/components/home/HomePageClient";
import { DecisionResponse, SpotSchema, SpotScoreSummarySchema } from "@/lib/schemas";
import type { DecisionResponseType, SpotScoreSummary, SpotType } from "@/lib/types";

export const dynamic = "force-dynamic";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000/api/v1";

/** Fetches JSON on the server and validates it against the provided schema. */
async function fetchServerData<T>(
  path: string,
  parser: { parse: (value: unknown) => T },
): Promise<T | null> {
  try {
    const response = await fetch(`${API_URL}${path}`, {
      cache: "no-store",
      headers: {
        Accept: "application/json",
      },
    });

    if (!response.ok) {
      return null;
    }

    const payload: unknown = await response.json();
    return parser.parse(payload);
  } catch {
    return null;
  }
}

/** Renders the homepage with server-primed data so first paint is not stuck on a spinner. */
export default async function HomePage() {
  const [initialDecision, initialSpots, initialScores] = await Promise.all([
    fetchServerData<DecisionResponseType>("/decision/today", DecisionResponse),
    fetchServerData<SpotType[]>("/spots", { parse: (value: unknown) => SpotSchema.array().parse(value) }),
    fetchServerData<SpotScoreSummary[]>("/scores/today", { parse: (value: unknown) => SpotScoreSummarySchema.array().parse(value) }),
  ]);

  return (
    <HomePageClient
      initialDecision={initialDecision}
      initialSpots={initialSpots}
      initialScores={initialScores}
    />
  );
}

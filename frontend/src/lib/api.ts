/**
 * FishCast API client — typed fetch wrappers with runtime validation.
 */

import { z, type ZodType } from "zod";
import { API_URL } from "./constants";
import {
  CatchReportSchema,
  DecisionResponse,
  ReportRequest,
  SubmitReportResponseSchema,
  SpotDetailScoreSchema,
  SpotSchema,
  SpotScoreSummarySchema,
  UserReportsResponseSchema,
} from "./schemas";
import type {
  CatchReportType,
  DecisionResponseType,
  ReportRequestType,
  SpotDetailScore,
  SpotScoreSummary,
  SpotType,
  SubmitReportResponseType,
  UserReportsResponseType,
} from "./types";

const GenericObject = z.record(z.string(), z.unknown());
const GenericObjectArray = z.array(GenericObject);

export class ApiError extends Error {
  constructor(
    message: string,
    public readonly kind: "network" | "http" | "contract",
    public readonly status?: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

function buildUrl(path: string) {
  return `${API_URL}${path}`;
}

interface IdentityHeaders {
  token?: string | null;
  guestId?: string | null;
  guestName?: string | null;
}

function buildIdentityHeaders(identity?: IdentityHeaders) {
  if (!identity) {
    return {};
  }

  const headers: Record<string, string> = {};
  if (identity.token) {
    headers.Authorization = `Bearer ${identity.token}`;
  }
  if (identity.guestId) {
    headers["X-Guest-Id"] = identity.guestId;
  }
  if (identity.guestName) {
    headers["X-Guest-Name"] = encodeURIComponent(identity.guestName);
  }
  return headers;
}

async function parseResponseBody<T>(response: Response, schema: ZodType<T>): Promise<T> {
  let payload: unknown;
  try {
    payload = await response.json();
  } catch {
    throw new ApiError("Sunucudan geçerli JSON alınamadı.", "contract", response.status);
  }

  const parsed = schema.safeParse(payload);
  if (!parsed.success) {
    throw new ApiError("API sözleşmesi beklenmeyen bir veri döndürdü.", "contract", response.status);
  }

  return parsed.data;
}

async function fetchJSON<T>(
  path: string,
  schema: ZodType<T>,
  init?: RequestInit,
): Promise<T> {
  let response: Response;
  try {
    response = await fetch(buildUrl(path), {
      ...init,
      headers: {
        Accept: "application/json",
        ...(init?.headers || {}),
      },
    });
  } catch {
    throw new ApiError("Sunucuya bağlanılamadı.", "network");
  }

  if (!response.ok) {
    let detail = `${response.status} ${response.statusText}`;
    try {
      const payload = await response.json();
      if (payload && typeof payload === "object" && "detail" in payload) {
        const value = payload.detail;
        if (typeof value === "string") {
          detail = value;
        }
      }
    } catch {
      // Ignore body parse failure here, use default HTTP detail.
    }
    throw new ApiError(detail, "http", response.status);
  }

  return parseResponseBody(response, schema);
}

export function getErrorMessage(error: unknown, fallback = "Bir hata oluştu.") {
  if (error instanceof ApiError) {
    return error.message;
  }
  if (error instanceof Error) {
    return error.message;
  }
  return fallback;
}

/** GET /decision/today */
export async function getDecision(): Promise<DecisionResponseType> {
  return fetchJSON("/decision/today", DecisionResponse);
}

/** GET /spots */
export async function getSpots(): Promise<SpotType[]> {
  return fetchJSON("/spots", z.array(SpotSchema));
}

/** GET /spots/{id} */
export async function getSpot(id: string): Promise<SpotType> {
  return fetchJSON(`/spots/${id}`, SpotSchema);
}

/** GET /scores/today */
export async function getScoresToday(): Promise<SpotScoreSummary[]> {
  return fetchJSON("/scores/today", z.array(SpotScoreSummarySchema));
}

/** GET /scores/spot/{id} */
export async function getSpotScore(id: string): Promise<SpotDetailScore> {
  return fetchJSON(`/scores/spot/${id}`, SpotDetailScoreSchema);
}

/** GET /species */
export async function getSpecies(): Promise<Record<string, unknown>[]> {
  return fetchJSON("/species", GenericObjectArray);
}

/** GET /techniques */
export async function getTechniques(): Promise<Record<string, unknown>[]> {
  return fetchJSON("/techniques", GenericObjectArray);
}

/** POST /reports — requires auth token */
export async function submitReport(
  data: ReportRequestType,
  identity?: IdentityHeaders,
): Promise<SubmitReportResponseType> {
  const payload = ReportRequest.parse(data);
  return fetchJSON("/reports", SubmitReportResponseSchema, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...buildIdentityHeaders(identity),
    },
    body: JSON.stringify(payload),
  });
}

/** GET /reports/user */
export async function getMyReports(identity?: IdentityHeaders): Promise<UserReportsResponseType> {
  return fetchJSON("/reports/user", UserReportsResponseSchema, {
    headers: {
      ...buildIdentityHeaders(identity),
    },
  });
}

/** GET /reports/spot/{id} */
export async function getSpotReports(
  id: string,
  identity?: IdentityHeaders,
): Promise<Record<string, unknown> | CatchReportType[]> {
  const response = await fetchJSON(
    `/reports/spot/${id}`,
    z.union([GenericObject, z.array(CatchReportSchema)]),
    {
      headers: {
        ...buildIdentityHeaders(identity),
      },
    },
  );
  return response;
}

export function toReportPayload(
  data: Omit<ReportRequestType, "avgSize"> & { avgSizeCm: string },
): ReportRequestType {
  return {
    ...data,
    avgSize: `${data.avgSizeCm}cm`,
  };
}

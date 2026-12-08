/**
 * FishCast API client — typed fetch wrappers with runtime validation.
 */

import { z, type ZodType } from "zod";
import { API_URL } from "./constants";
import {
  CatchReportSchema,
  CommunityStatsSchema,
  DecisionResponse,
  FavoriteSchema,
  OutlookResponse,
  SpotAggregateSchema,
  UserStatsSchema,
  ReportRequest,
  ReportUpdateSchema,
  TokenSchema,
  UserSchema,
  SubmitReportResponseSchema,
  SpotDetailScoreSchema,
  SpotSchema,
  SpotScoreSummarySchema,
  UserReportsResponseSchema,
} from "./schemas";
import type {
  CatchReportType,
  CommunityStatsType,
  DecisionResponseType,
  FavoriteType,
  OutlookResponseType,
  SpotAggregateType,
  UserStatsType,
  ReportRequestType,
  ReportUpdateType,
  TokenType,
  UserType,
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

export interface IdentityHeaders {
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

async function request(path: string, init?: RequestInit): Promise<Response> {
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
  return response;
}

async function fetchJSON<T>(
  path: string,
  schema: ZodType<T>,
  init?: RequestInit,
): Promise<T> {
  const response = await request(path, init);
  return parseResponseBody(response, schema);
}

/** Gövdesiz (204 No Content) yanıt dönen uçlar için. */
async function fetchVoid(path: string, init?: RequestInit): Promise<void> {
  await request(path, init);
}

function bearer(token: string): Record<string, string> {
  return { Authorization: `Bearer ${token}` };
}

/** Oturum geçersiz/süresi dolmuş mu? (401) */
export function isUnauthorized(error: unknown): boolean {
  return error instanceof ApiError && error.status === 401;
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

/** GET /reports/user — sayfalı */
export async function getMyReports(
  identity?: IdentityHeaders,
  page: { limit?: number; offset?: number } = {},
): Promise<UserReportsResponseType> {
  const query = new URLSearchParams({
    limit: String(page.limit ?? 20),
    offset: String(page.offset ?? 0),
  });
  return fetchJSON(`/reports/user?${query.toString()}`, UserReportsResponseSchema, {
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

/** PATCH /reports/{id} — yalnızca gönderilen alanlar güncellenir */
export async function updateReport(
  id: string,
  patch: ReportUpdateType,
  identity: IdentityHeaders,
): Promise<CatchReportType> {
  return fetchJSON(`/reports/${encodeURIComponent(id)}`, CatchReportSchema, {
    method: "PATCH",
    headers: { "Content-Type": "application/json", ...buildIdentityHeaders(identity) },
    body: JSON.stringify(ReportUpdateSchema.parse(patch)),
  });
}

/** DELETE /reports/{id} */
export async function deleteReport(id: string, identity: IdentityHeaders): Promise<void> {
  return fetchVoid(`/reports/${encodeURIComponent(id)}`, {
    method: "DELETE",
    headers: buildIdentityHeaders(identity),
  });
}

/** SSE canlı rapor akışı adresi */
export function liveReportsUrl(): string {
  return buildUrl("/reports/live");
}

// === Auth & kullanıcı (API 2.0) ===

/** POST /auth/register */
export async function registerAccount(data: {
  email: string;
  password: string;
  displayName: string;
}): Promise<UserType> {
  return fetchJSON("/auth/register", UserSchema, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
}

/** POST /auth/token — OAuth2 parola akışı (form gövdesi, username = e-posta) */
export async function login(email: string, password: string): Promise<TokenType> {
  const body = new URLSearchParams({ username: email.trim(), password });
  return fetchJSON("/auth/token", TokenSchema, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: body.toString(),
  });
}

/** GET /users/me */
export async function getMe(token: string): Promise<UserType> {
  return fetchJSON("/users/me", UserSchema, { headers: bearer(token) });
}

/** PATCH /users/me */
export async function updateMe(
  token: string,
  patch: { displayName?: string; currentPassword?: string; newPassword?: string },
): Promise<UserType> {
  return fetchJSON("/users/me", UserSchema, {
    method: "PATCH",
    headers: { "Content-Type": "application/json", ...bearer(token) },
    body: JSON.stringify(patch),
  });
}

/** DELETE /users/me — hesap ve tüm veriler */
export async function deleteMe(token: string): Promise<void> {
  return fetchVoid("/users/me", { method: "DELETE", headers: bearer(token) });
}

/** GET /users/me/favorites */
export async function getFavorites(token: string): Promise<FavoriteType[]> {
  return fetchJSON("/users/me/favorites", z.array(FavoriteSchema), { headers: bearer(token) });
}

/** PUT /users/me/favorites/{spotId} (idempotent) */
export async function addFavorite(token: string, spotId: string): Promise<FavoriteType> {
  return fetchJSON(`/users/me/favorites/${encodeURIComponent(spotId)}`, FavoriteSchema, {
    method: "PUT",
    headers: bearer(token),
  });
}

/** DELETE /users/me/favorites/{spotId} */
export async function removeFavorite(token: string, spotId: string): Promise<void> {
  return fetchVoid(`/users/me/favorites/${encodeURIComponent(spotId)}`, {
    method: "DELETE",
    headers: bearer(token),
  });
}

// === API 2.1: görünüm ve istatistikler ===

/** GET /decision/outlook — yarından başlayan günlerin tahmine dayalı görünümü */
export async function getOutlook(days = 3): Promise<OutlookResponseType> {
  return fetchJSON(`/decision/outlook?days=${days}`, OutlookResponse);
}

/** GET /stats/community — anonim topluluk özeti */
export async function getCommunityStats(days = 7): Promise<CommunityStatsType> {
  return fetchJSON(`/stats/community?days=${days}`, CommunityStatsSchema);
}

/** GET /reports/user/stats — kişinin av günlüğü özeti */
export async function getUserStats(identity: IdentityHeaders): Promise<UserStatsType> {
  return fetchJSON("/reports/user/stats", UserStatsSchema, { headers: buildIdentityHeaders(identity) });
}

/** GET /reports/spot/{id} (kimliksiz) — meranın son 24 saatlik anonim özeti */
export async function getSpotAggregate(id: string): Promise<SpotAggregateType> {
  return fetchJSON(`/reports/spot/${encodeURIComponent(id)}`, SpotAggregateSchema);
}

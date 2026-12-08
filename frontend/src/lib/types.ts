/**
 * FishCast TypeScript types — z.infer exports from Zod schemas.
 */

import { z } from "zod";
import {
  DecisionResponse,
  DaySummary,
  BestWindow,
  RegionDecision,
  RecommendedSpot,
  DecisionTarget,
  TechniqueReco,
  AvoidTechnique,
  NoGo,
  SpeciesScore,
  ScoreBreakdown,
  SpotSchema,
  Solunar,
  ReportRequest,
  HealthBlock,
  SpotScoreSummarySchema,
  SpotDetailScoreSchema,
  ActiveRule,
  CatchReportSchema,
  SubmitReportResponseSchema,
  UserReportsResponseSchema,
  ReportUpdateSchema,
  UserSchema,
  TokenSchema,
  FavoriteSchema,
  LiveReportEventSchema,
  OutlookResponse,
  OutlookDay,
  OutlookSlot,
  UserStatsSchema,
  CommunityStatsSchema,
  SpotAggregateSchema,
} from "./schemas";

export type DecisionResponseType = z.infer<typeof DecisionResponse>;
export type DaySummaryType = z.infer<typeof DaySummary>;
export type BestWindowType = z.infer<typeof BestWindow>;
export type RegionDecisionType = z.infer<typeof RegionDecision>;
export type RecommendedSpotType = z.infer<typeof RecommendedSpot>;
export type DecisionTargetType = z.infer<typeof DecisionTarget>;
export type TechniqueRecoType = z.infer<typeof TechniqueReco>;
export type AvoidTechniqueType = z.infer<typeof AvoidTechnique>;
export type NoGoType = z.infer<typeof NoGo>;
export type SpeciesScoreType = z.infer<typeof SpeciesScore>;
export type ScoreBreakdownType = z.infer<typeof ScoreBreakdown>;
export type SpotType = z.infer<typeof SpotSchema>;
export type SolunarType = z.infer<typeof Solunar>;
export type ReportRequestType = z.infer<typeof ReportRequest>;
export type HealthBlockType = z.infer<typeof HealthBlock>;
export type SpotScoreSummary = z.infer<typeof SpotScoreSummarySchema>;
export type SpotDetailScore = z.infer<typeof SpotDetailScoreSchema>;
export type ActiveRuleType = z.infer<typeof ActiveRule>;
export type CatchReportType = z.infer<typeof CatchReportSchema>;
export type SubmitReportResponseType = z.infer<typeof SubmitReportResponseSchema>;
export type UserReportsResponseType = z.infer<typeof UserReportsResponseSchema>;
export type ReportUpdateType = z.infer<typeof ReportUpdateSchema>;
export type UserType = z.infer<typeof UserSchema>;
export type TokenType = z.infer<typeof TokenSchema>;
export type FavoriteType = z.infer<typeof FavoriteSchema>;
export type LiveReportEventType = z.infer<typeof LiveReportEventSchema>;
export type OutlookResponseType = z.infer<typeof OutlookResponse>;
export type OutlookDayType = z.infer<typeof OutlookDay>;
export type OutlookSlotType = z.infer<typeof OutlookSlot>;
export type UserStatsType = z.infer<typeof UserStatsSchema>;
export type CommunityStatsType = z.infer<typeof CommunityStatsSchema>;
export type SpotAggregateType = z.infer<typeof SpotAggregateSchema>;

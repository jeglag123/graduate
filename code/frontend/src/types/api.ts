export const SOURCE_IDS = [
  "crossref",
  "openalex",
  "semantic_scholar",
  "arxiv",
] as const;

export type SourceId = (typeof SOURCE_IDS)[number];

export type JobStatus =
  | "queued"
  | "running"
  | "completed"
  | "partial"
  | "failed"
  | "cancelled"
  | "timed_out";

export type SourceStatus =
  | "queued"
  | "running"
  | "success"
  | "empty"
  | "failed"
  | "cancelled"
  | "timed_out";

export interface SearchDraft {
  topic: string;
  startYear: string;
  endYear: string;
  sources: SourceId[];
  limitPerSource: string;
}

export interface SearchRequestPayload {
  topic: string;
  start_year: number;
  end_year: number;
  sources: SourceId[];
  limit_per_source: number;
  timeout_seconds: number;
  force_refresh: boolean;
}

export interface RecentSearch {
  id: string;
  topic: string;
  startYear: number;
  endYear: number;
  sources: SourceId[];
  limitPerSource: number;
  createdAt: string;
  jobId?: string;
}

export interface HealthResponse {
  status: "ok";
  service: string;
  version: string;
}

export interface SourceProgress {
  source: SourceId;
  status: SourceStatus;
  paper_count: number;
  elapsed_seconds: number | null;
  error: string | null;
}

export interface JobError {
  code: string;
  message: string;
}

export interface JobResponse {
  job_id: string;
  status: JobStatus;
  progress: number;
  current_stage: string;
  topic: string;
  is_demo: boolean;
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
  duration_seconds: number | null;
  timeout_seconds: number;
  sources: SourceProgress[];
  errors: JobError[];
  report_formats: string[];
}

export interface QuerySummary {
  topic: string;
  start_year: number;
  end_year: number;
}

export interface ResultSummary {
  total_count: number;
  unique_count: number;
  duplicate_count: number;
  duplicate_rate: number;
  citation_record_count: number;
  citation_edge_count: number;
  candidate_reference_count: number;
  unmatched_citation_count: number;
  source_count: number;
}

export interface ResultSource {
  source: SourceId;
  status: SourceStatus;
  paper_count: number;
  error: string | null;
}

export interface Paper {
  paper_id: string;
  doi: string | null;
  title: string;
  year: number | null;
  venue: string | null;
  authors: string[];
  keywords: string[];
  abstract: string | null;
  citation_count: number;
  source: string[];
  merged_paper_ids: string[];
}

export interface Keyword {
  keyword_id: string;
  term: string;
  paper_ids: string[];
  frequency_by_year: Array<{ year: number; count: number }>;
  growth_rate: number | null;
}

export interface TrendData {
  papers_by_year: Array<{ year: number; count: number }>;
  rising_keywords: string[];
  stable_keywords: string[];
  declining_keywords: string[];
  emerging_keywords: string[];
  growth_rates: Record<string, number | null>;
}

export interface Suggestion {
  title: string;
  keywords: string[];
  representative_paper_ids: string[];
  trend_evidence: string;
  reason: string;
  confidence: number;
  signal_type: "heuristic";
}

export interface GraphNode {
  id: string;
  label?: string;
  [key: string]: unknown;
}

export interface GraphEdge {
  source: string;
  target: string;
  [key: string]: unknown;
}

export interface GraphTable {
  directed: boolean;
  nodes: GraphNode[];
  edges: GraphEdge[];
  metadata: Record<string, unknown>;
}

export interface SearchResult {
  job_id: string;
  status: "completed" | "partial";
  is_demo: boolean;
  query: QuerySummary;
  summary: ResultSummary;
  sources: ResultSource[];
  papers: Paper[];
  citations: Array<Record<string, unknown>>;
  authors: Array<Record<string, unknown>>;
  venues: Array<Record<string, unknown>>;
  keywords: Keyword[];
  trend: TrendData;
  graphs: {
    keywords: GraphTable;
    citations: GraphTable;
  };
  keyword_graph: GraphTable;
  citation_graph: GraphTable;
  suggestions: Suggestion[];
  diagnostics: {
    errors: Record<string, string>;
    readiness_messages: string[];
    unmatched_citation_reasons: Record<string, number>;
  };
  generated_at: string;
}

export type AnalysisViewId =
  | "overview"
  | "trends"
  | "keywords"
  | "citations"
  | "topics";

export interface WorkspaceErrorState {
  title: string;
  message: string;
  code?: string;
  fieldErrors?: Record<string, string>;
  canRetry?: boolean;
}

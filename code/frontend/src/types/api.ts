export const SOURCE_IDS = [
  "crossref",
  "openalex",
  "arxiv",
] as const;

export type SourceId = (typeof SOURCE_IDS)[number];
export type RetiredSourceId = "semantic_scholar";
export type DisplaySourceId = SourceId | RetiredSourceId;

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
  timeoutSeconds: string;
  forceRefresh: boolean;
  includeLowQuality: boolean;
}

export interface SearchRequestPayload {
  topic: string;
  start_year: number;
  end_year: number;
  sources: SourceId[];
  limit_per_source: number;
  timeout_seconds: number;
  force_refresh: boolean;
  include_low_quality: boolean;
}

export interface RecentSearch {
  id: string;
  topic: string;
  startYear: number;
  endYear: number;
  sources: SourceId[];
  limitPerSource: number;
  timeoutSeconds: number;
  forceRefresh: boolean;
  includeLowQuality: boolean;
  createdAt: string;
  jobId?: string;
}

export interface HealthResponse {
  status: "ok";
  service: string;
  version: string;
  runtime: "production" | "acceptance";
}

export interface CapabilitiesResponse {
  openalex_mailto_configured: boolean;
  sources: SourceId[];
  source_capabilities: Record<SourceId, boolean>;
}

export interface SourceProgress {
  source: DisplaySourceId;
  status: SourceStatus;
  fetched_count: number;
  quality_retained_count: number;
  deduplicated_count: number;
  filtered_count: number;
  filter_reasons: Record<string, number>;
  elapsed_seconds: number | null;
  elapsed_ms: number | null;
  retryable: boolean;
  error: string | null;
  error_code: string | null;
  retired?: boolean;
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
  force_refresh: boolean;
  include_references: boolean;
  include_low_quality: boolean;
  parent_job_id?: string | null;
  retry_sources?: string[];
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
  fetched_count: number;
  quality_retained_count: number;
  deduplicated_count: number;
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
  source: DisplaySourceId;
  status: SourceStatus;
  fetched_count: number;
  quality_retained_count: number;
  deduplicated_count: number;
  filtered_count: number;
  filter_reasons: Record<string, number>;
  elapsed_ms: number;
  retryable: boolean;
  error: string | null;
  error_code: string | null;
  retired?: boolean;
}

export interface PaperMetadataCompleteness {
  authors: boolean;
  abstract: boolean;
  doi: boolean;
  venue: boolean;
  year: boolean;
  keywords: boolean;
}

export interface Paper {
  paper_id: string;
  doi: string | null;
  arxiv_id?: string | null;
  title: string;
  year: number | null;
  venue: string | null;
  authors: string[];
  keywords: string[];
  abstract: string | null;
  citation_count: number;
  source: string[];
  merged_paper_ids: string[];
  authors_available: boolean;
  metadata_completeness: PaperMetadataCompleteness;
  quality_flags: string[];
}

export interface CitationRecord {
  citation_id: string;
  source_paper_id: string;
  target_paper_id: string;
  citing_paper_id: string;
  cited_paper_id: string;
  source: string;
  direction: string;
}

export interface Author {
  author_id: string;
  name: string;
  aliases: string[];
  affiliation: string | null;
  paper_ids: string[];
  source: string[];
  suspected_author_ids: string[];
}

export interface Venue {
  venue_id: string;
  name: string;
  paper_ids: string[];
  paper_count: number;
  average_citation_count: number;
  source: string[];
}

export interface Keyword {
  keyword_id: string;
  term: string;
  paper_ids: string[];
  frequency_by_year: Array<{ year: number; count: number }>;
  growth_rate: number | null;
}

export interface KeywordFrequency {
  term: string;
  years: Array<{ year: number; count: number }>;
}

export interface ComparisonWindow {
  term: string;
  start_year: number;
  end_year: number;
}

export interface TrendData {
  papers_by_year: Array<{ year: number; count: number }>;
  keyword_frequency_by_year: KeywordFrequency[];
  rising_keywords: string[];
  stable_keywords: string[];
  declining_keywords: string[];
  emerging_keywords: string[];
  insufficient_data_keywords: string[];
  growth_rates: Record<string, number | null>;
  comparison_windows: ComparisonWindow[];
  thresholds: Record<string, unknown>;
}

export interface Suggestion {
  title: string;
  keywords: string[];
  representative_paper_ids: string[];
  trend_evidence: string;
  reason: string;
  confidence: number;
  score_components: Record<
    "frequency" | "growth" | "centrality" | "citation",
    number
  >;
  score_weights: Record<
    "frequency" | "growth" | "centrality" | "citation",
    number
  >;
  signal_type: "heuristic";
}

export type DirectionType =
  | "emerging"
  | "bridging"
  | "foundational";

export interface DirectionKeywordEvidence {
  term: string;
  trend_category: string;
  frequency_by_year: Array<{ year: number; count: number }>;
  growth_rate: number | null;
  degree: number;
  degree_centrality: number;
  citation_support: number;
  paper_count: number;
}

export interface DirectionEvidence {
  keyword_evidence: DirectionKeywordEvidence[];
  cooccurrence_support: number;
  cooccurrence_pairs: Array<{
    source: string;
    target: string;
    support: number;
    paper_count: number;
  }>;
  citation_support: number;
  citation_edge_support: number;
  signal_components: Record<string, number>;
  signal_weights: Record<string, number>;
  summary: string;
}

export interface RelatedPaperRecommendation {
  paper_id: string;
  title: string;
  doi: string | null;
  year: number | null;
  source: string[];
  score: number;
  match_reason: string;
  evidence: {
    keyword_overlap: number;
    keyword_matches: string[];
    graph_adjacency: number;
    adjacent_terms: string[];
    citation_support: number;
    direct_citation_links: number;
    year_recency: number;
    metadata_completeness: number;
  };
}

export interface DirectionRecommendation {
  direction_id: string;
  title: string;
  direction_type: DirectionType;
  keywords: string[];
  evidence: DirectionEvidence;
  reason: string;
  representative_paper_ids: string[];
  related_papers: RelatedPaperRecommendation[];
  confidence: number;
  data_gaps: string[];
  related_paper_note: string;
  signal_type: "heuristic";
}

export interface GraphNode {
  node_id: string;
  id?: string;
  label?: string;
  term?: string;
  degree?: number;
  degree_centrality?: number;
  pagerank?: number;
  in_degree?: number;
  out_degree?: number;
  paper_ids?: string[];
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
  citations: CitationRecord[];
  authors: Author[];
  venues: Venue[];
  keywords: Keyword[];
  trend: TrendData;
  graphs: {
    keywords: GraphTable;
    citations: GraphTable;
  };
  limits: {
    papers: number;
    keywords: number;
    citations: number;
    authors: number;
    venues: number;
    keyword_graph_nodes: number;
    citation_graph_nodes: number;
    graph_edges: number;
  };
  totals: {
    papers: number;
    keywords: number;
    citations?: number;
    authors?: number;
    venues?: number;
    [key: string]: number | undefined;
  };
  suggestions: Suggestion[];
  direction_recommendations: DirectionRecommendation[];
  diagnostics: {
    errors: Record<string, string>;
    readiness_messages: string[];
    direction_readiness_messages: string[];
    unmatched_citation_reasons: Record<string, number>;
  };
  quality_report: QualityReport;
  generated_at: string;
}

export interface SourceQualityReport {
  source: DisplaySourceId;
  fetched_count: number;
  quality_retained_count: number;
  retained_count: number;
  filtered_count: number;
  reason_counts: Record<string, number>;
  elapsed_ms: number;
  retryable: boolean;
  retired?: boolean;
}

export interface QualityReport {
  total_fetched_count: number;
  total_quality_retained_count: number;
  total_retained_count: number;
  total_filtered_count: number;
  total_deduplicated_count: number;
  reason_counts: Record<string, number>;
  sources: SourceQualityReport[];
  include_low_quality: boolean;
}

export type { AnalysisViewId } from "../lib/analysisViewIds";

export interface WorkspaceErrorState {
  title: string;
  message: string;
  code?: string;
  fieldErrors?: Record<string, string>;
  canRetry?: boolean;
  retryAction?: "poll" | "result" | "restore";
  recoverySteps?: string[];
}

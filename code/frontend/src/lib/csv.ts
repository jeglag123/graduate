import type {
  DirectionRecommendation,
  GraphEdge,
  Paper,
  SourceProgress,
  Suggestion,
} from "../types/api";
import type {
  KeywordMetric,
  TrendSeriesPoint,
} from "./analysis";

export type CsvDataset =
  | "trends"
  | "sources"
  | "keywords"
  | "citations"
  | "topics";

export function buildTrendCsv(data: TrendSeriesPoint[]): string {
  return buildCsv(
    ["year", "paper_count", "status"],
    data.map((item) => [
      item.year,
      item.paperCount ?? "",
      item.paperCount === null ? "missing" : "observed",
    ]),
  );
}

export function buildSourceCsv(rows: SourceProgress[]): string {
  return buildCsv(
    [
      "source",
      "status",
      "fetched_count",
      "quality_retained_count",
      "deduplicated_count",
      "filtered_count",
      "elapsed_ms",
      "retryable",
      "error",
    ],
    rows.map((row) => [
      row.source,
      row.status,
      row.fetched_count,
      row.quality_retained_count,
      row.deduplicated_count,
      row.filtered_count,
      row.elapsed_ms ?? "",
      row.retryable,
      row.error ?? "",
    ]),
  );
}

export function buildKeywordCsv(metrics: KeywordMetric[]): string {
  return buildCsv(
    [
      "term",
      "frequency",
      "degree",
      "centrality",
      "paper_count",
      "category",
      "growth_rate",
      "comparison_window",
    ],
    metrics.map((metric) => [
      metric.term,
      metric.frequency,
      metric.degree,
      metric.centrality,
      metric.paperCount,
      metric.category,
      metric.growthRate ?? "",
      metric.comparisonWindow,
    ]),
  );
}

export function buildCitationCsv(
  edges: GraphEdge[],
  papers: Map<string, Paper>,
): string {
  return buildCsv(
    [
      "citing_paper_id",
      "citing_title",
      "cited_paper_id",
      "cited_title",
      "weight",
    ],
    edges.map((edge) => [
      edge.source,
      papers.get(edge.source)?.title ?? edge.source,
      edge.target,
      papers.get(edge.target)?.title ?? edge.target,
      Number(edge.weight ?? 1),
    ]),
  );
}

export function buildTopicCsv(suggestions: Suggestion[]): string {
  return buildCsv(
    [
      "title",
      "keywords",
      "representative_paper_ids",
      "confidence",
      "frequency_signal",
      "growth_signal",
      "centrality_signal",
      "citation_signal",
      "trend_evidence",
      "reason",
    ],
    suggestions.map((suggestion) => [
      suggestion.title,
      suggestion.keywords.join("|"),
      suggestion.representative_paper_ids.join("|"),
      suggestion.confidence,
      suggestion.score_components.frequency,
      suggestion.score_components.growth,
      suggestion.score_components.centrality,
      suggestion.score_components.citation,
      suggestion.trend_evidence,
      suggestion.reason,
    ]),
  );
}

export function buildDirectionCsv(
  directions: DirectionRecommendation[],
): string {
  return buildCsv(
    [
      "direction_id",
      "title",
      "direction_type",
      "keywords",
      "confidence",
      "representative_paper_ids",
      "related_paper_ids",
      "trend_evidence",
      "centrality_evidence",
      "citation_support",
      "citation_edge_support",
      "data_gaps",
      "reason",
    ],
    directions.map((direction) => [
      direction.direction_id,
      direction.title,
      direction.direction_type,
      direction.keywords.join("|"),
      direction.confidence,
      direction.representative_paper_ids.join("|"),
      direction.related_papers
        .map((paper) => paper.paper_id)
        .join("|"),
      direction.evidence.keyword_evidence
        .map(
          (item) =>
            `${item.term}:${item.trend_category}:${item.frequency_by_year
              .map(({ year, count }) => `${year}=${count}`)
              .join("/")}`,
        )
        .join("|"),
      direction.evidence.keyword_evidence
        .map(
          (item) =>
            `${item.term}:${item.degree_centrality.toFixed(6)}`,
        )
        .join("|"),
      direction.evidence.citation_support,
      direction.evidence.citation_edge_support,
      direction.data_gaps.join("|"),
      direction.reason,
    ]),
  );
}

export function csvFileName(
  jobId: string,
  topic: string,
  dataset: CsvDataset,
): string {
  return [
    "wenmai",
    dataset,
    sanitizeFileName(jobId),
    sanitizeFileName(topic) || "analysis",
  ].join("-") + ".csv";
}

export function downloadCsv(content: string, filename: string): void {
  if (typeof document === "undefined") {
    return;
  }
  const blob = new Blob([content], {
    type: "text/csv;charset=utf-8",
  });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}

function buildCsv(
  headers: string[],
  rows: Array<Array<string | number | boolean>>,
): string {
  return (
    "\ufeff" +
    [headers, ...rows]
      .map((row) => row.map(csvCell).join(","))
      .join("\r\n")
  );
}

function csvCell(value: string | number | boolean): string {
  const raw = String(value);
  const text = /^[=+\-@]/.test(raw) ? `'${raw}` : raw;
  return /[|",\r\n]/.test(text)
    ? `"${text.replaceAll('"', '""')}"`
    : text;
}

function sanitizeFileName(value: string): string {
  return value
    .normalize("NFKC")
    .trim()
    .toLowerCase()
    .replace(/[<>:"/\\|?*\u0000-\u001f]+/g, "-")
    .replace(/\s+/g, "-")
    .replace(/-+/g, "-")
    .replace(/^-|-$/g, "")
    .slice(0, 72);
}

export const ANALYSIS_VIEW_IDS = [
  "overview",
  "trends",
  "keywords",
  "citations",
  "topics",
  "papers",
] as const;

export type AnalysisViewId = (typeof ANALYSIS_VIEW_IDS)[number];

const ANALYSIS_VIEW_ID_SET = new Set<string>(ANALYSIS_VIEW_IDS);

export function isAnalysisViewId(value: unknown): value is AnalysisViewId {
  return (
    typeof value === "string" &&
    ANALYSIS_VIEW_ID_SET.has(value)
  );
}

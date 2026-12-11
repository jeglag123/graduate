import { sourceShortLabel } from "./sources";
import type { Paper } from "../types/api";

export function formatAuthors(authors: string[], limit = 3): string {
  if (authors.length === 0) {
    return "作者信息待补充";
  }
  if (authors.length <= limit) {
    return authors.join("、");
  }
  return `${authors.slice(0, limit).join("、")} 等 ${authors.length} 人`;
}

export function doiUrl(doi: string): string {
  const normalized = doi.replace(/^https?:\/\/doi\.org\//i, "");
  return `https://doi.org/${encodeURI(normalized)}`;
}

export function sortPapersByCitations(papers: Paper[]): Paper[] {
  return [...papers].sort(
    (left, right) =>
      right.citation_count - left.citation_count ||
      left.title.localeCompare(right.title),
  );
}

export function indexPapers(papers: Paper[]): Map<string, Paper> {
  return new Map(papers.map((paper) => [paper.paper_id, paper]));
}

export function sourceSummary(sources: string[]): string {
  if (sources.length === 0) {
    return "来源待补充";
  }
  return sources.map(sourceShortLabel).join(" · ");
}

export function paperDisplayTitle(
  paperId: string,
  paperIndex: Map<string, Paper>,
): string {
  return paperIndex.get(paperId)?.title ?? paperId;
}

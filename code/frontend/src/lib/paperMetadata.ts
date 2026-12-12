import { sourceShortLabel } from "./sources";
import type { Paper } from "../types/api";

export type MetadataFieldKey =
  | "authors"
  | "abstract"
  | "doi"
  | "venue"
  | "year";

export const PAPER_METADATA_FIELDS: ReadonlyArray<{
  key: MetadataFieldKey;
  label: string;
}> = [
  { key: "authors", label: "作者" },
  { key: "abstract", label: "摘要" },
  { key: "doi", label: "DOI" },
  { key: "venue", label: "期刊 / 会议" },
  { key: "year", label: "年份" },
];

export function formatAuthors(
  authors: string[],
  limit = 3,
): string | null {
  const normalized = authors
    .map((author) => author.trim())
    .filter(Boolean);
  if (normalized.length === 0) {
    return null;
  }
  if (normalized.length <= limit) {
    return normalized.join("、");
  }
  return `${normalized.slice(0, limit).join("、")} 等 ${normalized.length} 人`;
}

export function paperCitationContext(
  paper: Paper,
  authorLimit = 3,
): string | null {
  const parts = [
    formatAuthors(paper.authors, authorLimit),
    hasText(paper.venue) ? paper.venue.trim() : null,
    paper.year === null ? null : String(paper.year),
  ].filter((part): part is string => Boolean(part));
  return parts.length > 0 ? parts.join(" · ") : null;
}

export function doiUrl(doi: string): string {
  const normalized = doi.replace(/^https?:\/\/doi\.org\//i, "");
  return `https://doi.org/${encodeURI(normalized)}`;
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

export function paperMetadataMissingFields(
  paper: Paper,
): MetadataFieldKey[] {
  return PAPER_METADATA_FIELDS.filter(
    ({ key }) => !metadataFieldAvailable(paper, key),
  ).map(({ key }) => key);
}

export function paperMetadataComplete(paper: Paper): boolean {
  return paperMetadataMissingFields(paper).length === 0;
}

function metadataFieldAvailable(
  paper: Paper,
  key: MetadataFieldKey,
): boolean {
  if (paper.metadata_completeness?.[key] === false) {
    return false;
  }
  if (key === "authors") {
    return paper.authors.some((author) => Boolean(author.trim()));
  }
  if (key === "abstract") {
    return hasText(paper.abstract);
  }
  if (key === "doi") {
    return hasText(paper.doi);
  }
  if (key === "venue") {
    return hasText(paper.venue);
  }
  return paper.year !== null && Number.isFinite(paper.year);
}

function hasText(value: string | null | undefined): value is string {
  return Boolean(value?.trim());
}

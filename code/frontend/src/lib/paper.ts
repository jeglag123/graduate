import { sourceShortLabel } from "./sources";
import type { Author, Paper, Venue } from "../types/api";

export type MetadataFieldKey =
  | "authors"
  | "abstract"
  | "doi"
  | "venue"
  | "year";

export type PaperCompletenessFilter =
  | "all"
  | "complete"
  | "partial";

export type PaperSortOption =
  | "citations_desc"
  | "year_desc"
  | "completeness_desc"
  | "title_asc";

export interface PaperFilterOptions {
  query?: string;
  year?: number | null;
  source?: string | null;
  minCitations?: number;
  completeness?: PaperCompletenessFilter;
  sort?: PaperSortOption;
  entityPaperIds?: readonly string[] | null;
}

export interface PaperRank {
  id: string;
  label: string;
  paperIds: string[];
  paperCount: number;
  averageCitationCount: number;
}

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

export function sortPapersByCitations(papers: Paper[]): Paper[] {
  return [...papers].sort(
    (left, right) =>
      numericCitations(right) - numericCitations(left) ||
      left.title.localeCompare(right.title) ||
      left.paper_id.localeCompare(right.paper_id),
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

export function paperSearchText(paper: Paper): string {
  return [
    paper.title,
    paper.doi ?? "",
    paper.venue ?? "",
    paper.year === null ? "" : String(paper.year),
    ...paper.authors,
    ...paper.keywords,
    ...paper.source,
  ]
    .join(" ")
    .toLocaleLowerCase();
}

export function filterAndSortPapers(
  papers: Paper[],
  options: PaperFilterOptions = {},
): Paper[] {
  const query = options.query?.trim().toLocaleLowerCase() ?? "";
  const source = options.source?.trim().toLocaleLowerCase() ?? "";
  const minCitations = Number.isFinite(options.minCitations)
    ? Math.max(0, Number(options.minCitations))
    : 0;
  const completeness = options.completeness ?? "all";
  const entityPaperIds = options.entityPaperIds
    ? new Set(options.entityPaperIds)
    : null;

  const filtered = papers.filter((paper) => {
    if (query && !paperSearchText(paper).includes(query)) {
      return false;
    }
    if (options.year !== null && options.year !== undefined) {
      if (paper.year !== options.year) {
        return false;
      }
    }
    if (
      source &&
      !paper.source.some(
        (paperSource) => paperSource.toLocaleLowerCase() === source,
      )
    ) {
      return false;
    }
    if (numericCitations(paper) < minCitations) {
      return false;
    }
    if (completeness === "complete" && !paperMetadataComplete(paper)) {
      return false;
    }
    if (completeness === "partial" && paperMetadataComplete(paper)) {
      return false;
    }
    if (entityPaperIds && !entityPaperIds.has(paper.paper_id)) {
      return false;
    }
    return true;
  });

  return filtered.sort((left, right) =>
    comparePapers(left, right, options.sort ?? "citations_desc"),
  );
}

export function buildAuthorRankings(
  papers: Paper[],
  authors: Author[],
  limit = 5,
): PaperRank[] {
  return buildEntityRankings(
    papers,
    authors.map((author) => ({
      id: author.author_id,
      label: author.name,
      paperIds: author.paper_ids,
    })),
    limit,
  );
}

export function buildVenueRankings(
  papers: Paper[],
  venues: Venue[],
  limit = 5,
): PaperRank[] {
  return buildEntityRankings(
    papers,
    venues.map((venue) => ({
      id: venue.venue_id,
      label: venue.name,
      paperIds: venue.paper_ids,
    })),
    limit,
  );
}

function buildEntityRankings(
  papers: Paper[],
  entities: Array<{
    id: string;
    label: string;
    paperIds: string[];
  }>,
  limit: number,
): PaperRank[] {
  const paperIndex = indexPapers(papers);
  const rankings: PaperRank[] = [];
  for (const entity of entities) {
    const label = entity.label.trim();
    if (!label) {
      continue;
    }
    const paperIds = [...new Set(entity.paperIds)].filter((paperId) =>
      paperIndex.has(paperId),
    );
    if (paperIds.length === 0) {
      continue;
    }
    const citations = paperIds.reduce(
      (total, paperId) =>
        total + numericCitations(paperIndex.get(paperId)),
      0,
    );
    rankings.push({
      id: entity.id,
      label,
      paperIds,
      paperCount: paperIds.length,
      averageCitationCount: citations / paperIds.length,
    });
  }
  return rankings
    .sort(
      (left, right) =>
        right.paperCount - left.paperCount ||
        right.averageCitationCount - left.averageCitationCount ||
        left.label.localeCompare(right.label) ||
        left.id.localeCompare(right.id),
    )
    .slice(0, Math.max(0, limit));
}

function comparePapers(
  left: Paper,
  right: Paper,
  sort: PaperSortOption,
): number {
  if (sort === "year_desc") {
    return (
      numericYear(right) - numericYear(left) ||
      numericCitations(right) - numericCitations(left) ||
      comparePaperIdentity(left, right)
    );
  }
  if (sort === "completeness_desc") {
    return (
      paperMetadataMissingFields(left).length -
        paperMetadataMissingFields(right).length ||
      numericCitations(right) - numericCitations(left) ||
      numericYear(right) - numericYear(left) ||
      comparePaperIdentity(left, right)
    );
  }
  if (sort === "title_asc") {
    return comparePaperIdentity(left, right);
  }
  return (
    numericCitations(right) - numericCitations(left) ||
    numericYear(right) - numericYear(left) ||
    comparePaperIdentity(left, right)
  );
}

function comparePaperIdentity(left: Paper, right: Paper): number {
  return (
    left.title.localeCompare(right.title) ||
    left.paper_id.localeCompare(right.paper_id)
  );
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

function numericCitations(paper: Paper | undefined): number {
  const value = Number(paper?.citation_count);
  return Number.isFinite(value) ? value : 0;
}

function numericYear(paper: Paper): number {
  return paper.year === null ? Number.NEGATIVE_INFINITY : paper.year;
}

function hasText(value: string | null | undefined): value is string {
  return Boolean(value?.trim());
}

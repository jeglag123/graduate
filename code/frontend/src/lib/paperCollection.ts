import {
  paperMetadataComplete,
  paperMetadataMissingFields,
} from "./paperMetadata";
import type { Author, Paper, Venue } from "../types/api";

export type PaperCompletenessFilter =
  | "all"
  | "complete"
  | "partial";

export type PaperSortOption =
  | "citations_desc"
  | "year_desc"
  | "completeness_desc"
  | "title_asc"
  | "direction_relevance";

export interface PaperFilterOptions {
  query?: string;
  year?: number | null;
  source?: string | null;
  minCitations?: number;
  completeness?: PaperCompletenessFilter;
  sort?: PaperSortOption;
  entityPaperIds?: readonly string[] | null;
  directionOrder?: ReadonlyMap<string, number> | null;
}

export interface PaperRank {
  id: string;
  label: string;
  paperIds: string[];
  paperCount: number;
  averageCitationCount: number;
  uncertain?: boolean;
  affiliations?: string[];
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
  const directionOrder = options.directionOrder ?? null;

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
    if (
      options.sort === "direction_relevance" &&
      directionOrder &&
      !directionOrder.has(paper.paper_id)
    ) {
      return false;
    }
    return true;
  });

  return filtered.sort((left, right) =>
    comparePapers(
      left,
      right,
      options.sort ?? "citations_desc",
      directionOrder,
    ),
  );
}

export function buildAuthorRankings(
  papers: Paper[],
  authors: Author[],
  limit = 5,
): PaperRank[] {
  const returnedPaperIds = new Set(papers.map((paper) => paper.paper_id));
  const eligible = authors.filter((author) =>
    author.paper_ids.some((paperId) => returnedPaperIds.has(paperId)),
  );
  const parent = eligible.map((_author, index) => index);

  function find(index: number): number {
    let current = index;
    while (parent[current] !== current) {
      parent[current] = parent[parent[current]];
      current = parent[current];
    }
    return current;
  }

  function union(left: number, right: number): void {
    const leftRoot = find(left);
    const rightRoot = find(right);
    if (leftRoot !== rightRoot) {
      parent[Math.max(leftRoot, rightRoot)] = Math.min(
        leftRoot,
        rightRoot,
      );
    }
  }

  const indexById = new Map(
    eligible.map((author, index) => [author.author_id, index]),
  );
  for (let index = 0; index < eligible.length; index += 1) {
    const author = eligible[index];
    for (const suspectedId of author.suspected_author_ids) {
      const suspectedIndex = indexById.get(suspectedId);
      if (suspectedIndex !== undefined) {
        union(index, suspectedIndex);
      }
    }
    for (
      let otherIndex = index + 1;
      otherIndex < eligible.length;
      otherIndex += 1
    ) {
      const other = eligible[otherIndex];
      if (
        normalizedName(author.name) === normalizedName(other.name) &&
        (!author.affiliation || !other.affiliation)
      ) {
        union(index, otherIndex);
      }
    }
  }

  const groups = new Map<number, Author[]>();
  eligible.forEach((author, index) => {
    const root = find(index);
    groups.set(root, [...(groups.get(root) ?? []), author]);
  });
  const entities = [...groups.values()].map((group) => {
    const names = uniqueNonEmpty(group.map((author) => author.name));
    const affiliations = uniqueNonEmpty(
      group.map((author) => author.affiliation ?? ""),
    );
    const uncertain = group.length > 1;
    return {
      id: group
        .map((author) => author.author_id)
        .sort()
        .join("|"),
      label: uncertain
        ? `${names.join(" / ")}（身份待核验）`
        : (names[0] ?? ""),
      paperIds: group.flatMap((author) => author.paper_ids),
      uncertain,
      affiliations,
    };
  });
  return buildEntityRankings(
    papers,
    entities,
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

function paperSearchText(paper: Paper): string {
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

function buildEntityRankings(
  papers: Paper[],
  entities: Array<{
    id: string;
    label: string;
    paperIds: string[];
    uncertain?: boolean;
    affiliations?: string[];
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
      uncertain: Boolean(entity.uncertain),
      affiliations: [...(entity.affiliations ?? [])],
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

function normalizedName(value: string): string {
  return value.trim().toLocaleLowerCase().replace(/\s+/g, " ");
}

function uniqueNonEmpty(values: string[]): string[] {
  return [...new Set(values.map((value) => value.trim()).filter(Boolean))];
}

function comparePapers(
  left: Paper,
  right: Paper,
  sort: PaperSortOption,
  directionOrder: ReadonlyMap<string, number> | null,
): number {
  if (sort === "direction_relevance" && directionOrder) {
    return (
      (directionOrder.get(left.paper_id) ?? Number.MAX_SAFE_INTEGER) -
        (directionOrder.get(right.paper_id) ?? Number.MAX_SAFE_INTEGER) ||
      comparePaperIdentity(left, right)
    );
  }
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

function numericCitations(paper: Paper | undefined): number {
  const value = Number(paper?.citation_count);
  return Number.isFinite(value) ? value : 0;
}

function numericYear(paper: Paper): number {
  return paper.year === null ? Number.NEGATIVE_INFINITY : paper.year;
}

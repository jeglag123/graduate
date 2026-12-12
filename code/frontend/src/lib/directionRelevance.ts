import type { DirectionPaperScope } from "./directionScope";
import type {
  DirectionRecommendation,
  GraphTable,
  Paper,
} from "../types/api";

export const DIRECTION_RELEVANCE_WEIGHTS = {
  keyword_overlap: 0.3,
  title_abstract: 0.15,
  graph_adjacency: 0.15,
  citation_support: 0.15,
  year_recency: 0.1,
  metadata_completeness: 0.15,
} as const;

export interface DirectionRelevanceComponents {
  keywordOverlap: number;
  titleAbstract: number;
  graphAdjacency: number;
  citationSupport: number;
  yearRecency: number;
  metadataCompleteness: number;
  citationCount: number;
  directCitationLinks: number;
}

export interface RankedDirectionPaper {
  paper: Paper;
  score: number;
  matchedKeywords: string[];
  matchedTextKeywords: string[];
  adjacentTerms: string[];
  reason: string;
  components: DirectionRelevanceComponents;
}

export function rankDirectionPapers({
  papers,
  scope,
  direction,
  query,
  keywordGraph,
  citationGraph,
}: {
  papers: readonly Paper[];
  scope: DirectionPaperScope;
  direction: DirectionRecommendation;
  query: {
    start_year: number;
    end_year: number;
  };
  keywordGraph: GraphTable;
  citationGraph: GraphTable;
}): RankedDirectionPaper[] {
  const scopeIds = new Set(scope.paperIds);
  const candidates = deduplicatePapers(
    papers.filter(
      (paper) =>
        scopeIds.size === 0 || scopeIds.has(paper.paper_id),
    ),
  );
  const directionTerms = normalizedTerms(direction.keywords);
  const neighbors = graphNeighbors(keywordGraph);
  const representativeIds = new Set(
    direction.representative_paper_ids,
  );
  const citationDegrees = graphDegrees(citationGraph);
  const maxCitationSupport = Math.max(
    0,
    ...candidates.map((paper) =>
      paperCitationSupport(paper, citationDegrees),
    ),
  );
  const maxYear = Math.max(
    query.end_year,
    ...candidates.map((paper) => paper.year ?? 0),
  );

  return candidates
    .map((paper) => {
      const paperTermKeys = paperTerms(paper);
      const matchedKeywords = direction.keywords.filter((term) =>
        paperTermKeys.has(normalizeTerm(term)),
      );
      const matchedTextKeywords = direction.keywords.filter((term) =>
        textIncludesTerm(paper, term),
      );
      const adjacentTerms = adjacencyPairs(
        paperTermKeys,
        direction.keywords,
        neighbors,
      );
      const citationCount = paperCitationSupport(
        paper,
        citationDegrees,
      );
      const directCitationLinks = directLinks(
        citationGraph,
        paper.paper_id,
        representativeIds,
      );
      const keywordOverlap = ratio(
        matchedKeywords.length,
        directionTerms.size,
      );
      const titleAbstract = ratio(
        matchedTextKeywords.length,
        directionTerms.size,
      );
      const graphAdjacency = ratio(
        adjacentTerms.length,
        directionTerms.size,
      );
      const citationSupport =
        maxCitationSupport > 0
          ? citationCount / maxCitationSupport
          : 0;
      const yearRecency = recency(paper.year, maxYear);
      const metadataCompleteness = metadataScore(paper);
      const score = round(
        DIRECTION_RELEVANCE_WEIGHTS.keyword_overlap *
          keywordOverlap +
          DIRECTION_RELEVANCE_WEIGHTS.title_abstract *
            titleAbstract +
          DIRECTION_RELEVANCE_WEIGHTS.graph_adjacency *
            graphAdjacency +
          DIRECTION_RELEVANCE_WEIGHTS.citation_support *
            citationSupport +
          DIRECTION_RELEVANCE_WEIGHTS.year_recency * yearRecency +
          DIRECTION_RELEVANCE_WEIGHTS.metadata_completeness *
            metadataCompleteness,
      );
      const components: DirectionRelevanceComponents = {
        keywordOverlap: round(keywordOverlap),
        titleAbstract: round(titleAbstract),
        graphAdjacency: round(graphAdjacency),
        citationSupport: round(citationSupport),
        yearRecency: round(yearRecency),
        metadataCompleteness: round(metadataCompleteness),
        citationCount,
        directCitationLinks,
      };
      return {
        paper,
        score,
        matchedKeywords,
        matchedTextKeywords,
        adjacentTerms,
        reason: relevanceReason(
          paper,
          matchedKeywords,
          matchedTextKeywords,
          adjacentTerms,
          citationCount,
          directCitationLinks,
          metadataCompleteness,
        ),
        components,
      };
    })
    .sort(compareRankedPapers);
}

export function directionRelevanceOrder(
  ranked: readonly RankedDirectionPaper[],
): Map<string, number> {
  return new Map(
    ranked.map((item, index) => [item.paper.paper_id, index]),
  );
}

function deduplicatePapers(papers: readonly Paper[]): Paper[] {
  const selected = new Map<string, Paper>();
  for (const paper of [...papers].sort(comparePaperIdentity)) {
    const key =
      canonicalDoi(paper.doi) ?? `paper:${paper.paper_id}`;
    const current = selected.get(key);
    if (
      !current ||
      compareDuplicateQuality(paper, current) > 0
    ) {
      selected.set(key, paper);
    }
  }
  return [...selected.values()];
}

function graphNeighbors(graph: GraphTable): Map<string, Set<string>> {
  const labels = new Map(
    graph.nodes.map((node) => [
      node.node_id || node.id || "",
      normalizeTerm(
        String(node.term ?? node.label ?? node.node_id ?? node.id ?? ""),
      ),
    ]),
  );
  const neighbors = new Map<string, Set<string>>();
  for (const edge of graph.edges) {
    const source = labels.get(edge.source) ?? normalizeTerm(edge.source);
    const target = labels.get(edge.target) ?? normalizeTerm(edge.target);
    if (!source || !target || source === target) {
      continue;
    }
    addNeighbor(neighbors, source, target);
    addNeighbor(neighbors, target, source);
  }
  return neighbors;
}

function graphDegrees(graph: GraphTable): Map<string, number> {
  const degrees = new Map<string, number>();
  for (const edge of graph.edges) {
    degrees.set(edge.source, (degrees.get(edge.source) ?? 0) + 1);
    degrees.set(edge.target, (degrees.get(edge.target) ?? 0) + 1);
  }
  return degrees;
}

function adjacencyPairs(
  paperTerms: Set<string>,
  directionKeywords: readonly string[],
  neighbors: Map<string, Set<string>>,
): string[] {
  const pairs: string[] = [];
  for (const paperTerm of [...paperTerms].sort(compareText)) {
    for (const directionTerm of directionKeywords) {
      const normalizedDirection = normalizeTerm(directionTerm);
      if (
        paperTerm !== normalizedDirection &&
        neighbors
          .get(normalizedDirection)
          ?.has(paperTerm)
      ) {
        pairs.push(`${paperTerm}→${normalizedDirection}`);
      }
    }
  }
  return [...new Set(pairs)];
}

function directLinks(
  graph: GraphTable,
  paperId: string,
  representativeIds: Set<string>,
): number {
  return graph.edges.filter(
    (edge) =>
      (edge.source === paperId &&
        representativeIds.has(edge.target)) ||
      (edge.target === paperId &&
        representativeIds.has(edge.source)),
  ).length;
}

function paperCitationSupport(
  paper: Paper,
  degrees: Map<string, number>,
): number {
  return Math.max(
    finiteNonNegative(paper.citation_count),
    degrees.get(paper.paper_id) ?? 0,
  );
}

function paperTerms(paper: Paper): Set<string> {
  return new Set(
    paper.keywords
      .map(normalizeTerm)
      .filter((term): term is string => Boolean(term)),
  );
}

function textIncludesTerm(paper: Paper, term: string): boolean {
  const normalized = normalizeTerm(term);
  if (!normalized) {
    return false;
  }
  const body = normalizeTerm(
    `${paper.title} ${paper.abstract ?? ""}`,
  );
  return body.includes(normalized);
}

function metadataScore(paper: Paper): number {
  const checks = [
    paper.authors.some((author) => Boolean(author.trim())),
    Boolean(paper.abstract?.trim()),
    Boolean(paper.doi?.trim()),
    Boolean(paper.venue?.trim()),
    paper.year !== null && Number.isFinite(paper.year),
    paper.keywords.some((keyword) => Boolean(keyword.trim())),
  ];
  return checks.filter(Boolean).length / checks.length;
}

function relevanceReason(
  paper: Paper,
  matchedKeywords: readonly string[],
  matchedTextKeywords: readonly string[],
  adjacentTerms: readonly string[],
  citationCount: number,
  directCitationLinks: number,
  metadataCompleteness: number,
): string {
  const parts: string[] = [];
  if (matchedKeywords.length > 0) {
    parts.push(`关键词命中：${matchedKeywords.join("、")}`);
  } else {
    parts.push("未命中方向关键词");
  }
  if (matchedTextKeywords.length > 0) {
    parts.push(`题名/摘要命中：${matchedTextKeywords.join("、")}`);
  }
  if (adjacentTerms.length > 0) {
    parts.push(`图邻接：${adjacentTerms.join("、")}`);
  }
  parts.push(`引用支持 ${citationCount}`);
  if (directCitationLinks > 0) {
    parts.push(`与代表论文直接相连 ${directCitationLinks} 条`);
  }
  if (paper.year !== null) {
    parts.push(`${paper.year} 年`);
  }
  parts.push(
    `元数据完整 ${Math.round(metadataCompleteness * 6)}/6`,
  );
  return `${parts.join("；")}。`;
}

function compareRankedPapers(
  left: RankedDirectionPaper,
  right: RankedDirectionPaper,
): number {
  return (
    right.score - left.score ||
    right.matchedKeywords.length - left.matchedKeywords.length ||
    right.components.graphAdjacency -
      left.components.graphAdjacency ||
    right.components.citationCount - left.components.citationCount ||
    numericYear(right.paper) - numericYear(left.paper) ||
    right.components.metadataCompleteness -
      left.components.metadataCompleteness ||
    comparePaperIdentity(left.paper, right.paper)
  );
}

function compareDuplicateQuality(left: Paper, right: Paper): number {
  return (
    metadataScore(left) - metadataScore(right) ||
    numericCitations(left) - numericCitations(right) ||
    numericYear(left) - numericYear(right) ||
    -comparePaperIdentity(left, right)
  );
}

function comparePaperIdentity(left: Paper, right: Paper): number {
  return (
    left.title.localeCompare(right.title) ||
    left.paper_id.localeCompare(right.paper_id)
  );
}

function canonicalDoi(value: string | null): string | null {
  const normalized = value?.trim().toLowerCase() ?? "";
  return normalized
    .replace(/^https?:\/\/(?:dx\.)?doi\.org\//, "")
    .replace(/^doi:/, "") || null;
}

function normalizedTerms(values: readonly string[]): Set<string> {
  return new Set(
    values.map(normalizeTerm).filter((term): term is string => Boolean(term)),
  );
}

function normalizeTerm(value: string): string {
  return value
    .trim()
    .toLocaleLowerCase()
    .replace(/[_-]+/g, " ")
    .replace(/[^\p{L}\p{N}\s]+/gu, " ")
    .replace(/\s+/g, " ")
    .trim();
}

function recency(year: number | null, maxYear: number): number {
  if (year === null || !Number.isFinite(year)) {
    return 0;
  }
  const distance = Math.max(0, maxYear - year);
  return Math.max(0, 1 - Math.min(distance, 5) / 5);
}

function addNeighbor(
  neighbors: Map<string, Set<string>>,
  source: string,
  target: string,
): void {
  const current = neighbors.get(source) ?? new Set<string>();
  current.add(target);
  neighbors.set(source, current);
}

function ratio(value: number, total: number): number {
  return total > 0 ? Math.min(1, value / total) : 0;
}

function numericYear(paper: Paper): number {
  return paper.year ?? Number.NEGATIVE_INFINITY;
}

function numericCitations(paper: Paper): number {
  return finiteNonNegative(paper.citation_count);
}

function finiteNonNegative(value: unknown): number {
  const numeric = Number(value);
  return Number.isFinite(numeric) && numeric >= 0 ? numeric : 0;
}

function round(value: number): number {
  return Math.round(Math.max(0, Math.min(1, value)) * 1_000_000) /
    1_000_000;
}

function compareText(left: string, right: string): number {
  return left.localeCompare(right);
}

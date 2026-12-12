import type { DirectionRecommendation } from "../types/api";

export interface DirectionPaperScope {
  directionId: string;
  label: string;
  paperIds: string[];
  keywords: string[];
}

export function buildDirectionPaperScope(
  direction: DirectionRecommendation,
): DirectionPaperScope {
  const paperIds = [
    ...direction.representative_paper_ids,
    ...direction.related_papers.map((paper) => paper.paper_id),
  ];
  return {
    directionId: direction.direction_id,
    label: direction.title,
    paperIds: [...new Set(paperIds)].sort((left, right) =>
      left.localeCompare(right),
    ),
    keywords: [...new Set(direction.keywords)],
  };
}

export function directionAnchorId(directionId: string): string {
  return `direction-${directionId.replace(
    /[^a-zA-Z0-9_-]+/g,
    "-",
  )}`;
}

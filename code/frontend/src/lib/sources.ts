import type { DisplaySourceId, SourceId } from "../types/api";

export interface SourceDefinition {
  id: DisplaySourceId;
  label: string;
  shortLabel: string;
  description: string;
}

export type ActiveSourceDefinition = SourceDefinition & {
  id: SourceId;
};

export const SOURCE_DEFINITIONS: ActiveSourceDefinition[] = [
  {
    id: "crossref",
    label: "Crossref",
    shortLabel: "Crossref",
    description: "DOI 与出版元数据",
  },
  {
    id: "openalex",
    label: "OpenAlex",
    shortLabel: "OpenAlex",
    description: "开放学术图谱与引用",
  },
  {
    id: "arxiv",
    label: "arXiv",
    shortLabel: "arXiv",
    description: "预印本与最新进展",
  },
];

const SOURCE_MAP = new Map(
  SOURCE_DEFINITIONS.map((source) => [source.id, source]),
);
const RETIRED_SOURCE: SourceDefinition = {
  id: "semantic_scholar",
  label: "已停用来源（历史记录）",
  shortLabel: "已停用",
  description: "仅保留历史记录",
};

export function isRetiredSource(
  source: DisplaySourceId | string,
): boolean {
  return source === "semantic_scholar";
}

export function getSourceDefinition(
  source: DisplaySourceId,
): SourceDefinition {
  if (isRetiredSource(source)) {
    return RETIRED_SOURCE;
  }
  return SOURCE_MAP.get(source as SourceId) ?? SOURCE_DEFINITIONS[0];
}

export function sourceLabel(source: string): string {
  if (isRetiredSource(source)) {
    return RETIRED_SOURCE.label;
  }
  return SOURCE_MAP.get(source as SourceId)?.label ?? source;
}

export function sourceShortLabel(source: string): string {
  if (isRetiredSource(source)) {
    return RETIRED_SOURCE.shortLabel;
  }
  return SOURCE_MAP.get(source as SourceId)?.shortLabel ?? source;
}

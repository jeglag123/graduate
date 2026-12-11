import type { SourceId } from "../types/api";

export interface SourceDefinition {
  id: SourceId;
  label: string;
  shortLabel: string;
  description: string;
}

export const SOURCE_DEFINITIONS: SourceDefinition[] = [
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
    id: "semantic_scholar",
    label: "Semantic Scholar",
    shortLabel: "S2",
    description: "相关度检索与被引信息",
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

export function getSourceDefinition(source: SourceId): SourceDefinition {
  return SOURCE_MAP.get(source) ?? SOURCE_DEFINITIONS[0];
}

export function sourceLabel(source: string): string {
  return SOURCE_MAP.get(source as SourceId)?.label ?? source;
}

export function sourceShortLabel(source: string): string {
  return SOURCE_MAP.get(source as SourceId)?.shortLabel ?? source;
}

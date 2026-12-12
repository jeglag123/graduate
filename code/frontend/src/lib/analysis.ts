import type {
  GraphEdge,
  GraphNode,
  GraphTable,
  Keyword,
  Paper,
  Suggestion,
  TrendData,
} from "../types/api";
import { selectNetworkEdges } from "../charts/network/networkSelection";

export type TrendCategory =
  | "emerging"
  | "rising"
  | "stable"
  | "declining"
  | "insufficient"
  | "unclassified";

export interface TrendSeriesPoint {
  year: number;
  paperCount: number | null;
}

export interface KeywordMetric {
  term: string;
  frequency: number;
  centrality: number;
  degree: number;
  paperCount: number;
  category: TrendCategory;
  growthRate: number | null;
  comparisonWindow: string;
}

export interface TopicComponent {
  key: "frequency" | "growth" | "centrality" | "citation";
  label: string;
  value: number;
  weight: number;
  contribution: number;
}

export interface FilteredGraph {
  nodes: GraphNode[];
  edges: GraphEdge[];
  stats: {
    candidateEdgeCount: number;
    visibleEdgeCount: number;
    hiddenEdgeCount: number;
    visibleWeightFloor: number | null;
  };
}

export const TREND_CATEGORY_LABELS: Record<TrendCategory, string> = {
  emerging: "新兴",
  rising: "上升",
  stable: "稳定",
  declining: "下降",
  insufficient: "数据不足",
  unclassified: "未分类",
};

const TOPIC_COMPONENT_LABELS: Record<
  TopicComponent["key"],
  string
> = {
  frequency: "频次信号",
  growth: "增长信号",
  centrality: "中心性信号",
  citation: "引用信号",
};

export function buildTrendSeries(
  trend: TrendData,
  startYear: number,
  endYear: number,
): TrendSeriesPoint[] {
  const observed = new Map(
    trend.papers_by_year.map((item) => [item.year, item.count]),
  );
  const points: TrendSeriesPoint[] = [];
  for (let year = startYear; year <= endYear; year += 1) {
    points.push({
      year,
      paperCount: observed.has(year) ? (observed.get(year) ?? 0) : null,
    });
  }
  return points;
}

export function classifyKeyword(
  trend: TrendData,
  term: string,
): TrendCategory {
  if (trend.emerging_keywords.includes(term)) {
    return "emerging";
  }
  if (trend.rising_keywords.includes(term)) {
    return "rising";
  }
  if (trend.declining_keywords.includes(term)) {
    return "declining";
  }
  if (trend.stable_keywords.includes(term)) {
    return "stable";
  }
  if (trend.insufficient_data_keywords.includes(term)) {
    return "insufficient";
  }
  return "unclassified";
}

export function buildKeywordMetrics(
  keywords: Keyword[],
  graph: GraphTable,
  trend: TrendData,
): KeywordMetric[] {
  const nodesByTerm = new Map<string, GraphNode>();
  for (const node of graph.nodes) {
    nodesByTerm.set(graphNodeLabel(node), node);
  }
  const windows = new Map(
    trend.comparison_windows.map((window) => [
      window.term,
      `${window.start_year}-${window.end_year}`,
    ]),
  );

  return keywords
    .map((keyword) => {
      const node = nodesByTerm.get(keyword.term);
      const frequency = keyword.frequency_by_year.reduce(
        (total, item) => total + item.count,
        0,
      );
      return {
        term: keyword.term,
        frequency,
        centrality: numeric(node?.degree_centrality),
        degree: numeric(node?.degree),
        paperCount: new Set(keyword.paper_ids).size,
        category: classifyKeyword(trend, keyword.term),
        growthRate:
          keyword.growth_rate ??
          trend.growth_rates[keyword.term] ??
          null,
        comparisonWindow: windows.get(keyword.term) ?? "—",
      };
    })
    .sort(
      (left, right) =>
        right.frequency - left.frequency ||
        right.centrality - left.centrality ||
        left.term.localeCompare(right.term),
    );
}

export function filterGraph(
  graph: GraphTable,
  options: {
    maxNodes: number;
    maxEdges?: number;
    allowedTerms?: Set<string>;
  },
): FilteredGraph {
  const nodes = [...graph.nodes]
    .filter((node) => {
      if (!options.allowedTerms) {
        return true;
      }
      return options.allowedTerms.has(graphNodeLabel(node));
    })
    .sort(
      (left, right) =>
        numeric(right.degree) - numeric(left.degree) ||
        graphNodeLabel(left).localeCompare(graphNodeLabel(right)),
    )
    .slice(0, options.maxNodes);
  const visible = new Set(nodes.map(graphNodeId));
  const candidateEdges = graph.edges.filter(
    (edge) => visible.has(edge.source) && visible.has(edge.target),
  );
  const edgeSelection = selectNetworkEdges(
    nodes,
    candidateEdges,
    options.maxEdges ?? Number.MAX_SAFE_INTEGER,
  );
  return {
    nodes,
    edges: edgeSelection.edges,
    stats: {
      candidateEdgeCount: candidateEdges.length,
      visibleEdgeCount: edgeSelection.edges.length,
      hiddenEdgeCount: edgeSelection.hiddenCount,
      visibleWeightFloor: edgeSelection.visibleWeightFloor,
    },
  };
}

export function buildTopicComponents(
  suggestion: Suggestion,
): TopicComponent[] {
  const keys: TopicComponent["key"][] = [
    "frequency",
    "growth",
    "centrality",
    "citation",
  ];
  return keys.map((key) => {
    const value = numeric(suggestion.score_components?.[key]);
    const weight = numeric(suggestion.score_weights?.[key]);
    return {
      key,
      label: TOPIC_COMPONENT_LABELS[key],
      value,
      weight,
      contribution: value * weight,
    };
  });
}

export function representativePapers(
  suggestion: Suggestion,
  paperIndex: Map<string, Paper>,
): Paper[] {
  return suggestion.representative_paper_ids
    .map((paperId) => paperIndex.get(paperId))
    .filter((paper): paper is Paper => Boolean(paper));
}

export function graphNodeId(node: GraphNode): string {
  return node.node_id || node.id || "";
}

export function graphNodeLabel(node: GraphNode): string {
  return String(
    node.term ??
      node.label ??
      node.node_id ??
      node.id ??
      "未命名节点",
  );
}

function numeric(value: unknown): number {
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : 0;
}

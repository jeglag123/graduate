import { useId, useMemo, useState } from "react";

import { usePrefersReducedMotion } from "../hooks/usePrefersReducedMotion";
import { useMediaQuery } from "../hooks/useMediaQuery";
import type { GraphEdge, GraphNode } from "../types/api";
import {
  CHART_COLORS,
  KEYWORD_CATEGORY_COLORS,
} from "./chartTokens";
import { NetworkEdges } from "./network/NetworkEdges";
import { NetworkLegend } from "./network/NetworkLegend";
import { layoutNetwork } from "./network/networkLayout";
import { NetworkNodes } from "./network/NetworkNodes";
import { adjacentNodeIds } from "./network/networkSelection";
import type {
  NetworkLegendItem,
  NetworkVariant,
} from "./network/networkTypes";

interface NetworkGraphProps {
  nodes: GraphNode[];
  edges: GraphEdge[];
  selectedId: string | null;
  onSelect: (node: GraphNode) => void;
  directed?: boolean;
  ariaLabel: string;
  labelForNode?: (node: GraphNode) => string;
  variant?: NetworkVariant;
  colorForNode?: (node: GraphNode) => string;
  legendItems?: NetworkLegendItem[];
  totalEdgeCount?: number;
}

const KEYWORD_LEGEND: NetworkLegendItem[] = [
  { label: "新兴", color: KEYWORD_CATEGORY_COLORS.emerging },
  { label: "上升", color: KEYWORD_CATEGORY_COLORS.rising },
  { label: "稳定", color: KEYWORD_CATEGORY_COLORS.stable },
  { label: "下降", color: KEYWORD_CATEGORY_COLORS.declining },
  { label: "数据不足", color: KEYWORD_CATEGORY_COLORS.insufficient },
];

export function NetworkGraph({
  nodes,
  edges,
  selectedId,
  onSelect,
  directed = false,
  ariaLabel,
  labelForNode,
  variant = "keyword",
  colorForNode,
  legendItems,
  totalEdgeCount,
}: NetworkGraphProps) {
  const titleId = `network-help-${useId().replace(/:/g, "")}`;
  const markerId = `arrow-${useId().replace(/:/g, "")}`;
  const reducedMotion = usePrefersReducedMotion();
  const compact = useMediaQuery("(max-width: 639px)");
  const [hoveredId, setHoveredId] = useState<string | null>(null);
  const focusId = hoveredId ?? selectedId;
  const layout = useMemo(
    () => layoutNetwork({ nodes, edges, variant, labelForNode, compact }),
    [nodes, edges, variant, labelForNode, compact],
  );
  const adjacent = useMemo(
    () => adjacentNodeIds(focusId, edges),
    [focusId, edges],
  );
  const resolvedColor = colorForNode ?? (() => CHART_COLORS.accent);
  const resolvedLegend =
    legendItems ??
    (variant === "keyword"
      ? KEYWORD_LEGEND
      : [{ label: "论文节点", color: CHART_COLORS.citation }]);

  if (layout.nodes.length === 0) {
    return (
      <p className="px-3 py-8 text-center text-xs leading-5 text-ink-muted">
        当前筛选条件下没有可展示的网络节点。
      </p>
    );
  }

  return (
    <div
      className="min-w-0"
      data-reduced-motion={reducedMotion ? "true" : "false"}
    >
      <p id={titleId} className="sr-only">
        节点可用键盘选择；悬停或选择节点会突出相邻关系。完整数据见下方表格。
      </p>
      <svg
        viewBox={`0 0 ${layout.width} ${layout.height}`}
        className="network-canvas h-auto w-full"
        role="group"
        aria-label={ariaLabel}
        aria-describedby={titleId}
      >
        <defs>
          <marker
            id={markerId}
            viewBox="0 0 8 8"
            refX="7"
            refY="4"
            markerWidth="5"
            markerHeight="5"
            orient="auto-start-reverse"
          >
            <path
              d="M 0 0 L 8 4 L 0 8 z"
              fill={CHART_COLORS.edgeStrong}
            />
          </marker>
        </defs>
        <NetworkEdges
          nodes={layout.nodes}
          edges={edges}
          focusId={focusId}
          adjacent={adjacent}
          directed={directed}
          markerId={markerId}
        />
        <NetworkNodes
          nodes={layout.nodes}
          selectedId={selectedId}
          focusId={focusId}
          adjacent={adjacent}
          colorForNode={resolvedColor}
          onSelect={onSelect}
          onHover={setHoveredId}
        />
      </svg>
      <NetworkLegend
        items={resolvedLegend}
        variant={variant}
        visibleEdgeCount={edges.length}
        totalEdgeCount={totalEdgeCount ?? edges.length}
        hasSelfLoop={edges.some((edge) => edge.source === edge.target)}
      />
    </div>
  );
}

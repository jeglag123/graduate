import type { GraphEdge, GraphNode } from "../../types/api";

export interface NetworkEdgeSelection {
  edges: GraphEdge[];
  hiddenCount: number;
  visibleWeightFloor: number | null;
}

export function selectNetworkEdges(
  nodes: GraphNode[],
  edges: GraphEdge[],
  maxEdges: number,
): NetworkEdgeSelection {
  const nodeIds = new Set(nodes.map(nodeId));
  const limit = Math.max(0, Math.floor(maxEdges));
  const valid = edges
    .map((edge, index) => ({ edge, index }))
    .filter(
      ({ edge }) =>
        nodeIds.has(edge.source) && nodeIds.has(edge.target),
    )
    .sort(
      (left, right) =>
        edgeWeight(right.edge) - edgeWeight(left.edge) ||
        left.edge.source.localeCompare(right.edge.source) ||
        left.edge.target.localeCompare(right.edge.target) ||
        left.index - right.index,
    );
  const selected = valid.slice(0, limit).map(({ edge }) => edge);
  return {
    edges: selected,
    hiddenCount: Math.max(0, valid.length - selected.length),
    visibleWeightFloor:
      selected.length > 0
        ? Math.min(...selected.map(edgeWeight))
        : null,
  };
}

export function adjacentNodeIds(
  focusId: string | null | undefined,
  edges: GraphEdge[],
): Set<string> {
  if (!focusId) {
    return new Set();
  }
  const adjacent = new Set<string>([focusId]);
  for (const edge of edges) {
    if (edge.source === focusId) {
      adjacent.add(edge.target);
    }
    if (edge.target === focusId) {
      adjacent.add(edge.source);
    }
  }
  return adjacent;
}

export function edgeIsEmphasized(
  edge: GraphEdge,
  focusId: string | null | undefined,
  adjacent: Set<string>,
): boolean {
  if (!focusId) {
    return true;
  }
  return adjacent.has(edge.source) && adjacent.has(edge.target);
}

function edgeWeight(edge: GraphEdge): number {
  const value = Number(edge.weight);
  return Number.isFinite(value) ? value : 1;
}

function nodeId(node: GraphNode): string {
  return node.node_id || node.id || "";
}

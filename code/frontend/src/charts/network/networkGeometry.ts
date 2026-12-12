import { graphNodeId } from "../../lib/analysis";
import type { GraphEdge, GraphNode } from "../../types/api";
import type { NetworkVariant } from "./networkTypes";

export interface LayoutDimensions {
  width: number;
  height: number;
  marginX: number;
  marginY: number;
  radialX: number;
  radialY: number;
  labelWidth: number;
}

export type WeightedGraphEdge = GraphEdge & { weight: number };

const DESKTOP_DIMENSIONS: LayoutDimensions = {
  width: 720,
  height: 420,
  marginX: 58,
  marginY: 46,
  radialX: 245,
  radialY: 145,
  labelWidth: 150,
};

const COMPACT_DIMENSIONS: LayoutDimensions = {
  width: 420,
  height: 500,
  marginX: 34,
  marginY: 42,
  radialX: 132,
  radialY: 178,
  labelWidth: 108,
};

export const FIXED_TICKS: Record<NetworkVariant, number> = {
  keyword: 170,
  citation: 190,
};

export function layoutDimensions(compact: boolean): LayoutDimensions {
  return compact ? COMPACT_DIMENSIONS : DESKTOP_DIMENSIONS;
}

export function initialPositions(
  nodes: GraphNode[],
  edges: WeightedGraphEdge[],
  variant: NetworkVariant,
  dimensions: LayoutDimensions,
): Array<{ x: number; y: number }> {
  if (variant === "citation") {
    return citationPositions(nodes, edges, dimensions);
  }
  if (nodes.length === 1) {
    return [{ x: dimensions.width / 2, y: dimensions.height / 2 }];
  }
  const goldenAngle = Math.PI * (3 - Math.sqrt(5));
  return nodes.map((_node, index) => {
    const progress = (index + 0.65) / nodes.length;
    const radial = Math.sqrt(progress);
    const angle = index * goldenAngle;
    return {
      x:
        dimensions.width / 2 +
        Math.cos(angle) * radial * dimensions.radialX,
      y:
        dimensions.height / 2 +
        Math.sin(angle) * radial * dimensions.radialY,
    };
  });
}

export function radius(
  node: GraphNode,
  variant: NetworkVariant,
): number {
  const score = nodeScore(node, variant);
  return variant === "citation"
    ? 7 + Math.min(12, Math.sqrt(score) * 5)
    : 7 + Math.min(11, Math.sqrt(score) * 11);
}

export function nodeScore(
  node: GraphNode,
  variant: NetworkVariant,
): number {
  const degree = Math.max(0, Number(node.degree) || 0);
  const centrality = Math.max(0, Number(node.degree_centrality) || 0);
  const pagerank = Math.max(0, Number(node.pagerank) || 0);
  if (variant === "citation") {
    const incidents = Math.max(
      degree,
      Number(node.incident_citation_count) || 0,
    );
    return incidents * 1.4 + centrality * 2.5 + pagerank * 10;
  }
  return degree + centrality * 4 + pagerank * 8;
}

export function normalizeEdges(
  edges: GraphEdge[],
  visibleIds: Set<string>,
): WeightedGraphEdge[] {
  return edges
    .filter(
      (edge) =>
        visibleIds.has(edge.source) && visibleIds.has(edge.target),
    )
    .map((edge) => ({
      ...edge,
      weight: Number.isFinite(Number(edge.weight))
        ? Math.max(0.1, Number(edge.weight))
        : 1,
    }))
    .sort(
      (left, right) =>
        left.source.localeCompare(right.source) ||
        left.target.localeCompare(right.target),
    );
}

export function linkDistance(
  weight: number,
  variant: NetworkVariant,
): number {
  const base = variant === "citation" ? 92 : 74;
  return base - Math.min(22, Math.log2(weight + 1) * 5);
}

export function linkStrength(
  weight: number,
  variant: NetworkVariant,
): number {
  const base = variant === "citation" ? 0.16 : 0.12;
  return Math.min(0.68, base + Math.log2(weight + 1) * 0.045);
}

export function hashIds(
  ids: string[],
  variant: NetworkVariant,
): number {
  let hash = variant === "citation" ? 0x51ed270b : 0x1f123bb5;
  for (const id of ids) {
    for (const character of id) {
      hash ^= character.codePointAt(0) ?? 0;
      hash = Math.imul(hash, 0x5bd1e995);
      hash ^= hash >>> 15;
    }
  }
  return hash >>> 0;
}

export function seededRandom(seed: number): () => number {
  let value = seed || 0x6d2b79f5;
  return () => {
    value += 0x6d2b79f5;
    let mixed = value;
    mixed = Math.imul(mixed ^ (mixed >>> 15), mixed | 1);
    mixed ^= mixed + Math.imul(mixed ^ (mixed >>> 7), mixed | 61);
    return ((mixed ^ (mixed >>> 14)) >>> 0) / 4294967296;
  };
}

export function finite(
  value: number | undefined,
  fallback: number,
): number {
  return typeof value === "number" && Number.isFinite(value)
    ? value
    : fallback;
}

export function clamp(
  value: number,
  minimum: number,
  maximum: number,
): number {
  return Math.min(maximum, Math.max(minimum, value));
}

function citationPositions(
  nodes: GraphNode[],
  edges: WeightedGraphEdge[],
  dimensions: LayoutDimensions,
): Array<{ x: number; y: number }> {
  const ids = new Set(nodes.map(graphNodeId));
  const layers = citationLayers(nodes, edges, ids);
  const maxLayer = Math.max(1, ...layers.values());
  const byLayer = new Map<number, string[]>();
  for (const node of nodes) {
    const id = graphNodeId(node);
    const layer = layers.get(id) ?? 0;
    byLayer.set(layer, [...(byLayer.get(layer) ?? []), id]);
  }
  const orderById = new Map(
    nodes.map((node, index) => [graphNodeId(node), index]),
  );
  return nodes.map((node) => {
    const id = graphNodeId(node);
    const layer = layers.get(id) ?? 0;
    const peers = byLayer.get(layer) ?? [id];
    const peerIndex = peers.indexOf(id);
    return {
      x:
        dimensions.marginX +
        (layer / maxLayer) *
          (dimensions.width - dimensions.marginX * 2) +
        ((orderById.get(id) ?? 0) % 3 - 1) * 12,
      y:
        dimensions.height * 0.16 +
        ((peerIndex + 1) / (peers.length + 1)) *
          dimensions.height *
          0.68,
    };
  });
}

function citationLayers(
  nodes: GraphNode[],
  edges: WeightedGraphEdge[],
  ids: Set<string>,
): Map<string, number> {
  const layer = new Map<string, number>(
    [...ids].sort().map((id) => [id, 0]),
  );
  const indegree = new Map<string, number>(
    [...ids].sort().map((id) => [id, 0]),
  );
  const outgoing = new Map<string, Set<string>>(
    [...ids].sort().map((id) => [id, new Set<string>()]),
  );
  for (const edge of edges) {
    if (edge.source === edge.target) {
      continue;
    }
    outgoing.get(edge.source)?.add(edge.target);
    indegree.set(edge.target, (indegree.get(edge.target) ?? 0) + 1);
  }
  const queue = [...ids]
    .filter((id) => indegree.get(id) === 0)
    .sort();
  const visited = new Set<string>();
  while (queue.length > 0) {
    const source = queue.shift();
    if (!source) {
      break;
    }
    visited.add(source);
    for (const target of [...(outgoing.get(source) ?? [])].sort()) {
      layer.set(
        target,
        Math.max(layer.get(target) ?? 0, (layer.get(source) ?? 0) + 1),
      );
      indegree.set(target, Math.max(0, (indegree.get(target) ?? 1) - 1));
      if (indegree.get(target) === 0) {
        queue.push(target);
        queue.sort();
      }
    }
  }

  const maxVisitedLayer = Math.max(
    1,
    ...(visited.size
      ? [...visited].map((id) => layer.get(id) ?? 0)
      : [0]),
  );
  for (const node of nodes) {
    const id = graphNodeId(node);
    if (visited.has(id)) {
      continue;
    }
    const incoming = Number(node.in_degree);
    const outgoingDegree = Number(node.out_degree);
    const ratio =
      Number.isFinite(incoming + outgoingDegree) &&
        incoming + outgoingDegree > 0
        ? incoming / (incoming + outgoingDegree)
        : 0.5;
    layer.set(id, Math.max(0, Math.round(ratio * maxVisitedLayer)));
  }
  return layer;
}

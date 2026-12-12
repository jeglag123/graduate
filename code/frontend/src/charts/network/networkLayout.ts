import {
  forceCenter,
  forceCollide,
  forceLink,
  forceManyBody,
  forceSimulation,
  forceX,
  forceY,
  type SimulationLinkDatum,
  type SimulationNodeDatum,
} from "d3-force";

import { graphNodeId, graphNodeLabel } from "../../lib/analysis";
import type { GraphEdge, GraphNode } from "../../types/api";
import type {
  LayoutNetworkInput,
  NetworkLayout,
  NetworkVariant,
  PositionedNetworkNode,
} from "./networkTypes";

interface LayoutDimensions {
  width: number;
  height: number;
  marginX: number;
  marginY: number;
  radialX: number;
  radialY: number;
  labelWidth: number;
}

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
const FIXED_TICKS: Record<NetworkVariant, number> = {
  keyword: 170,
  citation: 190,
};

interface SimulationNode extends SimulationNodeDatum {
  id: string;
  radius: number;
  targetX: number;
  targetY: number;
}

interface SimulationLink extends SimulationLinkDatum<SimulationNode> {
  source: string | SimulationNode;
  target: string | SimulationNode;
  weight: number;
}

interface Box {
  left: number;
  right: number;
  top: number;
  bottom: number;
}

export function layoutNetwork({
  nodes,
  edges,
  variant,
  labelForNode,
  compact = false,
}: LayoutNetworkInput): NetworkLayout {
  const dimensions = compact ? COMPACT_DIMENSIONS : DESKTOP_DIMENSIONS;
  const orderedNodes = [...nodes].sort(
    (left, right) =>
      nodeScore(right, variant) - nodeScore(left, variant) ||
      graphNodeId(left).localeCompare(graphNodeId(right)),
  );
  if (orderedNodes.length === 0) {
    return {
      nodes: [],
      width: dimensions.width,
      height: dimensions.height,
    };
  }

  const ids = orderedNodes.map(graphNodeId);
  const layoutEdges = normalizeEdges(edges, new Set(ids));
  const initial = initialPositions(
    orderedNodes,
    layoutEdges,
    variant,
    dimensions,
  );
  const maxRadius = Math.max(...orderedNodes.map((node) => radius(node, variant)));
  const simulationNodes: SimulationNode[] = orderedNodes.map((node, index) => ({
    id: graphNodeId(node),
    radius: radius(node, variant),
    x: initial[index].x,
    y: initial[index].y,
    targetX: initial[index].x,
    targetY: initial[index].y,
  }));
  const simulationLinks: SimulationLink[] = layoutEdges.map((edge) => ({
    source: edge.source,
    target: edge.target,
    weight: edge.weight,
  }));
  const linkForce = forceLink<SimulationNode, SimulationLink>(simulationLinks)
    .id((node) => node.id)
    .distance((link) => linkDistance(link.weight, variant))
    .strength((link) => linkStrength(link.weight, variant));
  const simulation = forceSimulation<SimulationNode>(simulationNodes)
    .randomSource(seededRandom(hashIds(ids, variant)))
    .force("link", linkForce)
    .force(
      "charge",
      forceManyBody<SimulationNode>()
        .strength(variant === "citation" ? -170 : -120)
        .distanceMax(270),
    )
    .force(
      "collide",
      forceCollide<SimulationNode>()
        .radius((node) => node.radius + 13)
        .iterations(3),
    )
    .force(
      "center",
      forceCenter<SimulationNode>(
        dimensions.width / 2,
        dimensions.height / 2,
      ).strength(0.06),
    )
    .force(
      "x",
      forceX<SimulationNode>((node) => node.targetX).strength(
        variant === "citation" ? 0.2 : 0.07,
      ),
    )
    .force(
      "y",
      forceY<SimulationNode>((node) => node.targetY).strength(
        variant === "citation" ? 0.08 : 0.07,
      ),
    )
    .stop();

  for (let tick = 0; tick < FIXED_TICKS[variant]; tick += 1) {
    simulation.tick();
  }
  simulation.stop();

  const positioned: Array<PositionedNetworkNode & { box: Box }> =
    orderedNodes.map((node, index) => {
      const simulated = simulationNodes[index];
      const x = clamp(
        finite(simulated.x, initial[index].x),
        dimensions.marginX + maxRadius,
        dimensions.width - dimensions.marginX - maxRadius,
      );
      const y = clamp(
        finite(simulated.y, initial[index].y),
        dimensions.marginY + maxRadius,
        dimensions.height - dimensions.marginY - maxRadius,
      );
      const nodeRadius = simulated.radius;
      return {
        node,
        id: simulated.id,
        label: labelForNode?.(node) ?? graphNodeLabel(node),
        x,
        y,
        radius: nodeRadius,
        index,
        labelX: x,
        labelY: y + nodeRadius + 14,
        labelWidth: 0,
        labelAnchor: "middle",
        box: {
          left: x - nodeRadius - 3,
          right: x + nodeRadius + 3,
          top: y - nodeRadius - 3,
          bottom: y + nodeRadius + 3,
        },
      };
    });

  placeLabels(positioned, dimensions);
  return {
    width: dimensions.width,
    height: dimensions.height,
    nodes: positioned.map(({ box: _box, ...node }) => node),
  };
}

function initialPositions(
  nodes: GraphNode[],
  edges: Array<GraphEdge & { weight: number }>,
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

function citationPositions(
  nodes: GraphNode[],
  edges: Array<GraphEdge & { weight: number }>,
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
  const orderById = new Map(nodes.map((node, index) => [graphNodeId(node), index]));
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
  edges: Array<GraphEdge & { weight: number }>,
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

  const maxVisitedLayer = Math.max(1, ...visited.size
    ? [...visited].map((id) => layer.get(id) ?? 0)
    : [0]);
  for (const node of nodes) {
    const id = graphNodeId(node);
    if (visited.has(id)) {
      continue;
    }
    const incoming = Number(node.in_degree);
    const outgoingDegree = Number(node.out_degree);
    const ratio =
      Number.isFinite(incoming + outgoingDegree) && incoming + outgoingDegree > 0
        ? incoming / (incoming + outgoingDegree)
        : 0.5;
    layer.set(id, Math.max(0, Math.round(ratio * maxVisitedLayer)));
  }
  return layer;
}

function placeLabels(
  nodes: Array<PositionedNetworkNode & { box: Box }>,
  dimensions: LayoutDimensions,
): void {
  const occupied = nodes.map((node) => expand(node.box, 5));
  for (const node of nodes) {
    const text = truncateLabel(node.label, dimensions.labelWidth);
    const width = estimateLabelWidth(text);
    const height = 22;
    const candidates = labelCandidates(node, height);
    const chosen =
      candidates.find((candidate) => {
        const box = textBox(candidate.x, candidate.y, candidate.anchor, width, height);
        return (
          box.left >= 6 &&
          box.right <= dimensions.width - 6 &&
          box.top >= 6 &&
          box.bottom <= dimensions.height - 6 &&
          occupied.every((item) => !overlaps(item, box))
        );
      }) ?? candidates[candidates.length - 1];
    node.labelX = chosen.x;
    node.labelY = chosen.y;
    node.labelWidth = width;
    node.labelAnchor = chosen.anchor;
    occupied.push(
      textBox(chosen.x, chosen.y, chosen.anchor, width, height),
    );
  }
}

function labelCandidates(
  node: PositionedNetworkNode,
  height: number,
): Array<{
  x: number;
  y: number;
  anchor: PositionedNetworkNode["labelAnchor"];
}> {
  const candidates: Array<{
    x: number;
    y: number;
    anchor: PositionedNetworkNode["labelAnchor"];
  }> = [];
  for (const nudge of [0, -height, height, -height * 2, height * 2]) {
    candidates.push({
      x: node.x,
      y: node.y + node.radius + 13 + nudge,
      anchor: "middle",
    });
    candidates.push({
      x: node.x,
      y: node.y - node.radius - 12 + nudge,
      anchor: "middle",
    });
    candidates.push({
      x: node.x + node.radius + 9,
      y: node.y + nudge,
      anchor: "start",
    });
    candidates.push({
      x: node.x - node.radius - 9,
      y: node.y + nudge,
      anchor: "end",
    });
  }
  return candidates;
}

function textBox(
  x: number,
  y: number,
  anchor: PositionedNetworkNode["labelAnchor"],
  width: number,
  height: number,
): Box {
  const left =
    anchor === "middle" ? x - width / 2 : anchor === "end" ? x - width : x;
  return {
    left,
    right: left + width,
    top: y - height / 2,
    bottom: y + height / 2,
  };
}

function overlaps(left: Box, right: Box): boolean {
  return (
    left.left < right.right &&
    left.right > right.left &&
    left.top < right.bottom &&
    left.bottom > right.top
  );
}

function expand(box: Box, amount: number): Box {
  return {
    left: box.left - amount,
    right: box.right + amount,
    top: box.top - amount,
    bottom: box.bottom + amount,
  };
}

function estimateLabelWidth(label: string): number {
  return [...label].reduce(
    (width, character) =>
      width + (/[\u3400-\u9fff\uff00-\uffef]/u.test(character) ? 17 : 9.5),
    0,
  );
}

function truncateLabel(label: string, maximumWidth: number): string {
  const characters = [...label.trim()];
  let width = 0;
  let output = "";
  for (const character of characters) {
    const next = /[\u3400-\u9fff\uff00-\uffef]/u.test(character) ? 17 : 9.5;
    if (width + next > maximumWidth) {
      break;
    }
    output += character;
    width += next;
  }
  if (output.length < characters.length) {
    return `${output.slice(0, Math.max(1, output.length - 1)).trimEnd()}…`;
  }
  return output || "未命名";
}

function radius(node: GraphNode, variant: NetworkVariant): number {
  const score = nodeScore(node, variant);
  return variant === "citation"
    ? 7 + Math.min(12, Math.sqrt(score) * 5)
    : 7 + Math.min(11, Math.sqrt(score) * 11);
}

function nodeScore(node: GraphNode, variant: NetworkVariant): number {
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

function normalizeEdges(
  edges: GraphEdge[],
  visibleIds: Set<string>,
): Array<GraphEdge & { weight: number }> {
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

function linkDistance(weight: number, variant: NetworkVariant): number {
  const base = variant === "citation" ? 92 : 74;
  return base - Math.min(22, Math.log2(weight + 1) * 5);
}

function linkStrength(weight: number, variant: NetworkVariant): number {
  const base = variant === "citation" ? 0.16 : 0.12;
  return Math.min(0.68, base + Math.log2(weight + 1) * 0.045);
}

function hashIds(ids: string[], variant: NetworkVariant): number {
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

function seededRandom(seed: number): () => number {
  let value = seed || 0x6d2b79f5;
  return () => {
    value += 0x6d2b79f5;
    let mixed = value;
    mixed = Math.imul(mixed ^ (mixed >>> 15), mixed | 1);
    mixed ^= mixed + Math.imul(mixed ^ (mixed >>> 7), mixed | 61);
    return ((mixed ^ (mixed >>> 14)) >>> 0) / 4294967296;
  };
}

function finite(value: number | undefined, fallback: number): number {
  return typeof value === "number" && Number.isFinite(value)
    ? value
    : fallback;
}

function clamp(value: number, minimum: number, maximum: number): number {
  return Math.min(maximum, Math.max(minimum, value));
}

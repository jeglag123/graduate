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
import type {
  LayoutNetworkInput,
  NetworkLayout,
} from "./networkTypes";
import {
  FIXED_TICKS,
  clamp,
  finite,
  hashIds,
  initialPositions,
  layoutDimensions,
  linkDistance,
  linkStrength,
  nodeScore,
  normalizeEdges,
  radius,
  seededRandom,
} from "./networkGeometry";
import { placeNetworkLabels } from "./networkLabelLayout";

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

export function layoutNetwork({
  nodes,
  edges,
  variant,
  labelForNode,
  compact = false,
}: LayoutNetworkInput): NetworkLayout {
  const dimensions = layoutDimensions(compact);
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
  const maxRadius = Math.max(
    ...orderedNodes.map((node) => radius(node, variant)),
  );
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

  const positioned = orderedNodes.map((node, index) => {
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
      labelAnchor: "middle" as const,
    };
  });

  placeNetworkLabels(positioned, dimensions);
  return {
    width: dimensions.width,
    height: dimensions.height,
    nodes: positioned,
  };
}

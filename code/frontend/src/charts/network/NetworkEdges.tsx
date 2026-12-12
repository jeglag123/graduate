import type { GraphEdge } from "../../types/api";
import { CHART_COLORS } from "../chartTokens";
import { edgeIsEmphasized } from "./networkSelection";
import type { PositionedNetworkNode } from "./networkTypes";

interface NetworkEdgesProps {
  nodes: PositionedNetworkNode[];
  edges: GraphEdge[];
  focusId: string | null;
  adjacent: Set<string>;
  directed: boolean;
  markerId: string;
}

export function NetworkEdges({
  nodes,
  edges,
  focusId,
  adjacent,
  directed,
  markerId,
}: NetworkEdgesProps) {
  const byId = new Map(nodes.map((node) => [node.id, node]));
  const ordered = [...edges].sort(
    (left, right) => edgeWeight(left) - edgeWeight(right),
  );

  return (
    <g aria-hidden="true">
      {ordered.map((edge, index) => {
        const source = byId.get(edge.source);
        const target = byId.get(edge.target);
        if (!source || !target) {
          return null;
        }
        const emphasized = edgeIsEmphasized(edge, focusId, adjacent);
        const opacity = focusId ? (emphasized ? 0.92 : 0.08) : 0.58;
        const strokeWidth = Math.min(3.4, 0.8 + Math.sqrt(edgeWeight(edge)));
        const stroke = emphasized && focusId
          ? CHART_COLORS.edgeStrong
          : CHART_COLORS.edge;
        const label = `${source.label} → ${target.label}，权重 ${edgeWeight(edge)}`;

        if (source.id === target.id) {
          return (
            <path
              key={`${edge.source}-${edge.target}-${index}`}
              data-edge-kind="self-loop"
              d={selfLoopPath(source)}
              fill="none"
              stroke={stroke}
              strokeWidth={strokeWidth}
              strokeOpacity={opacity}
              markerEnd={directed ? `url(#${markerId})` : undefined}
            >
              <title>{`${label}，自环引用`}</title>
            </path>
          );
        }

        return (
          <path
            key={`${edge.source}-${edge.target}-${index}`}
            data-edge-kind="relationship"
            d={curvedEdgePath(source, target, index)}
            fill="none"
            stroke={stroke}
            strokeWidth={strokeWidth}
            strokeOpacity={opacity}
            markerEnd={directed ? `url(#${markerId})` : undefined}
          >
            <title>{label}</title>
          </path>
        );
      })}
    </g>
  );
}

function curvedEdgePath(
  source: PositionedNetworkNode,
  target: PositionedNetworkNode,
  index: number,
): string {
  const dx = target.x - source.x;
  const dy = target.y - source.y;
  const length = Math.max(1, Math.hypot(dx, dy));
  const normalX = -dy / length;
  const normalY = dx / length;
  const direction = stableDirection(source.id, target.id, index);
  const curve = Math.min(24, 7 + length * 0.055) * direction;
  const midpointX = (source.x + target.x) / 2 + normalX * curve;
  const midpointY = (source.y + target.y) / 2 + normalY * curve;
  const startX = toward(
    source.x,
    source.y,
    midpointX,
    midpointY,
    source.radius + 3,
  ).x;
  const startY = toward(
    source.x,
    source.y,
    midpointX,
    midpointY,
    source.radius + 3,
  ).y;
  const end = toward(
    target.x,
    target.y,
    midpointX,
    midpointY,
    target.radius + 6,
  );
  return `M ${startX} ${startY} Q ${midpointX} ${midpointY} ${end.x} ${end.y}`;
}

function selfLoopPath(node: PositionedNetworkNode): string {
  const radius = node.radius + 8;
  const startX = node.x + Math.cos(-Math.PI * 0.72) * radius;
  const startY = node.y + Math.sin(-Math.PI * 0.72) * radius;
  const endX = node.x + Math.cos(-Math.PI * 0.28) * radius;
  const endY = node.y + Math.sin(-Math.PI * 0.28) * radius;
  return [
    `M ${startX} ${startY}`,
    `C ${node.x + radius + 30} ${node.y - radius - 42},`,
    `${node.x - radius - 14} ${node.y - radius - 48},`,
    `${endX} ${endY}`,
  ].join(" ");
}

function stableDirection(source: string, target: string, index: number): 1 | -1 {
  const value = `${source}:${target}:${index}`
    .split("")
    .reduce((total, character) => total + character.charCodeAt(0), 0);
  return value % 2 === 0 ? 1 : -1;
}

function toward(
  centerX: number,
  centerY: number,
  otherX: number,
  otherY: number,
  distance: number,
): { x: number; y: number } {
  const dx = otherX - centerX;
  const dy = otherY - centerY;
  const length = Math.max(1, Math.hypot(dx, dy));
  return {
    x: centerX + (dx / length) * distance,
    y: centerY + (dy / length) * distance,
  };
}

function edgeWeight(edge: GraphEdge): number {
  const value = Number(edge.weight);
  return Number.isFinite(value) ? Math.max(0, value) : 1;
}

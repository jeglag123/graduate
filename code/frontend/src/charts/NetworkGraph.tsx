import { useId, type KeyboardEvent } from "react";

import { graphNodeId, graphNodeLabel } from "../lib/analysis";
import type { GraphEdge, GraphNode } from "../types/api";
import { CHART_COLORS } from "./chartTokens";

interface NetworkGraphProps {
  nodes: GraphNode[];
  edges: GraphEdge[];
  selectedId: string | null;
  onSelect: (node: GraphNode) => void;
  directed?: boolean;
  ariaLabel: string;
  labelForNode?: (node: GraphNode) => string;
}

interface PositionedNode {
  node: GraphNode;
  id: string;
  label: string;
  x: number;
  y: number;
  radius: number;
  index: number;
}

export function NetworkGraph({
  nodes,
  edges,
  selectedId,
  onSelect,
  directed = false,
  ariaLabel,
  labelForNode,
}: NetworkGraphProps) {
  const markerId = `arrow-${useId().replace(/:/g, "")}`;
  const positions = layoutNodes(nodes, labelForNode);
  const byId = new Map(positions.map((item) => [item.id, item]));

  if (positions.length === 0) {
    return (
      <p className="px-3 py-8 text-center text-xs leading-5 text-ink-muted">
        当前筛选条件下没有可展示的网络节点。
      </p>
    );
  }

  return (
    <div className="min-w-0">
      <svg
        viewBox="0 0 640 360"
        className="network-canvas h-auto w-full"
        role="group"
        aria-label={ariaLabel}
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
            <path d="M 0 0 L 8 4 L 0 8 z" fill={CHART_COLORS.lineStrong} />
          </marker>
        </defs>
        {edges.map((edge, index) => {
          const source = byId.get(edge.source);
          const target = byId.get(edge.target);
          if (!source || !target) {
            return null;
          }
          if (source.id === target.id) {
            const startX = source.x + 4;
            const startY = source.y - source.radius;
            const endX = source.x + source.radius;
            const endY = source.y + 4;
            return (
              <path
                key={`${edge.source}-${edge.target}-${index}`}
                data-edge-kind="self-loop"
                d={[
                  `M ${startX} ${startY}`,
                  `C ${source.x + source.radius + 26} ${source.y - 42},`,
                  `${source.x + 42} ${source.y - 20},`,
                  `${endX} ${endY}`,
                ].join(" ")}
                fill="none"
                stroke={CHART_COLORS.lineStrong}
                strokeWidth={1.4}
                markerEnd={directed ? `url(#${markerId})` : undefined}
              >
                <title>自环引用</title>
              </path>
            );
          }
          return (
            <line
              key={`${edge.source}-${edge.target}-${index}`}
              x1={source.x}
              y1={source.y}
              x2={target.x}
              y2={target.y}
              stroke={CHART_COLORS.lineStrong}
              strokeWidth={1.2}
              markerEnd={directed ? `url(#${markerId})` : undefined}
            />
          );
        })}
        {positions.map((item) => {
          const selected = selectedId === item.id;
          const degree = numeric(item.node.degree);
          return (
            <g
              key={item.id}
              role="button"
              tabIndex={0}
              aria-pressed={selected}
              aria-label={`${item.label}，连接度 ${degree}。查看节点详情`}
              className="network-node"
              onClick={() => onSelect(item.node)}
              onKeyDown={(event) => {
                if (activateWithKeyboard(event)) {
                  onSelect(item.node);
                }
              }}
            >
              <circle
                cx={item.x}
                cy={item.y}
                r={item.radius + (selected ? 4 : 0)}
                fill={selected ? CHART_COLORS.accent : CHART_COLORS.surface}
                stroke={
                  selected
                    ? CHART_COLORS.accent
                    : CHART_COLORS.lineStrong
                }
                strokeWidth={selected ? 3 : 1.5}
              />
              <circle
                cx={item.x}
                cy={item.y}
                r={Math.max(3, item.radius - 4)}
                fill={
                  selected ? CHART_COLORS.surface : CHART_COLORS.accentSoft
                }
              />
              <text
                className={
                  item.index >= 8 ? "network-label-secondary" : undefined
                }
                x={item.x}
                y={item.y + item.radius + 15}
                textAnchor="middle"
                fill={CHART_COLORS.inkMuted}
                fontSize={10}
              >
                {truncateLabel(item.label)}
              </text>
            </g>
          );
        })}
      </svg>
      <p className="px-3 pb-1 text-center text-[10px] leading-4 text-ink-faint">
        节点可用鼠标或键盘选择；完整关系见下方表格。
      </p>
    </div>
  );
}

function layoutNodes(
  nodes: GraphNode[],
  labelForNode?: (node: GraphNode) => string,
): PositionedNode[] {
  const centerX = 320;
  const centerY = 172;
  const radiusX = 238;
  const radiusY = 118;
  return nodes.map((node, index) => {
    const angle = -Math.PI / 2 + (index / Math.max(1, nodes.length)) * Math.PI * 2;
    const degree = numeric(node.degree);
    return {
      node,
      id: graphNodeId(node),
      label: labelForNode?.(node) ?? graphNodeLabel(node),
      x: centerX + Math.cos(angle) * radiusX,
      y: centerY + Math.sin(angle) * radiusY,
      radius: Math.min(17, 9 + Math.sqrt(degree) * 1.6),
      index,
    };
  });
}

function activateWithKeyboard(event: KeyboardEvent<SVGGElement>): boolean {
  return event.key === "Enter" || event.key === " ";
}

function truncateLabel(label: string): string {
  return label.length > 15 ? `${label.slice(0, 14)}…` : label;
}

function numeric(value: unknown): number {
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : 0;
}

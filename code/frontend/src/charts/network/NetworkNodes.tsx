import type { GraphNode } from "../../types/api";
import { CHART_COLORS } from "../chartTokens";
import type { PositionedNetworkNode } from "./networkTypes";

interface NetworkNodesProps {
  nodes: PositionedNetworkNode[];
  selectedId: string | null;
  focusId: string | null;
  adjacent: Set<string>;
  colorForNode: (node: GraphNode) => string;
  onSelect: (node: GraphNode) => void;
  onHover: (id: string | null) => void;
}

export function NetworkNodes({
  nodes,
  selectedId,
  focusId,
  adjacent,
  colorForNode,
  onSelect,
  onHover,
}: NetworkNodesProps) {
  return (
    <g>
      {nodes.map((item) => {
        const selected = selectedId === item.id;
        const focused = focusId === item.id;
        const neighbor = Boolean(focusId && adjacent.has(item.id));
        const muted = Boolean(focusId && !neighbor);
        const color = colorForNode(item.node);
        const degree = finiteNumber(item.node.degree);
        return (
          <g
            key={item.id}
            role="button"
            tabIndex={0}
            aria-pressed={selected}
            aria-label={`${item.label}，连接度 ${degree}。查看节点详情`}
            className={[
              "network-node",
              muted ? "network-node-muted" : "",
              focused || selected ? "network-node-focused" : "",
            ].join(" ")}
            onClick={() => onSelect(item.node)}
            onPointerEnter={() => onHover(item.id)}
            onPointerLeave={() => onHover(null)}
            onFocus={() => onHover(item.id)}
            onBlur={() => onHover(null)}
            onKeyDown={(event) => {
              if (event.key === "Enter" || event.key === " ") {
                event.preventDefault();
                onSelect(item.node);
              }
            }}
          >
            {(focused || selected) && (
              <circle
                cx={item.x}
                cy={item.y}
                r={item.radius + 7}
                fill="none"
                stroke={color}
                strokeWidth={1.5}
                strokeOpacity={0.35}
              />
            )}
            <circle
              cx={item.x}
              cy={item.y}
              r={item.radius}
              fill={color}
              fillOpacity={muted ? 0.24 : 0.96}
              stroke={selected ? CHART_COLORS.ink : CHART_COLORS.surface}
              strokeWidth={selected ? 2.8 : 2}
            />
            <circle
              cx={item.x - item.radius * 0.22}
              cy={item.y - item.radius * 0.24}
              r={Math.max(1.8, item.radius * 0.22)}
              fill={CHART_COLORS.surface}
              fillOpacity={muted ? 0.15 : 0.72}
            />
            <rect
              className="network-label-bg"
              x={labelRectX(item)}
              y={item.labelY - 10}
              width={item.labelWidth + 8}
              height={20}
              rx={4}
              fill={CHART_COLORS.surface}
              fillOpacity={muted ? 0.38 : 0.9}
            />
            <text
              className={
                item.index >= 8 ? "network-label-secondary" : undefined
              }
              x={item.labelX}
              y={item.labelY}
              textAnchor={item.labelAnchor}
              dominantBaseline="middle"
              fill={muted ? CHART_COLORS.inkFaint : CHART_COLORS.ink}
              fontSize={10}
              fontWeight={selected ? 650 : 500}
            >
              {truncateForSvg(item.label, item.labelWidth)}
            </text>
            <circle
              data-network-hit-area="true"
              cx={item.x}
              cy={item.y}
              r={Math.max(30, item.radius + 12)}
              fill="transparent"
              stroke="none"
              pointerEvents="all"
              aria-hidden="true"
            />
          </g>
        );
      })}
    </g>
  );
}

function labelRectX(node: PositionedNetworkNode): number {
  if (node.labelAnchor === "start") {
    return node.labelX - 4;
  }
  if (node.labelAnchor === "end") {
    return node.labelX - node.labelWidth - 4;
  }
  return node.labelX - node.labelWidth / 2 - 4;
}

function truncateForSvg(label: string, width: number): string {
  const characters = [...label];
  let used = 0;
  let output = "";
  for (const character of characters) {
    const next = /[\u3400-\u9fff\uff00-\uffef]/u.test(character) ? 17 : 9.5;
    if (used + next > width) {
      return `${output.slice(0, Math.max(0, output.length - 1))}…`;
    }
    output += character;
    used += next;
  }
  return output;
}

function finiteNumber(value: unknown): number {
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : 0;
}

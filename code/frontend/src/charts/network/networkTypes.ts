import type { GraphEdge, GraphNode } from "../../types/api";

export type NetworkVariant = "keyword" | "citation";

export interface PositionedNetworkNode {
  node: GraphNode;
  id: string;
  label: string;
  x: number;
  y: number;
  radius: number;
  index: number;
  labelX: number;
  labelY: number;
  labelWidth: number;
  labelAnchor: "start" | "middle" | "end";
}

export interface NetworkLayout {
  nodes: PositionedNetworkNode[];
  width: number;
  height: number;
}

export interface NetworkLegendItem {
  label: string;
  color: string;
  shape?: "circle" | "line";
}

export interface LayoutNetworkInput {
  nodes: GraphNode[];
  edges: GraphEdge[];
  variant: NetworkVariant;
  labelForNode?: (node: GraphNode) => string;
  compact?: boolean;
}

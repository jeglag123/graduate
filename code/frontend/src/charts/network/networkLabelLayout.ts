import type { PositionedNetworkNode } from "./networkTypes";
import type { LayoutDimensions } from "./networkGeometry";

interface Box {
  left: number;
  right: number;
  top: number;
  bottom: number;
}

export function placeNetworkLabels(
  nodes: PositionedNetworkNode[],
  dimensions: LayoutDimensions,
): void {
  const occupied = nodes.map((node) =>
    expand(
      {
        left: node.x - node.radius - 3,
        right: node.x + node.radius + 3,
        top: node.y - node.radius - 3,
        bottom: node.y + node.radius + 3,
      },
      5,
    ),
  );
  for (const node of nodes) {
    const text = truncateLabel(node.label, dimensions.labelWidth);
    const width = estimateLabelWidth(text);
    const height = 22;
    const candidates = labelCandidates(node, height);
    const chosen =
      candidates.find((candidate) => {
        const box = textBox(
          candidate.x,
          candidate.y,
          candidate.anchor,
          width,
          height,
        );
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

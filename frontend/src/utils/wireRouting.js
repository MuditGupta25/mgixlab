import {
  getPortWorldPosition,
  findNearestBoardHole,
  getAllComponentWorldPorts,
} from "./breadboardGeometry.js";

export const WIRE_COLORS = [
  { name: "Red (+V)", hex: "#ef4444" },
  { name: "Black (GND)", hex: "#1e293b" },
  { name: "Green", hex: "#22c55e" },
  { name: "Blue", hex: "#3b82f6" },
  { name: "Yellow", hex: "#eab308" },
  { name: "Orange", hex: "#f97316" },
  { name: "Purple", hex: "#a855f7" },
  { name: "Cyan", hex: "#06b6d4" },
];

export function resolveEndpointPosition(endpoint, components = [], boards = [], compMap = null, boardMap = null) {
  if (!endpoint) return null;
  if (endpoint.holeId && endpoint.boardId) {
    const board = boardMap ? boardMap.get(endpoint.boardId) : boards.find((b) => b.id === endpoint.boardId);
    if (board && typeof endpoint.x === "number" && typeof endpoint.y === "number") {
      return { x: board.x + endpoint.x, y: board.y + endpoint.y };
    }
  }
  if (endpoint.componentId) {
    const comp = compMap ? compMap.get(endpoint.componentId) : components.find((c) => c.id === endpoint.componentId);
    if (comp) {
      const pos = getPortWorldPosition(comp, endpoint.portName || "1");
      if (pos) return { x: pos.x, y: pos.y };
    }
  }
  if (typeof endpoint.x === "number" && typeof endpoint.y === "number") {
    return { x: endpoint.x, y: endpoint.y };
  }
  return null;
}

/**
 * Generates clean Tinkercad-style orthogonal jumper points with 45-degree corner chamfers.
 */
export function computeOrthogonalWirePath(p1, p2, waypoints = []) {
  if (!p1 || !p2) return "";
  const pts = [p1];
  if (waypoints && waypoints.length > 0) {
    pts.push(...waypoints);
  } else {
    const dx = p2.x - p1.x;
    const dy = p2.y - p1.y;
    if (Math.abs(dx) > 4 && Math.abs(dy) > 4) {
      const midY = Math.round((p1.y + p2.y) / 2);
      pts.push({ x: p1.x, y: midY });
      pts.push({ x: p2.x, y: midY });
    }
  }
  pts.push(p2);

  return pts.map((pt, i) => `${i === 0 ? "M" : "L"} ${pt.x} ${pt.y}`).join(" ");
}

export function getWirePoints(wire, components = [], boards = []) {
  const p1 = resolveEndpointPosition(wire.from, components, boards);
  const p2 = resolveEndpointPosition(wire.to, components, boards);
  if (!p1 || !p2) return [];
  if (wire.waypoints && wire.waypoints.length > 0) {
    return [p1, ...wire.waypoints, p2];
  }
  const midY = Math.round((p1.y + p2.y) / 2);
  return [p1, { x: p1.x, y: midY }, { x: p2.x, y: midY }, p2];
}

export function hitTestWire(worldX, worldY, wire, components = [], boards = [], tolerance = 7) {
  const pts = getWirePoints(wire, components, boards);
  for (let i = 0; i < pts.length - 1; i++) {
    const a = pts[i];
    const b = pts[i + 1];
    const l2 = (b.x - a.x) ** 2 + (b.y - a.y) ** 2;
    if (l2 === 0) {
      if (Math.hypot(worldX - a.x, worldY - a.y) <= tolerance) return true;
      continue;
    }
    let t = ((worldX - a.x) * (b.x - a.x) + (worldY - a.y) * (b.y - a.y)) / l2;
    t = Math.max(0, Math.min(1, t));
    const projX = a.x + t * (b.x - a.x);
    const projY = a.y + t * (b.y - a.y);
    if (Math.hypot(worldX - projX, worldY - projY) <= tolerance) return true;
  }
  return false;
}

/**
 * Computes electrical connectivity nets across breadboard strips, inserted component pins, and jumper wires.
 */
export function buildConnectivityNets(components = [], wires = [], boards = []) {
  const parent = new Map();
  const find = (x) => {
    if (!parent.has(x)) parent.set(x, x);
    if (parent.get(x) !== x) parent.set(x, find(parent.get(x)));
    return parent.get(x);
  };
  const union = (a, b) => {
    const ra = find(a);
    const rb = find(b);
    if (ra !== rb) parent.set(ra, rb);
  };

  for (const comp of components) {
    for (const wp of getAllComponentWorldPorts(comp)) {
      const pinNode = `pin:${comp.id}:${wp.portName}`;
      find(pinNode);
      const hole = findNearestBoardHole(wp.x, wp.y, boards, 2.5);
      if (hole) {
        union(pinNode, `net:${hole.worldNet}`);
      }
    }
  }

  for (const w of wires) {
    const n1 = w.from?.componentId
      ? `pin:${w.from.componentId}:${w.from.portName}`
      : w.from?.boardId && w.from?.net
      ? `net:${w.from.boardId}:${w.from.net}`
      : null;
    const n2 = w.to?.componentId
      ? `pin:${w.to.componentId}:${w.to.portName}`
      : w.to?.boardId && w.to?.net
      ? `net:${w.to.boardId}:${w.to.net}`
      : null;
    if (n1 && n2) union(n1, n2);
  }

  const nets = {};
  for (const node of parent.keys()) {
    const root = find(node);
    if (!nets[root]) nets[root] = [];
    nets[root].push(node);
  }
  return nets;
}

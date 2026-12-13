import { getCalibratedSpec } from "./portCalibration.js";

export const BOARD_WIDTH = 960;
export const BOARD_HEIGHT = 299;
export const HOLE_PITCH = 15;
export const ROW_PITCH = 15;
export const SNAP_RADIUS = 11;

export const RAIL_ROWS = [
  { key: "top_plus", y: 18, netPrefix: "rail_top_plus" },
  { key: "top_minus", y: 33, netPrefix: "rail_top_minus" },
  { key: "bot_plus", y: 264, netPrefix: "rail_bot_plus" },
  { key: "bot_minus", y: 279, netPrefix: "rail_bot_minus" },
];

export const TERMINAL_ROWS = [
  { row: "E", y: 66, strip: "top" },
  { row: "D", y: 81, strip: "top" },
  { row: "C", y: 96, strip: "top" },
  { row: "B", y: 111, strip: "top" },
  { row: "A", y: 126, strip: "top" },
  { row: "F", y: 171, strip: "bottom" },
  { row: "G", y: 186, strip: "bottom" },
  { row: "H", y: 201, strip: "bottom" },
  { row: "I", y: 216, strip: "bottom" },
  { row: "J", y: 231, strip: "bottom" },
];

function build830Holes() {
  const holes = [];
  for (const rail of RAIL_ROWS) {
    let holeIdx = 0;
    for (let group = 0; group < 10; group++) {
      const baseCol = 2 + group * 6;
      const bank = group < 5 ? "L" : "R";
      for (let k = 0; k < 5; k++) {
        const col = baseCol + k;
        const x = 15 + col * HOLE_PITCH;
        holes.push({
          id: `${rail.key}_${holeIdx + 1}`,
          x,
          y: rail.y,
          net: `${rail.netPrefix}_${bank}`,
          section: "rail",
          row: rail.key,
          col: holeIdx + 1,
        });
        holeIdx++;
      }
    }
  }

  for (let col = 0; col < 63; col++) {
    const x = 15 + col * HOLE_PITCH;
    const colNum = col + 1;
    for (const tr of TERMINAL_ROWS) {
      holes.push({
        id: `${tr.row}${colNum}`,
        x,
        y: tr.y,
        net: `strip_${tr.strip}_${colNum}`,
        section: "terminal",
        row: tr.row,
        col: colNum,
      });
    }
  }
  return holes;
}

export const ALL_830_HOLES = build830Holes();

export function buildPerfboardHoles(width = 420, height = 260) {
  const holes = [];
  let idx = 0;
  for (let y = 20; y <= height - 20; y += HOLE_PITCH) {
    for (let x = 20; x <= width - 20; x += HOLE_PITCH) {
      idx++;
      holes.push({
        id: `perf_${idx}`,
        x,
        y,
        net: `perf_pad_${idx}`,
        section: "perfboard",
      });
    }
  }
  return holes;
}

export const PERFBOARD_HOLES = buildPerfboardHoles();

export function rotateLocalPoint(px, py, width, height, rotationDeg = 0) {
  const rad = ((rotationDeg % 360) * Math.PI) / 180;
  if (Math.abs(rad) < 1e-6) return { x: px, y: py };
  const cx = width / 2;
  const cy = height / 2;
  const dx = px - cx;
  const dy = py - cy;
  const cos = Math.cos(rad);
  const sin = Math.sin(rad);
  return {
    x: cx + dx * cos - dy * sin,
    y: cy + dx * sin + dy * cos,
  };
}

export function getPortWorldPosition(component, portName, specOverride = null) {
  const spec = specOverride || getCalibratedSpec(component.modelId || component.type);
  if (!spec || !spec.ports) return null;
  const port =
    spec.ports[portName] ||
    spec.ports[String(portName).toLowerCase()] ||
    Object.values(spec.ports)[0];
  if (!port) return null;

  const rot = component.rotation || 0;
  const local = rotateLocalPoint(port.x, port.y, spec.width, spec.height, rot);
  return {
    x: Math.round((component.x + local.x) * 100) / 100,
    y: Math.round((component.y + local.y) * 100) / 100,
    label: port.label || portName.toUpperCase(),
    portName,
  };
}

export function getAllComponentWorldPorts(component, specOverride = null) {
  const spec = specOverride || getCalibratedSpec(component.modelId || component.type);
  if (!spec || !spec.ports) return [];
  return Object.keys(spec.ports).map((portName) =>
    getPortWorldPosition(component, portName, spec)
  );
}

export function findNearestBoardHole(worldX, worldY, boards = [], maxDist = SNAP_RADIUS) {
  let best = null;
  let bestDist = maxDist;
  for (const board of boards) {
    const modelId = board.modelId || board.type;
    const isPerf = modelId === "physical.perfboard" || modelId === "breadboard.perfboard";
    const bw = isPerf ? 420 : BOARD_WIDTH;
    const bh = isPerf ? 260 : BOARD_HEIGHT;
    if (
      worldX < board.x - maxDist ||
      worldX > board.x + bw + maxDist ||
      worldY < board.y - maxDist ||
      worldY > board.y + bh + maxDist
    ) {
      continue;
    }
    const baseHoles = isPerf ? PERFBOARD_HOLES : ALL_830_HOLES;
    for (const h of baseHoles) {
      const wx = board.x + h.x;
      const wy = board.y + h.y;
      const d = Math.hypot(worldX - wx, worldY - wy);
      if (d <= bestDist) {
        bestDist = d;
        best = {
          ...h,
          boardId: board.id,
          worldX: wx,
          worldY: wy,
          worldNet: `${board.id}:${h.net}`,
          distance: d,
        };
      }
    }
  }
  return best;
}

export function snapComponentToBreadboard(component, rawX, rawY, boards = [], specOverride = null) {
  const spec = specOverride || getCalibratedSpec(component.modelId || component.type);
  const candidate = { ...component, x: rawX, y: rawY };
  if (!spec || !spec.ports || Object.keys(spec.ports).length === 0 || boards.length === 0) {
    return { x: Math.round(rawX), y: Math.round(rawY), snappedHoles: [] };
  }

  const worldPorts = getAllComponentWorldPorts(candidate, spec);
  let anchorPort = null;
  let anchorHole = null;
  let bestDist = SNAP_RADIUS;

  for (const wp of worldPorts) {
    const hole = findNearestBoardHole(wp.x, wp.y, boards, bestDist);
    if (hole && hole.distance < bestDist) {
      bestDist = hole.distance;
      anchorPort = wp;
      anchorHole = hole;
    }
  }

  let finalX = Math.round(rawX);
  let finalY = Math.round(rawY);

  if (anchorPort && anchorHole) {
    const dx = anchorHole.worldX - anchorPort.x;
    const dy = anchorHole.worldY - anchorPort.y;
    finalX = Math.round((rawX + dx) * 100) / 100;
    finalY = Math.round((rawY + dy) * 100) / 100;
  }

  const snappedComponent = { ...component, x: finalX, y: finalY };
  const snappedHoles = [];
  for (const wp of getAllComponentWorldPorts(snappedComponent, spec)) {
    const hole = findNearestBoardHole(wp.x, wp.y, boards, 2.5);
    if (hole) {
      snappedHoles.push({ portName: wp.portName, hole });
    }
  }

  return { x: finalX, y: finalY, snappedHoles };
}

import React, { useMemo, useRef, useState } from "react";
import {
  getCalibratedSpec,
  getCachedImageTrim,
  usePortCalibrationVersion,
} from "./utils/portCalibration.js";
import {
  BOARD_WIDTH,
  BOARD_HEIGHT,
  ALL_830_HOLES,
  PERFBOARD_HOLES,
  getAllComponentWorldPorts,
  snapComponentToBreadboard,
  findNearestBoardHole,
} from "./utils/breadboardGeometry.js";
import {
  computeOrthogonalWirePath,
  resolveEndpointPosition,
  hitTestWire,
} from "./utils/wireRouting.js";

export function getVisualSpec(modelId) {
  return getCalibratedSpec(modelId) || null;
}

function TrimmedComponentImage({ imageUrl, width, height }) {
  usePortCalibrationVersion();
  const trim = getCachedImageTrim(imageUrl);

  if (!trim) {
    return (
      <image
        href={imageUrl}
        x={0}
        y={0}
        width={width}
        height={height}
        preserveAspectRatio="none"
        pointerEvents="none"
      />
    );
  }

  return (
    <svg
      x={0}
      y={0}
      width={width}
      height={height}
      viewBox={`${trim.x} ${trim.y} ${trim.w} ${trim.h}`}
      preserveAspectRatio="none"
      pointerEvents="none"
    >
      <image href={imageUrl} x={0} y={0} width={trim.imgW} height={trim.imgH} />
    </svg>
  );
}

export function TinkercadComponentSprite({ component, active = false, isSimulating = false }) {
  usePortCalibrationVersion();
  const modelId = component?.model_id || component?.modelId || component?.type;
  const spec = getCalibratedSpec(modelId);
  const w = spec?.width || 110;
  const h = spec?.height || 110;
  const label = spec?.label || (modelId ? modelId.split(".").pop() : "PART");

  return (
    <g>
      {spec?.imageUrl ? (
        <TrimmedComponentImage imageUrl={spec.imageUrl} width={w} height={h} />
      ) : (
        <g>
          <rect
            x={4}
            y={4}
            width={w - 8}
            height={h - 8}
            rx={10}
            fill="#1e293b"
            stroke={active || isSimulating ? "#38bdf8" : "#64748b"}
            strokeWidth={3}
          />
          <text
            x={w / 2}
            y={h / 2 + 5}
            textAnchor="middle"
            fill="#f8fafc"
            fontSize={16}
            fontFamily="monospace"
            fontWeight="700"
          >
            {label}
          </text>
        </g>
      )}
    </g>
  );
}

function BreadboardSvg({
  board,
  hoveredNet,
  onHoverHole,
  onHoleClick,
  onStartDragBoard,
}) {
  const isPerf =
    board.modelId === "physical.perfboard" || board.modelId === "breadboard.perfboard";
  const w = isPerf ? 420 : BOARD_WIDTH;
  const h = isPerf ? 260 : BOARD_HEIGHT;
  const holes = isPerf ? PERFBOARD_HOLES : ALL_830_HOLES;

  return (
    <g transform={`translate(${board.x}, ${board.y})`}>
      <rect
        x={0}
        y={0}
        width={w}
        height={h}
        rx={8}
        fill={isPerf ? "#14532d" : "#f8fafc"}
        stroke={isPerf ? "#166534" : "#cbd5e1"}
        strokeWidth={2}
        style={{ cursor: "move" }}
        onMouseDown={(e) => {
          e.stopPropagation();
          onStartDragBoard?.(e, board);
        }}
      />
      {!isPerf && (
        <g pointerEvents="none">
          <line x1={20} y1={11} x2={w - 20} y2={11} stroke="#ef4444" strokeWidth={2} />
          <line x1={20} y1={40} x2={w - 20} y2={40} stroke="#3b82f6" strokeWidth={2} />
          <rect x={12} y={138} width={w - 24} height={22} rx={3} fill="#e2e8f0" />
          <line x1={20} y1={257} x2={w - 20} y2={257} stroke="#ef4444" strokeWidth={2} />
          <line x1={20} y1={286} x2={w - 20} y2={286} stroke="#3b82f6" strokeWidth={2} />
        </g>
      )}
      {holes.map((hole) => {
        const fullNet = `${board.id}:${hole.net}`;
        const isNetLit = hoveredNet && hoveredNet === fullNet;
        return (
          <g
            key={hole.id}
            transform={`translate(${hole.x}, ${hole.y})`}
            style={{ cursor: "crosshair" }}
            onMouseEnter={() => onHoverHole?.({ ...hole, boardId: board.id, worldNet: fullNet })}
            onMouseLeave={() => onHoverHole?.(null)}
            onMouseDown={(e) => {
              e.stopPropagation();
              onHoleClick?.({
                boardId: board.id,
                holeId: hole.id,
                net: hole.net,
                x: hole.x,
                y: hole.y,
              });
            }}
          >
            {isNetLit && (
              <circle
                r={6.5}
                fill="rgba(56, 189, 248, 0.28)"
                stroke="#0284c7"
                strokeWidth={1.2}
                pointerEvents="none"
              />
            )}
            <rect
              x={-4}
              y={-4}
              width={8}
              height={8}
              rx={1.5}
              fill={isNetLit ? "#0284c7" : isPerf ? "#ca8a04" : "#334155"}
              stroke={isNetLit ? "#38bdf8" : isPerf ? "#fef08a" : "#94a3b8"}
              strokeWidth={0.8}
            />
            <circle r={6.5} fill="transparent" />
          </g>
        );
      })}
    </g>
  );
}

export default function Tinkercad2DCanvas({
  components = [],
  wires = [],
  selectedComponentId,
  selectedWireId,
  activeWireColor = "#22c55e",
  onSelectComponent,
  onSelectWire,
  onMoveComponent,
  onAddWire,
  onDropNewComponent,
  onCancelWireMode,
}) {
  usePortCalibrationVersion();

  const svgRef = useRef(null);
  const [pan, setPan] = useState({ x: 50, y: 45 });
  const [zoom, setZoom] = useState(0.95);
  const [panning, setPanning] = useState(null);
  const [draggingComp, setDraggingComp] = useState(null);
  const [snapPreviewHoles, setSnapPreviewHoles] = useState([]);
  const [pendingWireStart, setPendingWireStart] = useState(null);
  const [pointerWorld, setPointerWorld] = useState(null);
  const [hoveredPort, setHoveredPort] = useState(null);
  const [hoveredHole, setHoveredHole] = useState(null);

  const boards = useMemo(
    () =>
      components.filter((c) => {
        const id = c.modelId || c.type;
        return (
          id === "physical.breadboard_830" ||
          id === "physical.perfboard" ||
          id === "breadboard.perfboard"
        );
      }),
    [components]
  );

  const placedParts = useMemo(
    () =>
      components.filter((c) => {
        const id = c.modelId || c.type;
        return (
          id !== "physical.breadboard_830" &&
          id !== "physical.perfboard" &&
          id !== "breadboard.perfboard"
        );
      }),
    [components]
  );

  const activeHoveredNet = hoveredPort?.worldNet || hoveredHole?.worldNet || null;

  const clientToWorld = (clientX, clientY) => {
    const rect = svgRef.current?.getBoundingClientRect();
    if (!rect) return { x: 0, y: 0 };
    return {
      x: (clientX - rect.left - pan.x) / zoom,
      y: (clientY - rect.top - pan.y) / zoom,
    };
  };

  const handleStartOrFinishWire = (endpoint) => {
    if (!pendingWireStart) {
      setPendingWireStart(endpoint);
      return;
    }
    onAddWire?.({
      id: `wire_${Date.now()}_${Math.random().toString(36).slice(2, 6)}`,
      from: pendingWireStart,
      to: endpoint,
      color: activeWireColor,
    });
    setPendingWireStart(null);
  };

  const handleMouseMove = (e) => {
    const wPos = clientToWorld(e.clientX, e.clientY);
    setPointerWorld(wPos);

    if (panning) {
      setPan({
        x: panning.origPanX + (e.clientX - panning.startX),
        y: panning.origPanY + (e.clientY - panning.startY),
      });
      return;
    }

    if (draggingComp) {
      const comp = components.find((c) => c.id === draggingComp.id);
      if (!comp) return;
      const rawX = wPos.x - draggingComp.offsetX;
      const rawY = wPos.y - draggingComp.offsetY;

      if (draggingComp.isBoard) {
        onMoveComponent?.(comp.id, Math.round(rawX), Math.round(rawY));
        return;
      }

      const spec = getCalibratedSpec(comp.modelId || comp.type);
      const snapped = snapComponentToBreadboard(comp, rawX, rawY, boards, spec);
      setSnapPreviewHoles(snapped.snappedHoles);
      onMoveComponent?.(comp.id, snapped.x, snapped.y);
    }
  };

  const handleMouseUp = () => {
    setPanning(null);
    setDraggingComp(null);
    setSnapPreviewHoles([]);
  };

  const pendingStartPos = pendingWireStart
    ? resolveEndpointPosition(pendingWireStart, components, boards)
    : null;

  return (
    <div
      style={{
        position: "relative",
        flex: 1,
        height: "100%",
        backgroundColor: "#020617",
        overflow: "hidden",
        userSelect: "none",
      }}
      onDragOver={(e) => e.preventDefault()}
      onDrop={(e) => {
        e.preventDefault();
        const modelId = e.dataTransfer.getData("application/x-circuit-model");
        if (!modelId) return;
        const wPos = clientToWorld(e.clientX, e.clientY);
        const spec = getCalibratedSpec(modelId);
        const rawX = wPos.x - (spec?.width || 80) / 2;
        const rawY = wPos.y - (spec?.height || 60) / 2;
        const snapped = snapComponentToBreadboard({ modelId }, rawX, rawY, boards, spec);
        onDropNewComponent?.(modelId, snapped.x, snapped.y);
      }}
    >
      <svg
        ref={svgRef}
        style={{ width: "100%", height: "100%", display: "block" }}
        onWheel={(e) => {
          e.preventDefault();
          const factor = e.deltaY < 0 ? 1.1 : 0.9;
          setZoom((z) => Math.max(0.35, Math.min(2.5, z * factor)));
        }}
        onMouseDown={(e) => {
          const wPos = clientToWorld(e.clientX, e.clientY);
          if (pendingWireStart) {
            const hole = findNearestBoardHole(wPos.x, wPos.y, boards, 10);
            if (hole) {
              handleStartOrFinishWire({
                boardId: hole.boardId,
                holeId: hole.id,
                net: hole.net,
                x: hole.x,
                y: hole.y,
              });
              return;
            }
            setPendingWireStart(null);
            onCancelWireMode?.();
            return;
          }

          const hitWire = wires.find((w) =>
            hitTestWire(wPos.x, wPos.y, w, components, boards, 7)
          );
          if (hitWire) {
            onSelectWire?.(hitWire.id);
            return;
          }

          onSelectComponent?.(null);
          onSelectWire?.(null);
          setPanning({
            startX: e.clientX,
            startY: e.clientY,
            origPanX: pan.x,
            origPanY: pan.y,
          });
        }}
        onMouseMove={handleMouseMove}
        onMouseUp={handleMouseUp}
      >
        <defs>
          <pattern id="canvasGrid" width={30} height={30} patternUnits="userSpaceOnUse">
            <path d="M 30 0 L 0 0 0 30" fill="none" stroke="#0f172a" strokeWidth={1} />
          </pattern>
        </defs>
        <rect width="100%" height="100%" fill="url(#canvasGrid)" />

        <g transform={`translate(${pan.x}, ${pan.y}) scale(${zoom})`}>
          {boards.map((board) => (
            <BreadboardSvg
              key={board.id}
              board={board}
              hoveredNet={activeHoveredNet}
              onHoverHole={setHoveredHole}
              onHoleClick={handleStartOrFinishWire}
              onStartDragBoard={(e, b) => {
                const wPos = clientToWorld(e.clientX, e.clientY);
                onSelectComponent?.(b.id);
                setDraggingComp({
                  id: b.id,
                  isBoard: true,
                  offsetX: wPos.x - b.x,
                  offsetY: wPos.y - b.y,
                });
              }}
            />
          ))}

          {placedParts.map((comp) => {
            const spec = getCalibratedSpec(comp.modelId || comp.type);
            if (!spec) return null;
            const isSelected = comp.id === selectedComponentId;
            const rot = comp.rotation || 0;
            const cx = spec.width / 2;
            const cy = spec.height / 2;
            const hb = spec.hitbox || { x: 0, y: 0, width: spec.width, height: spec.height };
            const worldPorts = getAllComponentWorldPorts(comp, spec);

            return (
              <g key={comp.id}>
                <g transform={`translate(${comp.x}, ${comp.y}) rotate(${rot}, ${cx}, ${cy})`}>
                  {spec.imageUrl ? (
                    <TrimmedComponentImage
                      imageUrl={spec.imageUrl}
                      width={spec.width}
                      height={spec.height}
                    />
                  ) : (
                    <g pointerEvents="none">
                      <rect
                        x={hb.x}
                        y={hb.y}
                        width={hb.width}
                        height={hb.height}
                        rx={4}
                        fill="#1e293b"
                        stroke="#64748b"
                        strokeWidth={1.5}
                      />
                      <text
                        x={cx}
                        y={cy + 4}
                        textAnchor="middle"
                        fill="#e2e8f0"
                        fontSize={10}
                        fontFamily="monospace"
                      >
                        {spec.label || spec.id.split(".")[1]}
                      </text>
                    </g>
                  )}

                  <rect
                    x={hb.x}
                    y={hb.y}
                    width={hb.width}
                    height={hb.height}
                    rx={4}
                    fill="transparent"
                    stroke={isSelected ? "#38bdf8" : "transparent"}
                    strokeWidth={isSelected ? 2 : 0}
                    strokeDasharray={isSelected ? "4 2" : undefined}
                    pointerEvents="all"
                    style={{ cursor: "grab" }}
                    onMouseDown={(e) => {
                      e.stopPropagation();
                      const wPos = clientToWorld(e.clientX, e.clientY);
                      onSelectComponent?.(comp.id);
                      setDraggingComp({
                        id: comp.id,
                        isBoard: false,
                        offsetX: wPos.x - comp.x,
                        offsetY: wPos.y - comp.y,
                      });
                    }}
                  />
                </g>

                {worldPorts.map((wp) => {
                  const portKey = `${comp.id}:${wp.portName}`;
                  const insertedHole = findNearestBoardHole(wp.x, wp.y, boards, 2.5);
                  const isHovered = hoveredPort?.key === portKey;
                  return (
                    <g
                      key={portKey}
                      transform={`translate(${wp.x}, ${wp.y})`}
                      style={{ cursor: "crosshair" }}
                      onMouseEnter={() =>
                        setHoveredPort({
                          key: portKey,
                          worldNet: insertedHole?.worldNet || null,
                        })
                      }
                      onMouseLeave={() => setHoveredPort(null)}
                      onMouseDown={(e) => {
                        e.stopPropagation();
                        handleStartOrFinishWire({
                          componentId: comp.id,
                          portName: wp.portName,
                        });
                      }}
                    >
                      <circle
                        r={isHovered ? 6 : 4.2}
                        fill={insertedHole ? "#10b981" : "#f59e0b"}
                        stroke="#0f172a"
                        strokeWidth={1.4}
                      />
                      {isHovered && (
                        <g transform="translate(0, -15)" pointerEvents="none">
                          <rect
                            x={-38}
                            y={-11}
                            width={76}
                            height={15}
                            rx={3}
                            fill="#0f172a"
                            stroke="#38bdf8"
                            strokeWidth={1}
                          />
                          <text
                            textAnchor="middle"
                            y={0}
                            fill="#f8fafc"
                            fontSize={9}
                            fontFamily="monospace"
                          >
                            {insertedHole ? `${wp.label} [${insertedHole.id}]` : wp.label}
                          </text>
                        </g>
                      )}
                    </g>
                  );
                })}
              </g>
            );
          })}

          {snapPreviewHoles.map(({ portName, hole }) => (
            <circle
              key={`snap_${portName}_${hole.id}`}
              cx={hole.worldX}
              cy={hole.worldY}
              r={7}
              fill="rgba(16, 185, 129, 0.25)"
              stroke="#10b981"
              strokeWidth={2}
              pointerEvents="none"
            />
          ))}

          {wires.map((wire) => {
            const p1 = resolveEndpointPosition(wire.from, components, boards);
            const p2 = resolveEndpointPosition(wire.to, components, boards);
            if (!p1 || !p2) return null;
            const d = computeOrthogonalWirePath(p1, p2, wire.waypoints);
            const isSel = wire.id === selectedWireId;
            return (
              <g key={wire.id} pointerEvents="none">
                {isSel && (
                  <path
                    d={d}
                    fill="none"
                    stroke="#38bdf8"
                    strokeWidth={6}
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    opacity={0.5}
                  />
                )}
                <path
                  d={d}
                  fill="none"
                  stroke={wire.color || "#22c55e"}
                  strokeWidth={2.8}
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
                <circle cx={p1.x} cy={p1.y} r={3.5} fill={wire.color || "#22c55e"} />
                <circle cx={p2.x} cy={p2.y} r={3.5} fill={wire.color || "#22c55e"} />
              </g>
            );
          })}

          {pendingStartPos && pointerWorld && (
            <path
              d={computeOrthogonalWirePath(pendingStartPos, pointerWorld)}
              fill="none"
              stroke={activeWireColor}
              strokeWidth={2.5}
              strokeDasharray="5 4"
              pointerEvents="none"
            />
          )}
        </g>
      </svg>

      {pendingWireStart && (
        <div
          style={{
            position: "absolute",
            top: 12,
            left: "50%",
            transform: "translateX(-50%)",
            backgroundColor: "rgba(15, 23, 42, 0.95)",
            border: "1px solid #38bdf8",
            color: "#e0f2fe",
            padding: "6px 12px",
            borderRadius: 999,
            fontSize: 12,
            display: "flex",
            alignItems: "center",
            gap: 8,
          }}
        >
          <span>Click destination pin or breadboard hole</span>
          <span
            role="button"
            tabIndex={0}
            onClick={() => setPendingWireStart(null)}
            style={{
              padding: "2px 7px",
              borderRadius: 4,
              backgroundColor: "#1e293b",
              color: "#94a3b8",
              cursor: "pointer",
              fontSize: 11,
            }}
          >
            Cancel
          </span>
        </div>
      )}

      {hoveredHole && (
        <div
          style={{
            position: "absolute",
            bottom: 12,
            right: 12,
            backgroundColor: "rgba(15, 23, 42, 0.92)",
            border: "1px solid #1e293b",
            padding: "5px 10px",
            borderRadius: 6,
            fontSize: 11,
            fontFamily: "monospace",
            color: "#38bdf8",
          }}
        >
          Hole {hoveredHole.id} | Net {hoveredHole.net}
        </div>
      )}

      <div
        style={{
          position: "absolute",
          bottom: 12,
          left: 12,
          display: "flex",
          alignItems: "center",
          gap: 8,
          backgroundColor: "rgba(15, 23, 42, 0.92)",
          border: "1px solid #1e293b",
          padding: "5px 10px",
          borderRadius: 8,
          fontSize: 12,
          color: "#cbd5e1",
        }}
      >
        <span
          role="button"
          tabIndex={0}
          onClick={() => setZoom((z) => Math.max(0.35, z - 0.15))}
          style={{ cursor: "pointer", padding: "0 4px" }}
        >
          -
        </span>
        <span style={{ fontFamily: "monospace" }}>{Math.round(zoom * 100)}%</span>
        <span
          role="button"
          tabIndex={0}
          onClick={() => setZoom((z) => Math.min(2.5, z + 0.15))}
          style={{ cursor: "pointer", padding: "0 4px" }}
        >
          +
        </span>
        <span
          role="button"
          tabIndex={0}
          onClick={() => {
            setPan({ x: 50, y: 45 });
            setZoom(0.95);
          }}
          style={{
            marginLeft: 4,
            paddingLeft: 8,
            borderLeft: "1px solid #334155",
            color: "#94a3b8",
            cursor: "pointer",
          }}
        >
          Reset
        </span>
      </div>
    </div>
  );
}

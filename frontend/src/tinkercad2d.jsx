import React, { useEffect, useMemo, useRef, useState } from "react";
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

function useSmoothedValue(target, { mode = "quadratic", windowMs = 200, fps = 60, minVal = -Infinity, maxVal = Infinity, enabled = true } = {}) {
  const numTarget = Number(target ?? 0);
  const [displayVal, setDisplayVal] = React.useState(numTarget);
  const stateRef = React.useRef({
    cur: numTarget,
    virt: numTarget,
    target: numTarget,
    lastArrival: performance.now(),
    emaDt: Math.max(60, windowMs),
    estVel: 0, // units per ms
    initialized: false,
  });

  React.useEffect(() => {
    const now = performance.now();
    const s = stateRef.current;
    if (!enabled || !Number.isFinite(numTarget)) {
      s.cur = s.virt = s.target = numTarget;
      s.estVel = 0;
      s.lastArrival = now;
      s.initialized = true;
      setDisplayVal(numTarget);
      return;
    }
    if (!s.initialized) {
      s.cur = s.virt = s.target = numTarget;
      s.estVel = 0;
      s.lastArrival = now;
      s.initialized = true;
      setDisplayVal(numTarget);
      return;
    }
    if (Math.abs(numTarget - s.target) > 1e-5) {
      const elapsed = now - s.lastArrival;
      if (elapsed >= 25 && elapsed <= 800) {
        s.emaDt = Math.min(500, Math.max(55, s.emaDt * 0.7 + elapsed * 0.3));
        const instVel = (numTarget - s.target) / elapsed;
        // Immediately flip estimated velocity on turnaround so there is zero overshoot
        if (s.estVel * instVel < 0) {
          s.estVel = instVel;
        } else {
          s.estVel = s.estVel * 0.4 + instVel * 0.6;
        }
      }
      s.target = numTarget;
      s.lastArrival = now;
    }
  }, [numTarget, enabled]);

  React.useEffect(() => {
    if (!enabled) return;
    let rafId;
    let lastFrame = performance.now();

    const step = (now) => {
      const rawDt = now - lastFrame;
      if (rawDt < 32) {
        rafId = requestAnimationFrame(step);
        return;
      }
      const dtMs = Math.min(64, Math.max(1, rawDt));
      lastFrame = now;
      const s = stateRef.current;

      const sinceArrival = now - s.lastArrival;
      const leadFactor = mode === "linear" ? 0.35 : 0.55;
      const leadMs = Math.min(sinceArrival, s.emaDt * 1.15) * leadFactor;
      const goal = s.target + s.estVel * leadMs;
      if (Math.abs(goal - s.virt) < 1e-4 && Math.abs(s.cur - s.virt) < 1e-4) {
        rafId = requestAnimationFrame(step);
        return;
      }

      const tau = Math.max(55, s.emaDt * (mode === "linear" ? 0.45 : 0.55));
      const alpha = 1.0 - Math.exp(-dtMs / tau);
      s.virt = s.virt + alpha * (goal - s.virt);

      let nextVal = Math.min(maxVal, Math.max(minVal, s.virt));
      s.cur = nextVal;
      setDisplayVal((prev) => (Math.abs(prev - nextVal) > 0.05 ? nextVal : prev));
      rafId = requestAnimationFrame(step);
    };

    rafId = requestAnimationFrame(step);
    return () => cancelAnimationFrame(rafId);
  }, [enabled, mode, fps, minVal, maxVal]);

  return enabled ? displayVal : numTarget;
}

function useAnimatedServoAngle(comp, state, isSimRunning) {
  const restAngle = Number(comp.parameters?.angle ?? 90);
  const hasManual =
    comp.parameters?.manual_angle !== undefined && comp.parameters?.manual_angle !== null;
  const manualLocked =
    Boolean(comp.parameters?.manual_override) || (!isSimRunning && hasManual);

  const rawTarget = manualLocked && hasManual
    ? Number(comp.parameters.manual_angle)
    : !isSimRunning
      ? restAngle
      : Number(state?.angle ?? restAngle);

  const clamped = Number.isFinite(rawTarget)
    ? Math.max(0, Math.min(180, rawTarget))
    : 90;

  return Math.round(clamped * 10) / 10;
}

function TinkercadServoOverlay({ comp, spec, state, isSimRunning, w, h, cx }) {
  const angle = useAnimatedServoAngle(comp, state, isSimRunning);
  return (
    <g pointerEvents="none">
      {(!spec?.imageUrl?.includes("micro-servo-sg90") && !spec?.imageUrl?.includes("servo-motor")) && (
        <g transform={`translate(${w * 0.73}, ${h * 0.50}) rotate(${angle - 90})`}>
          <rect x={-4} y={-22} width={8} height={26} rx={4} fill="#f1f5f9" stroke="#64748b" strokeWidth={1} />
          <circle r={4.5} fill="#cbd5e1" stroke="#475569" strokeWidth={0.9} />
        </g>
      )}
      <rect x={cx - 22} y={spec?.imageUrl === "/components/servo-motor.png" ? -25 : -15} width={44} height={13} rx={3} fill="rgba(2,6,23,0.88)" stroke="#38bdf8" strokeWidth={0.8} />
      <text x={cx} y={spec?.imageUrl === "/components/servo-motor.png" ? -16 : -6} textAnchor="middle" fill="#e2e8f0" fontSize={8.5} fontFamily="monospace" fontWeight="700">
        {Math.round(angle)}°
      </text>
    </g>
  );
}

const STD_SERVO_ARM_D =
  "M 6.2 -6.8 Q 9.0 -5.9 11.4 -5.45 L 33.29 -3.79 A 3.8 3.8 0 0 1 33.29 3.79 L 11.4 5.45 Q 9.0 5.9 6.2 6.8 Z";
const STD_SERVO_ARM_CROWN_D =
  "M 9.2 -4.0 L 32.0 -2.55 A 1.45 1.45 0 0 1 32.0 0.35 L 9.2 -0.35 Z";
const STD_SERVO_ARM_SHADE_D =
  "M 9.5 2.0 L 32.0 1.45 L 32.0 2.95 L 9.5 4.4 Z";
const STD_SERVO_ANGLES = [0, 90, 180, 270];
const STD_SERVO_HOLES = [
  { r: 13.2, hr: 1.24 },
  { r: 18.2, hr: 1.24 },
  { r: 23.2, hr: 1.20 },
  { r: 28.2, hr: 1.15 },
  { r: 33.0, hr: 1.08 },
];

const StdServoBodyStatic = React.memo(function StdServoBodyStatic({ uid }) {
  return (
    <g>
      <defs>
        {/* Soft cast shadow under the entire servo */}
        <filter id={`${uid}_bsh`} filterUnits="userSpaceOnUse" x="-6" y="4" width="180" height="62">
          <feGaussianBlur in="SourceAlpha" stdDeviation="1.65" />
          <feOffset dx="0.8" dy="1.7" />
          <feComponentTransfer>
            <feFuncA type="linear" slope="0.58" />
          </feComponentTransfer>
        </filter>

        {/* Fine matte glass-filled ABS micro-grain */}
        <filter id={`${uid}_grain`} filterUnits="userSpaceOnUse" x="48" y="9" width="115" height="43">
          <feTurbulence type="fractalNoise" baseFrequency="1.45" numOctaves="3" seed="11" stitchTiles="stitch" result="n" />
          <feColorMatrix
            in="n"
            type="matrix"
            values="0.48 0 0 0 0.14  0.48 0 0 0 0.14  0.48 0 0 0 0.14  0 0 0 0.095 0"
          />
        </filter>

        {/* Main matte black chassis chamfer + top face gradients */}
        <linearGradient id={`${uid}_shell`} x1="0" y1="9" x2="0" y2="51.8" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#4c535e" />
          <stop offset="6%" stopColor="#262a31" />
          <stop offset="16%" stopColor="#1b1e24" />
          <stop offset="78%" stopColor="#14171c" />
          <stop offset="94%" stopColor="#0f1115" />
          <stop offset="100%" stopColor="#080a0d" />
        </linearGradient>

        <linearGradient id={`${uid}_topface`} x1="48" y1="10" x2="162" y2="51" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#262b32" />
          <stop offset="38%" stopColor="#1b1f25" />
          <stop offset="75%" stopColor="#15181d" />
          <stop offset="100%" stopColor="#101216" />
        </linearGradient>

        <linearGradient id={`${uid}_topspec`} x1="48" y1="0" x2="163" y2="0" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#ffffff" stopOpacity="0.16" />
          <stop offset="12%" stopColor="#cfd6e0" stopOpacity="0.42" />
          <stop offset="55%" stopColor="#9aa3b2" stopOpacity="0.28" />
          <stop offset="88%" stopColor="#828c9c" stopOpacity="0.18" />
          <stop offset="100%" stopColor="#ffffff" stopOpacity="0.06" />
        </linearGradient>

        {/* Cylindrical Dupont connector shading */}
        <linearGradient id={`${uid}_plug`} x1="0" y1="20.2" x2="0" y2="40.6" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#454c57" />
          <stop offset="12%" stopColor="#262b33" />
          <stop offset="50%" stopColor="#1c2026" />
          <stop offset="88%" stopColor="#121519" />
          <stop offset="100%" stopColor="#090b0e" />
        </linearGradient>

        {/* Cylindrical ribbon cables */}
        <linearGradient id={`${uid}_w_brn`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#241309" />
          <stop offset="22%" stopColor="#724326" />
          <stop offset="36%" stopColor="#a9724e" />
          <stop offset="58%" stopColor="#5d351d" />
          <stop offset="100%" stopColor="#1f1007" />
        </linearGradient>
        <linearGradient id={`${uid}_w_red`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#470c0c" />
          <stop offset="22%" stopColor="#c72828" />
          <stop offset="36%" stopColor="#f26b62" />
          <stop offset="58%" stopColor="#a31c1c" />
          <stop offset="100%" stopColor="#3b0808" />
        </linearGradient>
        <linearGradient id={`${uid}_w_org`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#4f2604" />
          <stop offset="22%" stopColor="#db7612" />
          <stop offset="36%" stopColor="#faba69" />
          <stop offset="58%" stopColor="#b95d0a" />
          <stop offset="100%" stopColor="#401d03" />
        </linearGradient>

        {/* Cable end AO */}
        <linearGradient id={`${uid}_w_ao`} x1="23.5" y1="0" x2="46.2" y2="0" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#000000" stopOpacity="0.58" />
          <stop offset="18%" stopColor="#000000" stopOpacity="0" />
          <stop offset="82%" stopColor="#000000" stopOpacity="0" />
          <stop offset="100%" stopColor="#000000" stopOpacity="0.62" />
        </linearGradient>

        {/* Output gear turret & dark cavity */}
        <radialGradient id={`${uid}_turret`} cx="40%" cy="35%" r="65%">
          <stop offset="0%" stopColor="#49505c" />
          <stop offset="38%" stopColor="#262b33" />
          <stop offset="72%" stopColor="#16191e" />
          <stop offset="100%" stopColor="#0b0d10" />
        </radialGradient>
        <linearGradient id={`${uid}_turret_rim`} x1="108" y1="13" x2="142" y2="48" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#656e7d" stopOpacity="0.55" />
          <stop offset="45%" stopColor="#262b33" stopOpacity="0.2" />
          <stop offset="100%" stopColor="#07080b" stopOpacity="0.85" />
        </linearGradient>
        <radialGradient id={`${uid}_cavity`} cx="55%" cy="58%" r="55%">
          <stop offset="0%" stopColor="#181b21" />
          <stop offset="65%" stopColor="#090b0e" />
          <stop offset="100%" stopColor="#040506" />
        </radialGradient>
        <linearGradient id={`${uid}_flute`} x1="0" y1="0" x2="1" y2="0">
          <stop offset="0%" stopColor="#0a0c10" />
          <stop offset="55%" stopColor="#111419" />
          <stop offset="82%" stopColor="#20242c" />
          <stop offset="100%" stopColor="#3c434f" stopOpacity="0.65" />
        </linearGradient>
        <linearGradient id={`${uid}_plate`} x1="77" y1="15" x2="103" y2="46" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#1c2026" />
          <stop offset="50%" stopColor="#15181d" />
          <stop offset="100%" stopColor="#111317" />
        </linearGradient>

        {/* Recessed black-oxide corner screw shading */}
        <radialGradient id={`${uid}_screw_well`} cx="50%" cy="50%" r="50%">
          <stop offset="58%" stopColor="#050608" />
          <stop offset="85%" stopColor="#0f1216" />
          <stop offset="100%" stopColor="#1b1f25" stopOpacity="0" />
        </radialGradient>
        <linearGradient id={`${uid}_screw_rim`} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#07090b" />
          <stop offset="55%" stopColor="#242931" />
          <stop offset="100%" stopColor="#586170" />
        </linearGradient>
        <linearGradient id={`${uid}_screw_hd`} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#77808f" />
          <stop offset="30%" stopColor="#343a44" />
          <stop offset="68%" stopColor="#181b21" />
          <stop offset="100%" stopColor="#464d59" />
        </linearGradient>
        <filter id={`${uid}_tsh`} filterUnits="userSpaceOnUse" x="103" y="8" width="46" height="46">
          <feGaussianBlur in="SourceAlpha" stdDeviation="1.3" />
          <feOffset dx="0.8" dy="1.3" />
          <feComponentTransfer>
            <feFuncA type="linear" slope="0.62" />
          </feComponentTransfer>
        </filter>
      </defs>

      {/* Subtle ambient drop shadow under full servo */}
      <g filter={`url(#${uid}_bsh)`}>
        <rect x={1.2} y={20.2} width={22.8} height={20.4} rx={1.6} fill="#000" />
        <rect x={23.5} y={22.8} width={24.5} height={15.2} fill="#000" />
        <rect x={48.2} y={9.0} width={114.8} height={42.8} rx={3.0} fill="#000" />
      </g>

      {/* 3-conductor molded ribbon cable */}
      {[
        { y: 25.0, g: `${uid}_w_brn` },
        { y: 30.4, g: `${uid}_w_red` },
        { y: 35.8, g: `${uid}_w_org` },
      ].map((w) => (
        <rect key={w.y} x={23.4} y={w.y - 2.1} width={23.4} height={4.2} fill={`url(#${w.g})`} />
      ))}
      <rect x={23.4} y={22.9} width={23.4} height={15.0} fill={`url(#${uid}_w_ao)`} />
      {/* Dark bonded seam grooves between cables */}
      <line x1={23.4} y1={27.7} x2={46.4} y2={27.7} stroke="#0a0c0e" strokeWidth={0.55} opacity="0.72" />
      <line x1={23.4} y1={33.1} x2={46.4} y2={33.1} stroke="#0a0c0e" strokeWidth={0.55} opacity="0.72" />

      {/* Dupont 3-pin matte black female connector */}
      <rect x={1.1} y={20.2} width={22.9} height={20.4} rx={1.5} fill={`url(#${uid}_plug)`} />
      <line x1={2.6} y1={20.55} x2={22.4} y2={20.55} stroke="#7d8696" strokeWidth={0.45} opacity="0.4" />
      <line x1={2.6} y1={40.25} x2={22.4} y2={40.25} stroke="#040506" strokeWidth={0.6} opacity="0.85" />
      {[16.4, 19.0, 21.6].map((rx) => (
        <g key={rx}>
          <rect x={rx} y={21.9} width={0.85} height={17.0} rx={0.25} fill="#0e1014" />
          <line x1={rx + 1.05} y1={22.1} x2={rx + 1.05} y2={38.7} stroke="#525a68" strokeWidth={0.35} opacity="0.45" />
        </g>
      ))}
      {[25.0, 30.4, 35.8].map((py) => (
        <g key={py}>
          <rect x={1.7} y={py - 1.65} width={9.6} height={3.3} rx={0.45} fill="#090b0f" />
          <line x1={2.1} y1={py + 1.5} x2={10.9} y2={py + 1.5} stroke="#4b5362" strokeWidth={0.3} opacity="0.55" />
          <rect x={2.1} y={py - 0.85} width={3.4} height={1.7} rx={0.25} fill="#8d96a6" opacity="0.72" />
          <rect x={2.3} y={py - 0.55} width={2.8} height={0.5} fill="#dce3ed" opacity="0.65" />
        </g>
      ))}

      {/* Elastomer strain-relief boot entering chassis */}
      <rect x={45.4} y={20.5} width={4.6} height={19.8} rx={1.3} fill="#14171c" />
      <line x1={46.3} y1={20.85} x2={49.0} y2={20.85} stroke="#5c6573" strokeWidth={0.4} opacity="0.45" />
      {[25.0, 30.4, 35.8].map((py) => (
        <rect key={py} x={45.8} y={py - 1.75} width={2.9} height={3.5} rx={0.7} fill="#1c2027" />
      ))}

      {/* Main matte black ABS servo housing */}
      <rect x={48.2} y={9.0} width={114.8} height={42.8} rx={3.0} fill={`url(#${uid}_shell)`} />
      <rect x={49.7} y={10.5} width={111.8} height={39.8} rx={2.0} fill={`url(#${uid}_topface)`} />
      {/* Subtle parting seam recessed inside bevel */}
      <rect x={49.85} y={10.65} width={111.5} height={39.5} rx={1.95} fill="none" stroke="#080a0d" strokeWidth={0.65} opacity="0.82" />
      {/* Matte pebble micro-texture overlay */}
      <rect x={49.8} y={10.6} width={111.6} height={39.6} rx={1.9} filter={`url(#${uid}_grain)`} opacity="0.95" />
      {/* Directional top/left chamfer specular catchlight (no cartoon box stroke) */}
      <line x1={51.2} y1={9.3} x2={160.0} y2={9.3} stroke={`url(#${uid}_topspec)`} strokeWidth={0.55} />
      <line x1={48.5} y1={12.0} x2={48.5} y2={48.8} stroke="#697280" strokeWidth={0.35} opacity="0.22" />
      <line x1={51.2} y1={51.5} x2={160.0} y2={51.5} stroke="#040507" strokeWidth={0.65} opacity="0.72" />

      {/* Left molded grip / stiffening flutes */}
      {[58.2, 61.6, 65.0, 68.4, 71.8].map((rx) => (
        <rect key={rx} x={rx} y={14.6} width={1.9} height={31.6} rx={0.65} fill={`url(#${uid}_flute)`} />
      ))}

      {/* Subtle recessed matte top nameplate panel */}
      <rect x={76.8} y={15.0} width={26.4} height={30.8} rx={1.3} fill={`url(#${uid}_plate)`} />
      <line x1={77.8} y1={15.1} x2={102.2} y2={15.1} stroke="#08090c" strokeWidth={0.55} opacity="0.8" />
      <line x1={77.8} y1={45.75} x2={102.2} y2={45.75} stroke="#444c59" strokeWidth={0.4} opacity="0.4" />

      {/* 4 recessed countersunk black-oxide corner Phillips screws */}
      {[
        [53.6, 14.2],
        [53.6, 46.6],
        [157.6, 14.2],
        [157.6, 46.6],
      ].map(([sx, sy]) => (
        <g key={`${sx}_${sy}`}>
          <circle cx={sx} cy={sy} r={2.65} fill={`url(#${uid}_screw_well)`} />
          <circle cx={sx} cy={sy} r={2.15} fill="none" stroke={`url(#${uid}_screw_rim)`} strokeWidth={0.45} opacity="0.82" />
          <circle cx={sx} cy={sy} r={1.62} fill={`url(#${uid}_screw_hd)`} />
          <line x1={sx - 0.85} y1={sy} x2={sx + 0.85} y2={sy} stroke="#0b0d11" strokeWidth={0.48} strokeLinecap="round" />
          <line x1={sx} y1={sy - 0.85} x2={sx} y2={sy + 0.85} stroke="#0b0d11" strokeWidth={0.48} strokeLinecap="round" />
          <circle cx={sx - 0.55} cy={sy - 0.55} r={0.32} fill="#cfd8e3" opacity="0.55" />
        </g>
      ))}

      {/* Stepped machined circular output-gear turret */}
      <circle cx={125.0} cy={30.4} r={18.8} fill="#000" filter={`url(#${uid}_tsh)`} />
      <circle cx={125.0} cy={30.4} r={18.8} fill={`url(#${uid}_turret)`} />
      <circle cx={125.0} cy={30.4} r={18.6} fill="none" stroke={`url(#${uid}_turret_rim)`} strokeWidth={0.6} />
      <circle cx={125.0} cy={30.4} r={16.1} fill="none" stroke="#0c0e12" strokeWidth={0.7} opacity="0.85" />
      <circle cx={125.0} cy={30.4} r={15.3} fill="none" stroke="#3c4452" strokeWidth={0.35} opacity="0.4" />
      <circle cx={125.0} cy={30.4} r={12.8} fill={`url(#${uid}_cavity)`} />
      <circle cx={125.0} cy={30.4} r={12.6} fill="none" stroke="#454e5d" strokeWidth={0.35} opacity="0.28" />
      {/* Faint internal steel/brass spline rim deep in turret bore */}
      <circle cx={125.0} cy={30.4} r={8.9} fill="none" stroke="#5b523d" strokeWidth={0.55} strokeDasharray="0.9 0.7" opacity="0.45" />
    </g>
  );
});

function TinkercadServoSvg({ comp, spec, state, isSimRunning }) {
  const angle = useAnimatedServoAngle(comp, state, isSimRunning);
  const isStdServo = spec?.imageUrl === "/components/servo-motor.png";
  if (isStdServo) {
    const uid = `stdServo_${String(comp?.id || "s").replace(/[^a-zA-Z0-9_-]/g, "")}`;
    const rotDeg = angle - 90;
    const invRot = -rotDeg;

    const renderHornSolid = (fill) => (
      <>
        {STD_SERVO_ANGLES.map((deg) => (
          <path key={deg} d={STD_SERVO_ARM_D} transform={`rotate(${deg})`} fill={fill} />
        ))}
        <circle cx={0} cy={0} r={9.4} fill={fill} />
      </>
    );

    return (
      <svg
        x={0}
        y={0}
        width={spec.width}
        height={spec.height}
        viewBox="0 0 165 61"
        preserveAspectRatio="xMidYMid meet"
        overflow="visible"
        pointerEvents="none"
      >
        <defs>
          {/* Perforated horn silhouette mask (real see-through mounting holes) */}
          <mask id={`${uid}_hm`} maskUnits="userSpaceOnUse" x="-42" y="-42" width="84" height="84">
            <rect x="-42" y="-42" width="84" height="84" fill="#000000" />
            {renderHornSolid("#ffffff")}
            {STD_SERVO_ANGLES.map((deg) => (
              <g key={deg} transform={`rotate(${deg})`}>
                {STD_SERVO_HOLES.map(({ r, hr }) => (
                  <circle key={r} cx={r} cy={0} r={hr} fill="#000000" />
                ))}
              </g>
            ))}
          </mask>

          {/* World-space directional horn drop shadows */}
          <filter id={`${uid}_hsh`} filterUnits="userSpaceOnUse" x="-48" y="-48" width="96" height="96">
            <feGaussianBlur in="SourceAlpha" stdDeviation="1.45" />
            <feComponentTransfer>
              <feFuncA type="linear" slope="0.62" />
            </feComponentTransfer>
          </filter>
          <filter id={`${uid}_hcao`} filterUnits="userSpaceOnUse" x="-48" y="-48" width="96" height="96">
            <feGaussianBlur in="SourceAlpha" stdDeviation="0.45" />
            <feComponentTransfer>
              <feFuncA type="linear" slope="0.45" />
            </feComponentTransfer>
          </filter>

          {/* Counter-rotated world-space overhead studio gradients */}
          <linearGradient
            id={`${uid}_hl`}
            x1="-34"
            y1="-34"
            x2="34"
            y2="34"
            gradientUnits="userSpaceOnUse"
            gradientTransform={`rotate(${invRot})`}
          >
            <stop offset="0%" stopColor="#fbfaf6" />
            <stop offset="46%" stopColor="#e8e6de" />
            <stop offset="78%" stopColor="#cfcdc4" />
            <stop offset="100%" stopColor="#b5b3aa" />
          </linearGradient>

          <linearGradient
            id={`${uid}_hole_bev`}
            x1="-1.2"
            y1="-1.2"
            x2="1.2"
            y2="1.2"
            gradientUnits="userSpaceOnUse"
            gradientTransform={`rotate(${invRot})`}
          >
            <stop offset="0%" stopColor="#6f6d66" stopOpacity="0.88" />
            <stop offset="50%" stopColor="#c5c3ba" stopOpacity="0.4" />
            <stop offset="100%" stopColor="#ffffff" stopOpacity="0.92" />
          </linearGradient>

          <linearGradient
            id={`${uid}_hub_sk`}
            x1="-9.6"
            y1="-9.6"
            x2="9.6"
            y2="9.6"
            gradientUnits="userSpaceOnUse"
            gradientTransform={`rotate(${invRot})`}
          >
            <stop offset="0%" stopColor="#f2f0e9" />
            <stop offset="55%" stopColor="#d5d3ca" />
            <stop offset="100%" stopColor="#9c9a92" />
          </linearGradient>

          <linearGradient
            id={`${uid}_hub_top`}
            x1="-8.6"
            y1="-8.6"
            x2="8.6"
            y2="8.6"
            gradientUnits="userSpaceOnUse"
            gradientTransform={`rotate(${invRot})`}
          >
            <stop offset="0%" stopColor="#fcfbf7" />
            <stop offset="65%" stopColor="#e5e3db" />
            <stop offset="100%" stopColor="#c7c5bc" />
          </linearGradient>

          {/* Reversed gradient inside recessed screw counterbore */}
          <linearGradient
            id={`${uid}_well`}
            x1="-5.8"
            y1="-5.8"
            x2="5.8"
            y2="5.8"
            gradientUnits="userSpaceOnUse"
            gradientTransform={`rotate(${invRot})`}
          >
            <stop offset="0%" stopColor="#85837b" />
            <stop offset="52%" stopColor="#cfcdc4" />
            <stop offset="100%" stopColor="#f6f5f0" />
          </linearGradient>

          {/* Brushed stainless-steel pan-head Phillips screw */}
          <linearGradient
            id={`${uid}_st`}
            x1="-4.0"
            y1="-4.0"
            x2="4.0"
            y2="4.0"
            gradientUnits="userSpaceOnUse"
            gradientTransform={`rotate(${invRot})`}
          >
            <stop offset="0%" stopColor="#f8fafc" />
            <stop offset="28%" stopColor="#8f98a6" />
            <stop offset="50%" stopColor="#e5eaf0" />
            <stop offset="76%" stopColor="#565e6b" />
            <stop offset="100%" stopColor="#c1c9d4" />
          </linearGradient>
        </defs>

        {/* Memoized static servo chassis */}
        <StdServoBodyStatic uid={uid} />

        {/* 1. Fixed world-space soft cast shadow */}
        <g transform="translate(126.35, 32.55)" filter={`url(#${uid}_hsh)`}>
          <g transform={`rotate(${rotDeg})`} mask={`url(#${uid}_hm)`}>
            <rect x={-42} y={-42} width={84} height={84} fill="#000000" />
          </g>
        </g>

        {/* 2. Tight contact AO beneath blades */}
        <g transform="translate(125.35, 30.85)" filter={`url(#${uid}_hcao)`}>
          <g transform={`rotate(${rotDeg})`} mask={`url(#${uid}_hm)`}>
            <rect x={-42} y={-42} width={84} height={84} fill="#000000" />
          </g>
        </g>

        {/* 3. Molded nylon edge thickness wall */}
        <g transform="translate(125.22, 30.68)">
          <g transform={`rotate(${rotDeg})`} mask={`url(#${uid}_hm)`}>
            <rect x={-42} y={-42} width={84} height={84} fill="#8d8b82" />
          </g>
        </g>

        {/* 4. Sculpted pearl-ivory rotating cross horn */}
        <g transform={`translate(125.0, 30.4) rotate(${rotDeg})`}>
          <g mask={`url(#${uid}_hm)`}>
            <rect x={-42} y={-42} width={84} height={84} fill={`url(#${uid}_hl)`} />

            {/* Subtle molded bevel highlights and underside shade along each blade */}
            {STD_SERVO_ANGLES.map((deg) => (
              <g key={deg} transform={`rotate(${deg})`}>
                <path d={STD_SERVO_ARM_CROWN_D} fill="#ffffff" opacity="0.28" />
                <path d={STD_SERVO_ARM_SHADE_D} fill="#6b6962" opacity="0.18" />
                {STD_SERVO_HOLES.map(({ r, hr }) => (
                  <circle
                    key={r}
                    cx={r}
                    cy={0}
                    r={hr + 0.38}
                    fill="none"
                    stroke={`url(#${uid}_hole_bev)`}
                    strokeWidth={0.68}
                  />
                ))}
              </g>
            ))}
          </g>

          {/* Subtle center hub ambient crease */}
          <circle cx={0} cy={0} r={10.0} fill="#000000" opacity="0.18" />
          {/* Cylindrical stepped hub boss */}
          <circle cx={0} cy={0} r={9.4} fill={`url(#${uid}_hub_sk)`} />
          <circle cx={0} cy={0} r={8.65} fill={`url(#${uid}_hub_top)`} />
          {/* Recessed screw counterbore */}
          <circle cx={0} cy={0} r={5.75} fill={`url(#${uid}_well)`} />
          <circle cx={0} cy={0} r={4.6} fill="#252930" />
          {/* Brushed stainless pan-head Phillips screw */}
          <circle cx={0} cy={0} r={3.95} fill={`url(#${uid}_st)`} />
          <rect x={-2.15} y={-0.56} width={4.3} height={1.12} rx={0.24} fill="#14181e" />
          <rect x={-0.56} y={-2.15} width={1.12} height={4.3} rx={0.24} fill="#14181e" />
          <line x1={-2.0} y1={0.62} x2={2.0} y2={0.62} stroke="#e2e8f0" strokeWidth={0.19} opacity="0.55" />
          <line x1={0.62} y1={-2.0} x2={0.62} y2={2.0} stroke="#e2e8f0" strokeWidth={0.19} opacity="0.55" />
        </g>
      </svg>
    );
  }
  return (
    <svg
      x={0}
      y={0}
      width={spec.width}
      height={spec.height}
      viewBox="2 335 1020 354"
      preserveAspectRatio="none"
      overflow="visible"
      pointerEvents="none"
    >
      <image href="/components/micro-servo-sg90-body.png" x={0} y={0} width={1024} height={1024} />
      <g transform={`translate(780.0, 520.0) rotate(${angle - 90}) translate(-780.0, -520.0)`}>
        <image href="/components/micro-servo-sg90-horn.png" x={0} y={0} width={1024} height={1024} />
      </g>
    </svg>
  );
}

function getJoystickSpriteUrl(modelId, comp, compState, fallbackUrl) {
  if (modelId !== "sensor.joystick") return fallbackUrl;
  const pressed = Number(comp?.parameters?.pressed ?? compState?.pressed ?? 0) === 1;
  if (pressed) return "/components/joystick-module-pressed.png";
  const jx = Math.min(1, Math.max(0, Number(comp?.parameters?.x ?? compState?.x ?? 0.5)));
  const jy = Math.min(1, Math.max(0, Number(comp?.parameters?.y ?? compState?.y ?? 0.5)));
  const dx = jx - 0.5;
  const dy = jy - 0.5;
  if (Math.hypot(dx, dy) < 0.12) return fallbackUrl;
  if (Math.abs(dx) >= Math.abs(dy)) {
    return dx < 0 ? "/components/joystick-module-left.png" : "/components/joystick-module-right.png";
  }
  return dy > 0 ? "/components/joystick-module-up.png" : "/components/joystick-module-down.png";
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
      {spec?.imageUrl === "/components/micro-servo-sg90.png" ? (
        <svg x={0} y={0} width={w} height={h} viewBox="2 335 1020 354" preserveAspectRatio="none" pointerEvents="none">
          <image href="/components/micro-servo-sg90-body.png" x={0} y={0} width={1024} height={1024} />
          <image href="/components/micro-servo-sg90-horn.png" x={0} y={0} width={1024} height={1024} />
        </svg>
      ) : spec?.imageUrl ? (
        <TrimmedComponentImage imageUrl={spec.imageUrl} width={w} height={h} />
      ) : (
        <g>
          {Object.entries(spec?.ports || {}).map(([pName, pt]) => (
            <rect
              key={pName}
              x={pt.x - 2.2}
              y={pt.y - 4}
              width={4.4}
              height={8}
              rx={1}
              fill="#cbd5e1"
              stroke="#475569"
              strokeWidth={0.8}
            />
          ))}
          <rect
            x={6}
            y={6}
            width={w - 12}
            height={h - 12}
            rx={8}
            fill="#1e293b"
            stroke={active || isSimulating ? "#38bdf8" : "#64748b"}
            strokeWidth={2.5}
          />
          <text
            x={w / 2}
            y={h / 2 + 5}
            textAnchor="middle"
            fill="#f8fafc"
            fontSize={14}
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

const BreadboardSvg = React.memo(function BreadboardSvg({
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
}, (prev, next) => prev.board === next.board);

const BreadboardNetHighlight = React.memo(function BreadboardNetHighlight({ boards, hoveredNet }) {
  if (!hoveredNet) return null;
  return boards.map((board) => {
    const isPerf =
      board.modelId === "physical.perfboard" || board.modelId === "breadboard.perfboard";
    const holes = isPerf ? PERFBOARD_HOLES : ALL_830_HOLES;
    const lit = holes.filter((hole) => `${board.id}:${hole.net}` === hoveredNet);
    if (lit.length === 0) return null;
    return (
      <g key={`nethl_${board.id}`} transform={`translate(${board.x}, ${board.y})`} pointerEvents="none">
        {lit.map((hole) => (
          <circle
            key={hole.id}
            cx={hole.x}
            cy={hole.y}
            r={6.5}
            fill="rgba(56, 189, 248, 0.28)"
            stroke="#0284c7"
            strokeWidth={1.2}
          />
        ))}
      </g>
    );
  });
});

function TinkercadLedSvg({ comp, modelId, spec, state, isSimRunning }) {
  const w = spec.width || 30;
  const h = spec.height || 165;
  const cx = w / 2;

  const isRgb = modelId === "display.rgb_led";
  const rawBright = isSimRunning && state
    ? Number(state.brightness ?? (state.on ? 1.0 : 0.0))
    : 0.0;
  const bright = Math.max(0, Math.min(1, rawBright));
  const isLit = isSimRunning && state && (state.on || bright > 0.05);

  const PALETTE = {
    red: {
      offBody: "#8b1e24",
      offRim: "#6b141a",
      offStroke: "#4c0d11",
      onBody: "#ef4444",
      onRim: "#f87171",
      core: "#fecaca",
      glow: "#ef4444",
    },
    green: {
      offBody: "#166534",
      offRim: "#14532d",
      offStroke: "#052e16",
      onBody: "#22c55e",
      onRim: "#4ade80",
      core: "#bbf7d0",
      glow: "#22c55e",
    },
    blue: {
      offBody: "#1d568f",
      offRim: "#164370",
      offStroke: "#0f2f52",
      onBody: "#3898ec",
      onRim: "#60b5ff",
      core: "#cbe8ff",
      glow: "#38bdf8",
    },
    yellow: {
      offBody: "#9a6b11",
      offRim: "#78510a",
      offStroke: "#4d3305",
      onBody: "#facc15",
      onRim: "#fde047",
      core: "#fef9c3",
      glow: "#facc15",
    },
    orange: {
      offBody: "#9a3b12",
      offRim: "#7c2d12",
      offStroke: "#431407",
      onBody: "#fb923c",
      onRim: "#fdba74",
      core: "#ffedd5",
      glow: "#fb923c",
    },
    white: {
      offBody: "#cbd5e1",
      offRim: "#94a3b8",
      offStroke: "#64748b",
      onBody: "#f8fafc",
      onRim: "#ffffff",
      core: "#ffffff",
      glow: "#f8fafc",
    },
  };

  if (isRgb) {
    const rawR = Math.max(0, Number(state?.red_pct || 0));
    const rawG = Math.max(0, Number(state?.green_pct || 0));
    const rawB = Math.max(0, Number(state?.blue_pct || 0));
    const maxCh = Math.max(rawR, rawG, rawB);
    const gain = maxCh >= 8 ? Math.min(4.2, 100 / maxCh) : 1;
    const r = Math.min(255, Math.round((rawR * gain / 100) * 255));
    const g = Math.min(255, Math.round((rawG * gain / 100) * 255));
    const b = Math.min(255, Math.round((rawB * gain / 100) * 255));
    const rgbOn = isSimRunning && (Boolean(state?.on) || maxCh >= 8);
    const rgbFill = rgbOn ? `rgb(${r},${g},${b})` : "#cbd5e1";
    const rgbRim = rgbOn ? `rgb(${Math.min(255, r + 40)},${Math.min(255, g + 40)},${Math.min(255, b + 40)})` : "#94a3b8";
    const pRed = spec.ports?.red || { x: 4, y: 173.8 };
    const pCath = spec.ports?.cathode || { x: 11.2, y: 189.1 };
    const pGreen = spec.ports?.green || { x: 18.5, y: 173.8 };
    const pBlue = spec.ports?.blue || { x: 25.6, y: 173.8 };
    const uid = `rgb_${comp.id}`;

    return (
      <g pointerEvents="none">
        <defs>
          <radialGradient id={`${uid}_grad`} cx="42%" cy="35%" r="65%">
            <stop offset="0%" stopColor={rgbOn ? "#ffffff" : "#f1f5f9"} stopOpacity={rgbOn ? 0.85 : 0.55} />
            <stop offset="55%" stopColor={rgbFill} stopOpacity={0.95} />
            <stop offset="100%" stopColor={rgbRim} stopOpacity={1} />
          </radialGradient>
        </defs>

        <line x1={pRed.x} y1={44} x2={pRed.x} y2={pRed.y} stroke="#94a3b8" strokeWidth={2.1} strokeLinecap="round" />
        <line x1={pCath.x} y1={44} x2={pCath.x} y2={pCath.y} stroke="#94a3b8" strokeWidth={2.1} strokeLinecap="round" />
        <line x1={pGreen.x} y1={44} x2={pGreen.x} y2={pGreen.y} stroke="#94a3b8" strokeWidth={2.1} strokeLinecap="round" />
        <line x1={pBlue.x} y1={44} x2={pBlue.x} y2={pBlue.y} stroke="#94a3b8" strokeWidth={2.1} strokeLinecap="round" />

        {rgbOn && (
          <ellipse cx={cx} cy={24} rx={19} ry={24} fill={rgbFill} opacity={0.38} />
        )}

        <path
          d="M 4 38 L 4 16 A 12 12 0 0 1 28 16 L 28 38 Z"
          fill={`url(#${uid}_grad)`}
          stroke={rgbOn ? rgbRim : "#64748b"}
          strokeWidth={1}
        />
        <rect
          x={2}
          y={37}
          width={28}
          height={7}
          rx={2}
          fill={rgbRim}
          stroke={rgbOn ? rgbRim : "#64748b"}
          strokeWidth={1}
        />
        <path
          d="M 8 15 A 7 7 0 0 1 14 8"
          fill="none"
          stroke="#ffffff"
          strokeWidth={1.6}
          strokeLinecap="round"
          opacity={rgbOn ? 0.85 : 0.45}
        />
      </g>
    );
  }

  const colorKey = (comp.parameters?.color || "red").toLowerCase();
  const pal = PALETTE[colorKey] || PALETTE.red;
  const pCath = spec.ports?.cathode || { x: 7, y: 147.7 };
  const pAnode = spec.ports?.anode || { x: 20.6, y: 162.5 };
  const uid = `led_${comp.id}`;
  const glowScale = isLit ? Math.max(0.35, bright) : 0;

  return (
    <g pointerEvents="none">
      <defs>
        <radialGradient id={`${uid}_dome`} cx="40%" cy="35%" r="65%">
          <stop
            offset="0%"
            stopColor={isLit ? pal.core : "#ffffff"}
            stopOpacity={isLit ? 0.55 + 0.4 * glowScale : 0.22}
          />
          <stop
            offset="55%"
            stopColor={isLit ? pal.onBody : pal.offBody}
            stopOpacity={0.96}
          />
          <stop
            offset="100%"
            stopColor={isLit ? pal.onRim : pal.offRim}
            stopOpacity={1}
          />
        </radialGradient>
      </defs>

      <line
        x1={pCath.x}
        y1={43}
        x2={pCath.x}
        y2={pCath.y}
        stroke="#9ca3af"
        strokeWidth={2.2}
        strokeLinecap="round"
      />
      <line
        x1={pCath.x - 0.5}
        y1={43}
        x2={pCath.x - 0.5}
        y2={pCath.y}
        stroke="#d1d5db"
        strokeWidth={0.7}
        strokeLinecap="round"
      />
      <path
        d={`M ${pAnode.x} 43 L ${pAnode.x} 54 L ${pAnode.x + 1.6} 58 L ${pAnode.x} 63 L ${pAnode.x} ${pAnode.y}`}
        fill="none"
        stroke="#9ca3af"
        strokeWidth={2.2}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <path
        d={`M ${pAnode.x - 0.5} 43 L ${pAnode.x - 0.5} 54 L ${pAnode.x + 1.1} 58 L ${pAnode.x - 0.5} 63 L ${pAnode.x - 0.5} ${pAnode.y}`}
        fill="none"
        stroke="#d1d5db"
        strokeWidth={0.7}
        strokeLinecap="round"
        strokeLinejoin="round"
      />

      {isLit && (
        <>
          <ellipse
            cx={cx}
            cy={23}
            rx={17 + 4 * glowScale}
            ry={22 + 4 * glowScale}
            fill={pal.glow}
            opacity={0.28 * glowScale}
          />
          <ellipse
            cx={cx}
            cy={23}
            rx={13}
            ry={18}
            fill={pal.glow}
            opacity={0.45 * glowScale}
          />
        </>
      )}

      <path
        d="M 4.5 38 L 4.5 16 A 10.5 10.5 0 0 1 25.5 16 L 25.5 38 Z"
        fill={`url(#${uid}_dome)`}
        stroke={isLit ? pal.onRim : pal.offStroke}
        strokeWidth={1}
      />

      <path
        d="M 9 37 L 9 22 L 13.5 22 L 13.5 27 L 11.5 27 L 11.5 37 Z M 18 37 L 18 25 L 20.5 25 L 20.5 37 Z"
        fill={isLit ? "#ffffff" : "#0f172a"}
        opacity={isLit ? 0.25 * glowScale : 0.28}
      />

      <rect
        x={2.5}
        y={36.5}
        width={25}
        height={6.5}
        rx={1.8}
        fill={isLit ? pal.onRim : pal.offRim}
        stroke={isLit ? pal.onRim : pal.offStroke}
        strokeWidth={1}
      />

      <path
        d="M 8 15 A 6.5 6.5 0 0 1 13.5 8.5"
        fill="none"
        stroke="#ffffff"
        strokeWidth={1.6}
        strokeLinecap="round"
        opacity={isLit ? 0.85 : 0.38}
      />
    </g>
  );
}


const OLED_5X7 = {
  " ": [0,0,0,0,0,0,0], "!": [4,4,4,4,4,0,4], '"': [10,10,10,0,0,0,0],
  "#": [10,10,31,10,31,10,10], "$": [4,15,20,14,5,30,4], "%": [24,25,2,4,8,19,3],
  "&": [12,18,20,8,21,18,13], "'": [6,4,8,0,0,0,0], "(": [2,4,8,8,8,4,2],
  ")": [8,4,2,2,2,4,8], "*": [0,4,21,14,21,4,0], "+": [0,4,4,31,4,4,0],
  ",": [0,0,0,0,6,4,8], "-": [0,0,0,31,0,0,0], ".": [0,0,0,0,0,6,6],
  "/": [0,1,2,4,8,16,0], "0": [14,17,19,21,25,17,14], "1": [4,12,4,4,4,4,14],
  "2": [14,17,1,2,4,8,31], "3": [31,2,4,2,1,17,14], "4": [2,6,10,18,31,2,2],
  "5": [31,16,30,1,1,17,14], "6": [6,8,16,30,17,17,14], "7": [31,1,2,4,8,8,8],
  "8": [14,17,17,14,17,17,14], "9": [14,17,17,15,1,2,12], ":": [0,6,6,0,6,6,0],
  ";": [0,6,6,0,6,4,8], "<": [2,4,8,16,8,4,2], "=": [0,0,31,0,31,0,0],
  ">": [8,4,2,1,2,4,8], "?": [14,17,1,2,4,0,4], "@": [14,17,1,13,21,21,14],
  "A": [14,17,17,17,31,17,17], "B": [30,17,17,30,17,17,30], "C": [14,17,16,16,16,17,14],
  "D": [28,18,17,17,17,18,28], "E": [31,16,16,30,16,16,31], "F": [31,16,16,30,16,16,16],
  "G": [14,17,16,23,17,17,15], "H": [17,17,17,31,17,17,17], "I": [14,4,4,4,4,4,14],
  "J": [7,2,2,2,2,18,12], "K": [17,18,20,24,20,18,17], "L": [16,16,16,16,16,16,31],
  "M": [17,27,21,21,17,17,17], "N": [17,17,25,21,19,17,17], "O": [14,17,17,17,17,17,14],
  "P": [30,17,17,30,16,16,16], "Q": [14,17,17,17,21,18,13], "R": [30,17,17,30,20,18,17],
  "S": [15,16,16,14,1,1,30], "T": [31,4,4,4,4,4,4], "U": [17,17,17,17,17,17,14],
  "V": [17,17,17,17,17,10,4], "W": [17,17,17,21,21,21,10], "X": [17,17,10,4,10,17,17],
  "Y": [17,17,17,10,4,4,4], "Z": [31,1,2,4,8,16,31], "[": [14,8,8,8,8,8,14],
  "\\": [0,16,8,4,2,1,0], "]": [14,2,2,2,2,2,14], "^": [4,10,17,0,0,0,0],
  "_": [0,0,0,0,0,0,31], "`": [8,4,2,0,0,0,0],
  "a": [0,0,14,1,15,17,15], "b": [16,16,22,25,17,17,30], "c": [0,0,14,16,16,17,14],
  "d": [1,1,13,19,17,17,15], "e": [0,0,14,17,31,16,14], "f": [6,9,8,28,8,8,8],
  "g": [0,15,17,15,1,14,0], "h": [16,16,22,25,17,17,17], "i": [4,0,12,4,4,4,14],
  "j": [2,0,6,2,2,18,12], "k": [16,16,18,20,24,20,18], "l": [12,4,4,4,4,4,14],
  "m": [0,0,26,21,21,17,17], "n": [0,0,22,25,17,17,17], "o": [0,0,14,17,17,17,14],
  "p": [0,30,17,30,16,16,0], "q": [0,13,19,15,1,1,0], "r": [0,0,22,25,16,16,16],
  "s": [0,0,14,16,14,1,30], "t": [8,8,28,8,8,9,6], "u": [0,0,17,17,17,19,13],
  "v": [0,0,17,17,17,10,4], "w": [0,0,17,17,21,21,10], "x": [0,0,17,10,4,10,17],
  "y": [0,17,17,15,1,14,0], "z": [0,0,31,2,4,8,31],
};

const OLED_PALETTE_HEX = [
  "",
  "#f8fafc", // 1: white
  "#ef4444", // 2: red
  "#22c55e", // 3: green
  "#38bdf8", // 4: cyan
  "#facc15", // 5: yellow
  "#f97316", // 6: orange
  "#a855f7", // 7: purple
  "#ec4899", // 8: magenta
  "#3b82f6", // 9: blue
  "#4ade80", // 10: lime
  "#2dd4bf", // 11: teal
  "#fb7185", // 12: coral
  "#fde047", // 13: gold
  "#94a3b8", // 14: gray
  "#ffffff", // 15: pure white
];

const NEOPIXEL_LED_NORM_POS = [[0.4938, 0.07679], [0.69495, 0.11937], [0.84241, 0.23816], [0.89715, 0.40023], [0.84471, 0.56363], [0.69874, 0.68391], [0.49786, 0.72849], [0.29723, 0.68567], [0.14934, 0.56714], [0.0939, 0.40382], [0.14751, 0.24075], [0.29369, 0.12109]];

const SEVEN_SEG_NORM_POLYS = {
  a: [[0.39978, 0.19329], [0.73238, 0.19329], [0.77643, 0.22378], [0.71916, 0.25427], [0.38877, 0.25427], [0.34251, 0.22378]],
  b: [[0.80176, 0.23963], [0.84912, 0.275], [0.81388, 0.44939], [0.75, 0.48476], [0.69934, 0.44939], [0.73678, 0.275]],
  c: [[0.74119, 0.51646], [0.79185, 0.55061], [0.7522, 0.72622], [0.68943, 0.76037], [0.63987, 0.72622], [0.67731, 0.55061]],
  d: [[0.28084, 0.74573], [0.61123, 0.74573], [0.65749, 0.77622], [0.60022, 0.80671], [0.26762, 0.80671], [0.22357, 0.77622]],
  e: [[0.25, 0.51646], [0.30066, 0.55061], [0.26101, 0.72622], [0.19824, 0.76037], [0.14868, 0.72622], [0.18612, 0.55061]],
  f: [[0.31057, 0.23963], [0.36013, 0.27378], [0.32269, 0.44939], [0.25881, 0.48354], [0.20815, 0.44939], [0.2478, 0.27378]],
  g: [[0.34031, 0.4689], [0.6707, 0.4689], [0.71696, 0.5], [0.65969, 0.5311], [0.3293, 0.5311], [0.28304, 0.5]],
};

const SEVEN_SEG_DP_NORM = [0.87685, 0.79171, 0.035];

function NeoPixelRingOverlay({ state = {}, comp, w, h }) {
  const toRgbTuple = (c) => {
    if (Array.isArray(c)) return [Number(c[0] || 0), Number(c[1] || 0), Number(c[2] || 0)];
    if (c && typeof c === "object") return [Number(c.r ?? c.red ?? 0), Number(c.g ?? c.green ?? 0), Number(c.b ?? c.blue ?? 0)];
    return [0, 0, 0];
  };

  const [renderedPixels, setRenderedPixels] = useState(() =>
    Array.isArray(state?.pixels) ? state.pixels.map(toRgbTuple) : []
  );

  const queueRef = useRef({
    frames: [],
    lastBatchSig: "",
    lastStepAt: performance.now(),
    lastArrival: performance.now(),
    emaDt: 650,
  });

  useEffect(() => {
    const now = performance.now();
    const q = queueRef.current;
    const elapsed = now - q.lastArrival;
    if (elapsed >= 40 && elapsed <= 4000) {
      q.emaDt = Math.min(3000, Math.max(120, q.emaDt * 0.65 + elapsed * 0.35));
    }
    q.lastArrival = now;

    const rawTimeline = Array.isArray(state?.timeline) ? state.timeline : [];
    const incoming =
      rawTimeline.length > 0
        ? rawTimeline
            .map((fr) => (Array.isArray(fr) ? fr : fr?.pixels))
            .filter((px) => Array.isArray(px) && px.length > 0)
        : Array.isArray(state?.pixels) && state.pixels.length > 0
          ? [state.pixels]
          : [];

    if (incoming.length === 0) return;

    const deduped = [];
    let prevSig = "";
    for (const rawPx of incoming) {
      const pxCopy = rawPx.map(toRgbTuple);
      const sig = JSON.stringify(pxCopy);
      if (sig !== prevSig) {
        deduped.push(pxCopy);
        prevSig = sig;
      }
    }

    const batchSig = JSON.stringify(deduped);
    if (batchSig !== q.lastBatchSig) {
      q.lastBatchSig = batchSig;
      q.frames = deduped.slice(-12);
      if (q.frames.length > 0) {
        const first = q.frames.shift();
        q.lastStepAt = now;
        setRenderedPixels(first);
      }
    }
  }, [state?.timeline, state?.pixels]);

  useEffect(() => {
    let rafId;
    const tick = (now) => {
      const q = queueRef.current;
      const rem = q.frames.length;
      if (rem > 0) {
        const dwellMs = Math.max(55, Math.min(850, q.emaDt / (rem + 0.35)));
        if (now - q.lastStepAt >= dwellMs) {
          const nextPx = q.frames.shift();
          q.lastStepAt = now;
          setRenderedPixels(nextPx);
        }
      }
      rafId = requestAnimationFrame(tick);
    };
    rafId = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(rafId);
  }, []);

  return (
    <g pointerEvents="none">
      {NEOPIXEL_LED_NORM_POS.map(([nx, ny], idx) => {
        const [r, g, b] = renderedPixels[idx] || [0, 0, 0];
        const isOn = r > 6 || g > 6 || b > 6;
        const cx = nx * w;
        const cy = ny * h;
        const fill = isOn ? `rgb(${r}, ${g}, ${b})` : "rgba(15, 23, 42, 0.35)";
        return (
          <g key={idx}>
            {isOn && (
              <>
                <circle cx={cx} cy={cy} r={6.4} fill={fill} opacity={0.22} />
                <circle cx={cx} cy={cy} r={4.6} fill={fill} opacity={0.34} />
              </>
            )}
            <circle
              cx={cx}
              cy={cy}
              r={3.2}
              fill={fill}
              stroke={isOn ? "#ffffff" : "rgba(148, 163, 184, 0.45)"}
              strokeWidth={isOn ? 0.85 : 0.5}
            />
          </g>
        );
      })}
    </g>
  );
}

function Tm1637Overlay({ state, w, h }) {
  const tl = Array.isArray(state?.timeline) ? state.timeline : [];
  const tlLen = tl.length;
  const [frameIdx, setFrameIdx] = useState(0);

  useEffect(() => {
    if (tlLen <= 1) {
      setFrameIdx(0);
      return;
    }
    const stepMs = Math.max(60, Math.floor(1200 / tlLen));
    const id = setInterval(() => {
      setFrameIdx((prev) => (prev + 1) % tlLen);
    }, stepMs);
    return () => clearInterval(id);
  }, [tlLen]);

  const activeFrame = tlLen > 0 ? tl[frameIdx % tlLen] : null;
  const stateSegs = Array.isArray(state?.segments) ? state.segments : [0, 0, 0, 0];
  const frameSegs = Array.isArray(activeFrame?.segments) ? activeFrame.segments : null;
  const frameHasLit = Array.isArray(frameSegs) && frameSegs.some((b) => (Number(b) & 0xff) !== 0);
  const segBytes = frameHasLit ? frameSegs : stateSegs;

  const hasLitSegs = segBytes.some((b) => (Number(b) & 0xff) !== 0);
  const rawPowered = activeFrame?.powered !== undefined ? activeFrame.powered : state?.powered;
  const rawOn = activeFrame?.on !== undefined ? activeFrame.on : state?.on;
  const dispOn = rawOn !== false && (Boolean(rawPowered) || hasLitSegs);

  const dotsArr = Array.isArray(activeFrame?.dots)
    ? activeFrame.dots
    : Array.isArray(state?.dots)
    ? state.dots
    : [false, false, false, false];
  const rawColon = activeFrame?.colon !== undefined ? activeFrame.colon : state?.colon;
  const colonOn = dispOn && (Boolean(rawColon) || Boolean(Number(segBytes[1] || 0) & 0x80));
  const brightLevel = Number(
    activeFrame?.brightness !== undefined ? activeFrame.brightness : state?.brightness ?? 7
  );
  const opacity = dispOn ? Math.max(0.45, Math.min(1.0, 0.45 + (brightLevel / 7) * 0.55)) : 0;

  const BIT_TO_SEG = [
    [0x01, "a"],
    [0x02, "b"],
    [0x04, "c"],
    [0x08, "d"],
    [0x10, "e"],
    [0x20, "f"],
    [0x40, "g"],
  ];

  // Exact pixel-calibrated mapping from tm1637-display.png trimmed bbox (820x508)
  // SEVEN_SEG_NORM_POLYS active ink spans nx=[0.14868..0.84912] (0.70044), ny=[0.19329..0.80671] (0.61342)
  const digitInkX0 = [0.1573, 0.3390, 0.5195, 0.7000];
  const slotW = (0.1415 / 0.70044) * w;
  const winH = (0.3661 / 0.61342) * h;
  const winY = (0.2205 - 0.19329 * (0.3661 / 0.61342)) * h;
  const dotCxNorm = [0.3165, 0.4912, 0.6787, 0.8573];
  const dotCy = 0.5807 * h;
  const dotR = Math.max(1.35, w * 0.0116);

  const polyPath = (pts, dx) =>
    pts
      .map(([nx, ny], idx) => `${idx === 0 ? "M" : "L"} ${(dx + nx * slotW).toFixed(2)},${(winY + ny * winH).toFixed(2)}`)
      .join(" ") + " Z";

  return (
    <g pointerEvents="none">
      {[0, 1, 2, 3].map((dIdx) => {
        const rawByte = dispOn ? Number(segBytes[dIdx] || 0) : 0;
        const mask = rawByte & 0x7f;
        const dotOn = dispOn && (Boolean(rawByte & 0x80) || Boolean(dotsArr[dIdx]));
        const dx = (digitInkX0[dIdx] - 0.14868 * (0.1415 / 0.70044)) * w;
        const dotCx = dotCxNorm[dIdx] * w;
        return (
          <g key={dIdx} opacity={dispOn ? opacity : 1}>
            {BIT_TO_SEG.map(([bit, segKey]) => {
              const pts = SEVEN_SEG_NORM_POLYS[segKey];
              if (!pts) return null;
              const d = polyPath(pts, dx);
              const isOn = Boolean(mask & bit);
              if (!isOn) return null;
              return (
                <g key={segKey}>
                  <path d={d} fill="#ef4444" opacity={0.45} stroke="#ef4444" strokeWidth={2.0} strokeLinejoin="round" />
                  <path d={d} fill="#ff3b3b" stroke="#fecaca" strokeWidth={0.35} />
                </g>
              );
            })}
            {dotOn && (
              <g>
                <circle cx={dotCx} cy={dotCy} r={dotR * 1.45} fill="#ef4444" opacity={0.45} />
                <circle cx={dotCx} cy={dotCy} r={dotR} fill="#ff3b3b" stroke="#fecaca" strokeWidth={0.3} />
              </g>
            )}
          </g>
        );
      })}
      {colonOn && (
        <g opacity={opacity}>
          <circle cx={w * 0.4995} cy={h * 0.3304} r={dotR} fill="#ff3b3b" stroke="#fecaca" strokeWidth={0.3} />
          <circle cx={w * 0.4973} cy={h * 0.5804} r={dotR} fill="#ff3b3b" stroke="#fecaca" strokeWidth={0.3} />
        </g>
      )}
    </g>
  );
}

function SevenSegmentOverlay({ state, w, h }) {
  const tl = Array.isArray(state.timeline) ? state.timeline : [];
  const [frameIdx, setFrameIdx] = useState(0);

  useEffect(() => {
    setFrameIdx(0);
    if (tl.length <= 1) return;
    const stepMs = Math.max(60, Math.floor(1400 / tl.length));
    const id = setInterval(() => {
      setFrameIdx((prev) => (prev + 1) % tl.length);
    }, stepMs);
    return () => clearInterval(id);
  }, [state.timeline]);

  const activeFrame = tl.length > 0 ? tl[frameIdx % tl.length] : null;
  const seg = activeFrame?.segments || state.segments || {};

  const polyPath = (pts) =>
    pts.map(([nx, ny], idx) => `${idx === 0 ? "M" : "L"} ${(nx * w).toFixed(2)},${(ny * h).toFixed(2)}`).join(" ") + " Z";

  return (
    <g pointerEvents="none">
      {Object.entries(SEVEN_SEG_NORM_POLYS).map(([k, pts]) => {
        if (!seg[k]) return null;
        const d = polyPath(pts);
        return (
          <g key={k}>
            <path d={d} fill="#ef4444" opacity={0.45} stroke="#ef4444" strokeWidth={3.2} strokeLinejoin="round" />
            <path d={d} fill="#ff3b3b" stroke="#fecaca" strokeWidth={0.4} />
          </g>
        );
      })}
      {seg.dp && (
        <>
          <circle cx={SEVEN_SEG_DP_NORM[0] * w} cy={SEVEN_SEG_DP_NORM[1] * h} r={SEVEN_SEG_DP_NORM[2] * w * 1.9} fill="#ef4444" opacity={0.42} />
          <circle cx={SEVEN_SEG_DP_NORM[0] * w} cy={SEVEN_SEG_DP_NORM[1] * h} r={SEVEN_SEG_DP_NORM[2] * w} fill="#ff3b3b" />
        </>
      )}
    </g>
  );
}

function Max7219MatrixOverlay({ state, w, h }) {
  const powered = Boolean(state?.powered);
  const on = powered && state?.on !== false;
  const rows = Array.isArray(state?.rows) ? state.rows : [0, 0, 0, 0, 0, 0, 0, 0];
  const intensity = Math.max(0, Math.min(15, Number(state?.intensity ?? 8)));
  const displayTest = Boolean(state?.display_test);
  const bright = 0.55 + (intensity / 15) * 0.45;
  const lensPts = [
    [[0.06189, 0.05655], [0.18691, 0.0566], [0.31202, 0.05655], [0.43706, 0.05658], [0.56208, 0.05652], [0.6871, 0.05658], [0.81214, 0.05655], [0.93731, 0.0566]],
    [[0.06184, 0.14755], [0.18682, 0.14756], [0.31194, 0.14752], [0.43698, 0.14754], [0.56208, 0.14756], [0.68718, 0.14754], [0.81222, 0.14752], [0.93739, 0.14756]],
    [[0.06187, 0.23845], [0.1869, 0.23841], [0.31202, 0.23844], [0.43703, 0.23841], [0.56208, 0.23844], [0.68713, 0.23841], [0.81215, 0.23846], [0.9373, 0.23841]],
    [[0.06178, 0.32935], [0.1868, 0.32932], [0.31198, 0.32932], [0.43699, 0.32931], [0.56208, 0.32932], [0.68717, 0.32931], [0.81218, 0.32932], [0.93741, 0.3293]],
    [[0.06191, 0.4203], [0.18685, 0.42027], [0.31201, 0.42033], [0.43708, 0.42025], [0.56208, 0.42031], [0.68708, 0.42025], [0.81215, 0.42033], [0.93735, 0.42027]],
    [[0.06181, 0.51116], [0.18681, 0.51106], [0.31195, 0.51119], [0.43699, 0.51109], [0.56208, 0.51116], [0.68717, 0.51109], [0.81221, 0.51119], [0.93739, 0.51106]],
    [[0.0619, 0.60208], [0.18681, 0.60208], [0.31201, 0.60207], [0.43702, 0.60203], [0.56208, 0.60209], [0.68714, 0.60203], [0.81215, 0.60207], [0.93737, 0.60208]],
    [[0.06184, 0.69292], [0.18678, 0.69285], [0.31196, 0.69293], [0.43705, 0.69287], [0.56208, 0.69297], [0.68712, 0.69288], [0.8122, 0.69293], [0.9374, 0.69284]]
  ];
  const lensR = w * 0.04282;

  return (
    <g pointerEvents="none">
      {lensPts.map((rowPts, r) => {
        const rowByte = Number(rows[r] ?? 0) & 0xff;
        return rowPts.map(([nx, ny], c) => {
          const bitOn = displayTest || Boolean((rowByte >> (7 - c)) & 1);
          if (!on || !bitOn) return null;
          const cx = w * nx;
          const cy = h * ny;
          return (
            <g key={`${r}-${c}`}>
              <circle cx={cx} cy={cy} r={lensR * 1.38} fill={`rgba(239, 68, 68, ${(0.30 * bright).toFixed(3)})`} />
              <circle cx={cx} cy={cy} r={lensR * 0.94} fill={`rgba(255, 42, 42, ${(0.95 * bright).toFixed(3)})`} />
              <circle cx={cx} cy={cy} r={lensR * 0.44} fill={`rgba(255, 224, 224, ${(0.92 * bright).toFixed(3)})`} />
            </g>
          );
        });
      })}
    </g>
  );
}

const OledDisplayOverlay = React.memo(function OledDisplayOverlay({ state, w, h }) {
  const tl = Array.isArray(state.timeline) ? state.timeline : [];
  const [frameIdx, setFrameIdx] = useState(0);

  useEffect(() => {
    setFrameIdx(0);
    if (tl.length <= 1) return;
    const stepMs = Math.max(85, Math.floor(480 / tl.length));
    const id = setInterval(() => {
      setFrameIdx((prev) => {
        if (prev + 1 >= tl.length) {
          clearInterval(id);
          return tl.length - 1;
        }
        return prev + 1;
      });
    }, stepMs);
    return () => clearInterval(id);
  }, [state.timeline]);

  const activeFrame = tl.length > 0 ? tl[frameIdx % tl.length] : null;
  const powered = Boolean(activeFrame ? activeFrame.powered : state.powered);
  const lines = Array.isArray(activeFrame?.lines)
    ? activeFrame.lines
    : Array.isArray(state.lines)
    ? state.lines
    : [];
  const gfxHex = typeof activeFrame?.gfx === "string" ? activeFrame.gfx : state.gfx || "";
  const cgfxHex = typeof activeFrame?.cgfx === "string" ? activeFrame.cgfx : state.cgfx || "";

  const brightPct = Number(state.brightness !== undefined ? state.brightness : 100);
  const pixelOpacity = powered ? Math.max(0.15, Math.min(1.0, brightPct / 100)) : 0;
  const linesKey = lines.join("\n");

  const colorPathEntries = useMemo(() => {
    if (!powered) return [];
    const glassX = w * 0.059553;
    const glassY = h * 0.119512;
    const glassW = w * 0.880893;
    const glassH = h * 0.606098;
    const scrX = glassX + glassW * 0.025;
    const scrY = glassY + glassH * 0.035;
    const scrW = glassW * 0.95;
    const scrH = glassH * 0.93;

    const pxW = scrW / 128;
    const pxH = scrH / 64;
    const dotW = (pxW * 1.02).toFixed(2);
    const dotH = (pxH * 1.02).toFixed(2);

    const colorChunks = {};
    const appendDot = (colIdx, gx, gy) => {
      const px = scrX + gx * pxW;
      const py = scrY + gy * pxH;
      const arr = colorChunks[colIdx] || (colorChunks[colIdx] = []);
      arr.push(`M${px.toFixed(2)},${py.toFixed(2)}h${dotW}v${dotH}h-${dotW}Z`);
    };

    if (cgfxHex && cgfxHex.length >= 8192) {
      for (let i = 0; i < 4096; i++) {
        const byteVal = parseInt(cgfxHex.slice(i * 2, i * 2 + 2), 16);
        if (!byteVal) continue;
        const c0 = (byteVal >> 4) & 0x0f;
        const c1 = byteVal & 0x0f;
        if (c0 > 0) {
          const p0 = i * 2;
          appendDot(c0, p0 & 127, p0 >> 7);
        }
        if (c1 > 0) {
          const p1 = i * 2 + 1;
          appendDot(c1, p1 & 127, p1 >> 7);
        }
      }
    } else if (gfxHex && gfxHex.length >= 2048) {
      for (let i = 0; i < 1024; i++) {
        const byteVal = parseInt(gfxHex.slice(i * 2, i * 2 + 2), 16);
        if (!byteVal) continue;
        const baseIdx = i * 8;
        for (let bit = 0; bit < 8; bit++) {
          if (byteVal & (1 << (7 - bit))) {
            const pIdx = baseIdx + bit;
            appendDot(1, pIdx & 127, pIdx >> 7);
          }
        }
      }
    }

    if (lines.length > 0) {
      const rowStepDots = lines.length > 4 ? 8 : 16;
      const rowOffsetDots = lines.length > 4 ? 1 : 4;
      const visibleLines = lines.slice(0, 8);
      for (let r = 0; r < visibleLines.length; r++) {
        const rowStr = String(visibleLines[r] || "").slice(0, 21);
        const baseDotY = r * rowStepDots + rowOffsetDots;
        for (let c = 0; c < rowStr.length; c++) {
          const ch = rowStr[c];
          const glyph = OLED_5X7[ch] || OLED_5X7[" "];
          const baseDotX = 1 + c * 6;
          for (let gy = 0; gy < 7; gy++) {
            const bits = glyph[gy];
            if (!bits) continue;
            for (let gx = 0; gx < 5; gx++) {
              if (bits & (1 << (4 - gx))) {
                appendDot(1, baseDotX + gx, baseDotY + gy);
              }
            }
          }
        }
      }
    }

    return Object.entries(colorChunks).map(([colIdx, chunks]) => [colIdx, chunks.join("")]);
  }, [powered, gfxHex, cgfxHex, linesKey, w, h]);

  if (!powered || colorPathEntries.length === 0) return null;

  return (
    <g pointerEvents="none">
      {colorPathEntries.map(([colIdx, dPath]) => (
        <path
          key={colIdx}
          d={dPath}
          fill={OLED_PALETTE_HEX[Number(colIdx)] || "#f8fafc"}
          opacity={pixelOpacity.toFixed(3)}
        />
      ))}
    </g>
  );
});

const SlidePotOverlay = React.memo(function SlidePotOverlay({ comp, state, onUpdateComponent, w, h }) {
  const trackRef = useRef(null);
  const latestParamsRef = useRef(comp?.parameters || {});
  latestParamsRef.current = comp?.parameters || {};
  const dragCleanupRef = useRef(null);

  useEffect(() => () => {
    dragCleanupRef.current?.();
  }, []);

  const rawPos = Number(comp?.parameters?.position ?? state?.position ?? 0.5);
  const pos = Math.max(0, Math.min(1, rawPos > 1 ? rawPos / 100 : rawPos));
  const rTot = Number(comp?.parameters?.resistance ?? 10000);
  const rot = Number(comp?.rotation || 0);
  const slotX0 = w * 0.14;
  const slotX1 = w * 0.90;
  const knobX = slotX0 + (slotX1 - slotX0) * pos;
  const slotY = h * 0.5;

  const updatePos = (clientX, clientY) => {
    const el = trackRef.current;
    if (!el) return;
    const rect = el.getBoundingClientRect();
    const cx = rect.left + rect.width / 2;
    const cy = rect.top + rect.height / 2;
    const dx = clientX - cx;
    const dy = clientY - cy;
    const rad = (-rot * Math.PI) / 180;
    const lx = dx * Math.cos(rad) - dy * Math.sin(rad);
    const span = Math.max(20, rect.width * (Math.abs(Math.cos(rad)) > 0.5 ? 1 : 0) + rect.height * (Math.abs(Math.sin(rad)) > 0.5 ? 1 : 0));
    const np = Math.round(Math.max(0, Math.min(1, 0.5 + lx / span)) * 100) / 100;
    const nextParams = { ...latestParamsRef.current, position: np };
    latestParamsRef.current = nextParams;
    onUpdateComponent?.(comp.id, {
      parameters: nextParams,
      initialState: { ...(comp.initialState || {}), position: np },
    });
  };

  const handleDown = (e) => {
    e.stopPropagation();
    updatePos(e.clientX, e.clientY);
    const onMove = (ev) => updatePos(ev.clientX, ev.clientY);
    const onUp = () => {
      window.removeEventListener("mousemove", onMove);
      window.removeEventListener("mouseup", onUp);
      dragCleanupRef.current = null;
    };
    dragCleanupRef.current?.();
    window.addEventListener("mousemove", onMove);
    window.addEventListener("mouseup", onUp);
    dragCleanupRef.current = onUp;
  };

  return (
    <g>
      <rect
        ref={trackRef}
        x={slotX0}
        y={slotY - 9}
        width={slotX1 - slotX0}
        height={18}
        rx={4}
        fill="transparent"
        style={{ cursor: "ew-resize" }}
        onMouseDown={handleDown}
      />
      <rect
        x={knobX - 5}
        y={slotY - 10}
        width={10}
        height={20}
        rx={2}
        fill="rgba(56,189,248,0.22)"
        stroke="#38bdf8"
        strokeWidth={1.3}
        pointerEvents="none"
      />
      <text x={w / 2} y={h + 11} textAnchor="middle" fill="#cbd5e1" fontSize={8} fontFamily="monospace">
        {Math.round(pos * 100)}% • {((rTot * pos) / 1000).toFixed(1)}kΩ
      </text>
    </g>
  );
});

const JoystickOverlay = React.memo(function JoystickOverlay({ comp, state, isSimRunning, onUpdateComponent, w, h }) {
  const padRef = useRef(null);
  const latestParamsRef = useRef(comp?.parameters || {});
  latestParamsRef.current = comp?.parameters || {};
  const dragCleanupRef = useRef(null);

  useEffect(() => () => {
    dragCleanupRef.current?.();
  }, []);

  const jx = Math.min(1, Math.max(0, Number(comp?.parameters?.x ?? state?.x ?? 0.5)));
  const jy = Math.min(1, Math.max(0, Number(comp?.parameters?.y ?? state?.y ?? 0.5)));
  const swPressed = Number(comp?.parameters?.pressed ?? state?.pressed ?? 0) === 1;
  const rot = Number(comp?.rotation || 0);
  const padCx = w * 0.5;
  const padCy = h * 0.44;
  const padR = Math.min(w, h) * 0.27;

  const updateStick = (clientX, clientY) => {
    const el = padRef.current;
    if (!el) return;
    const rect = el.getBoundingClientRect();
    const cx = rect.left + rect.width / 2;
    const cy = rect.top + rect.height / 2;
    const maxR = Math.max(12, Math.min(rect.width, rect.height) / 2);
    const dx = clientX - cx;
    const dy = clientY - cy;
    const rad = (-rot * Math.PI) / 180;
    const lx = dx * Math.cos(rad) - dy * Math.sin(rad);
    const ly = dx * Math.sin(rad) + dy * Math.cos(rad);
    const nx = Math.round(Math.max(0, Math.min(1, 0.5 + (lx / maxR) * 0.5)) * 100) / 100;
    const ny = Math.round(Math.max(0, Math.min(1, 0.5 - (ly / maxR) * 0.5)) * 100) / 100;
    const nextParams = { ...latestParamsRef.current, x: nx, y: ny };
    latestParamsRef.current = nextParams;
    onUpdateComponent?.(comp.id, { parameters: nextParams });
  };

  const handlePadDown = (e) => {
    e.stopPropagation();
    updateStick(e.clientX, e.clientY);
    const onMove = (ev) => updateStick(ev.clientX, ev.clientY);
    const onUp = () => {
      window.removeEventListener("mousemove", onMove);
      window.removeEventListener("mouseup", onUp);
      dragCleanupRef.current = null;
    };
    dragCleanupRef.current?.();
    window.addEventListener("mousemove", onMove);
    window.addEventListener("mouseup", onUp);
    dragCleanupRef.current = onUp;
  };

  const toggleSw = (e) => {
    e.stopPropagation();
    const nextParams = { ...latestParamsRef.current, pressed: swPressed ? 0 : 1 };
    latestParamsRef.current = nextParams;
    onUpdateComponent?.(comp.id, { parameters: nextParams });
  };

  const centerStick = (e) => {
    e.stopPropagation();
    const nextParams = { ...latestParamsRef.current, x: 0.5, y: 0.5 };
    latestParamsRef.current = nextParams;
    onUpdateComponent?.(comp.id, { parameters: nextParams });
  };

  return (
    <g>
      <circle
        ref={padRef}
        cx={padCx}
        cy={padCy}
        r={padR}
        fill={swPressed ? "rgba(34,197,94,0.12)" : "rgba(56,189,248,0.03)"}
        stroke={swPressed ? "#4ade80" : isSimRunning ? "rgba(56,189,248,0.45)" : "transparent"}
        strokeWidth={1.4}
        strokeDasharray={swPressed ? undefined : "3 3"}
        style={{ cursor: "move" }}
        onMouseDown={handlePadDown}
      />
      <g onMouseDown={toggleSw} style={{ cursor: "pointer" }}>
        <rect x={padCx - 44} y={h + 4} width={44} height={14} rx={4} fill={swPressed ? "#065f46" : "#1e293b"} stroke={swPressed ? "#34d399" : "#64748b"} strokeWidth={0.9} />
        <text x={padCx - 22} y={h + 13.5} textAnchor="middle" fill={swPressed ? "#6ee7b7" : "#e2e8f0"} fontSize={7.5} fontFamily="monospace" fontWeight="700">
          {swPressed ? "SW:ON" : "SW:OFF"}
        </text>
      </g>
      <g onMouseDown={centerStick} style={{ cursor: "pointer" }}>
        <rect x={padCx + 4} y={h + 4} width={40} height={14} rx={4} fill="#1e293b" stroke="#64748b" strokeWidth={0.9} />
        <text x={padCx + 24} y={h + 13.5} textAnchor="middle" fill="#38bdf8" fontSize={7.5} fontFamily="monospace" fontWeight="700">
          CENTER
        </text>
      </g>
      <text x={padCx} y={h + 27} textAnchor="middle" fill="#94a3b8" fontSize={7.5} fontFamily="monospace">
        X:{Math.round(jx * 100)}% Y:{Math.round(jy * 100)}%
      </text>
    </g>
  );
});

const LiveComponentOverlay = React.memo(function LiveComponentOverlay({ comp, modelId, spec, state, isSimRunning, onUpdateComponent }) {
  const _safeState = state || {};
  const _mId = comp?.modelId || comp?.type || "";
  const _knd = spec?.kind || "";
  const _isVolt = _knd === "voltmeter" || _mId === "instrument.voltmeter";
  const _isAmm = _knd === "ammeter" || _mId === "instrument.ammeter";
  const _isGas = _knd === "gas_sensor" || _mId === "sensor.gas_mq2";
  const _isUs = _knd === "ultrasonic" || _mId === "sensor.ultrasonic_hcsr04";
  const _isSol = _knd === "solenoid" || _mId === "actuator.solenoid";
  const _maxStroke = Math.max(1, Number(comp?.parameters?.max_stroke_mm ?? 10));
  const primarySmoothedVal = useSmoothedValue(
    _isVolt ? Number(_safeState.voltage ?? 0)
      : _isAmm ? Number(_safeState.current_a ?? 0)
      : _isGas ? Number(_safeState.gas_ppm ?? comp?.parameters?.gas_ppm ?? 120)
      : _isUs ? Number(_safeState.distance_cm ?? comp?.parameters?.distance_cm ?? 25)
      : _isSol ? Number(_safeState.stroke_mm ?? 0)
      : 0,
    {
      mode: _isSol ? "quadratic" : "linear",
      windowMs: 50,
      fps: 36,
      minVal: _isSol ? 0 : -Infinity,
      maxVal: _isSol ? _maxStroke : Infinity,
      enabled: Boolean(isSimRunning) && (_isVolt || _isAmm || _isGas || _isUs || _isSol),
    }
  );
  const gasVoutSmoothed = useSmoothedValue(
    _isGas ? Number(_safeState.aout_v ?? 0) : 0,
    {
      mode: "linear",
      windowMs: 50,
      fps: 36,
      enabled: Boolean(isSimRunning) && _isGas,
    }
  );
  const [rotorDeg, setRotorDeg] = useState(0);
  const rpm = Number(state?.rpm || 0);
  const hasManualRpm = comp.parameters?.manual_rpm !== undefined;
  const targetRpm = hasManualRpm ? Number(comp.parameters.manual_rpm) : (isSimRunning ? rpm : 0);
  const activeRpm = useSmoothedValue(targetRpm, {
    mode: "linear",
    windowMs: 50,
    fps: 36,
    enabled: isSimRunning && !hasManualRpm,
  });

  const activeRpmRef = useRef(activeRpm);
  activeRpmRef.current = activeRpm;
  const isRotorSpinning = Math.abs(activeRpm) >= 0.2;

  useEffect(() => {
    if (!isRotorSpinning) return;
    let raf;
    let last = performance.now();
    const tick = (now) => {
      const rawMs = now - last;
      if (rawMs < 32) {
        raf = requestAnimationFrame(tick);
        return;
      }
      const dt = Math.min(0.12, rawMs / 1000);
      last = now;
      const curRpm = activeRpmRef.current;
      // Cap visual angular speed at 540 deg/s (90 RPM visual) to prevent stroboscopic aliasing while preserving direction
      const rawDegPerSec = curRpm * 6.0;
      const degPerSec = Math.sign(rawDegPerSec) * Math.min(540, Math.abs(rawDegPerSec));
      setRotorDeg((d) => (((d + degPerSec * dt) % 360) + 360) % 360);
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [isRotorSpinning]);

  const w = spec.width || 80;
  const h = spec.height || 60;
  const cx = w / 2;
  const cy = h / 2;
  const kind = state?.kind || "";

  // 0d. Batch-4 Interactive Overlays (ESP32-C3, ST7735 TFT, BLDC Motor, Robot Wheel)
  if (modelId === "mcu.esp32_c3_supermini") {
    const pwr = isSimRunning && Boolean(state?.powered);
    return (
      <g pointerEvents="none">
        <circle cx={w * 0.28} cy={h * 0.32} r={3.2} fill={pwr ? "#22c55e" : "#1e293b"} stroke={pwr ? "#86efac" : "#475569"} strokeWidth={0.8} />
        <rect x={cx - 30} y={h + 3} width={60} height={13} rx={3} fill="rgba(2,6,23,0.88)" stroke={pwr ? "#22c55e" : "#64748b"} strokeWidth={0.8} />
        <text x={cx} y={h + 12} textAnchor="middle" fill={pwr ? "#86efac" : "#cbd5e1"} fontSize={7.2} fontFamily="monospace" fontWeight="700">
          {pwr ? "C3: ON" : "ESP32-C3"}
        </text>
      </g>
    );
  }

  if (modelId === "display.tft_st7735") {
    const lit = isSimRunning ? Boolean(state?.backlight) : Boolean(Number(comp.parameters?.backlight ?? 1)) && Boolean(Number(comp.parameters?.test_pattern ?? 1));
    const showBars = lit && Boolean(Number(comp.parameters?.test_pattern ?? 1));
    const sx = 4.7;
    const sy = 8.4;
    const sw = 86.8;
    const sh = 116.9;
    const colors = ["#ef4444", "#f59e0b", "#22c55e", "#06b6d4", "#3b82f6", "#a855f7"];
    return (
      <g pointerEvents="none">
        {isSimRunning && state?.powered ? (
          <g>
            <rect x={sx} y={sy} width={sw} height={sh} rx={2} fill={lit ? "#0f172a" : "#020617"} stroke="#38bdf8" strokeWidth={0.7} />
            {showBars && colors.map((col, idx) => (
              <rect key={col} x={sx + (sw / colors.length) * idx} y={sy + 4} width={sw / colors.length} height={sh * 0.42} fill={col} opacity={0.82} />
            ))}
            <text x={sx + sw / 2} y={sy + sh * 0.66} textAnchor="middle" fill={lit ? "#7dd3fc" : "#475569"} fontSize={8} fontFamily="monospace" fontWeight="700">
              ST7735
            </text>
            <text x={sx + sw / 2} y={sy + sh * 0.79} textAnchor="middle" fill={lit ? "#94a3b8" : "#334155"} fontSize={6.5} fontFamily="monospace">
              128×160 SPI
            </text>
          </g>
        ) : null}
        <rect x={cx - 28} y={h + 3} width={56} height={13} rx={3} fill="rgba(2,6,23,0.88)" stroke={isSimRunning && state?.powered ? "#38bdf8" : "#64748b"} strokeWidth={0.8} />
        <text x={cx} y={h + 12} textAnchor="middle" fill={isSimRunning && state?.powered ? "#7dd3fc" : "#cbd5e1"} fontSize={7.2} fontFamily="monospace" fontWeight="700">
          {isSimRunning && state?.powered ? "TFT: ON" : "TFT 1.8\""}
        </text>
      </g>
    );
  }

  if (modelId === "actuator.bldc_motor") {
    const rpm = Number(state?.rpm ?? comp.parameters?.preview_rpm ?? 0);
    const spinning = Math.abs(rpm) > 0.5;
    const dur = spinning ? Math.max(0.18, Math.min(2.5, 60 / Math.max(20, Math.abs(rpm)))) : 0;
    const bCy = h * 0.34;
    const bR = Math.min(w, h) * 0.34;
    return (
      <g pointerEvents="none">
        {spinning && (
          <g transform={`translate(${cx}, ${bCy})`}>
            <g>
              <animateTransform attributeName="transform" type="rotate" from={rpm >= 0 ? "0 0 0" : "360 0 0"} to={rpm >= 0 ? "360 0 0" : "0 0 0"} dur={`${dur.toFixed(2)}s`} repeatCount="indefinite" />
              <line x1={0} y1={-bR} x2={0} y2={bR} stroke="#38bdf8" strokeWidth={2} opacity={0.8} strokeLinecap="round" />
              <line x1={-bR} y1={0} x2={bR} y2={0} stroke="#f59e0b" strokeWidth={2} opacity={0.8} strokeLinecap="round" />
            </g>
          </g>
        )}
        <rect x={cx - 30} y={h + 3} width={60} height={13} rx={3} fill="rgba(2,6,23,0.88)" stroke={spinning ? "#38bdf8" : "#64748b"} strokeWidth={0.8} />
        <text x={cx} y={h + 12} textAnchor="middle" fill={spinning ? "#7dd3fc" : "#cbd5e1"} fontSize={7.2} fontFamily="monospace" fontWeight="700">
          {spinning ? `${Math.round(rpm)} RPM` : "BLDC 0 RPM"}
        </text>
      </g>
    );
  }

  if (modelId === "robotics.wheel") {
    const dir = Number(comp.parameters?.direction ?? 1) < 0 ? -1 : 1;
    const rpm = Number(state?.rpm ?? (Math.abs(Number(comp.parameters?.speed_rpm ?? 0)) * dir));
    const spinning = Math.abs(rpm) > 0.5;
    const dur = spinning ? Math.max(0.25, Math.min(4.0, 60 / Math.max(15, Math.abs(rpm)))) : 0;
    const r = Math.min(w, h) * 0.36;
    return (
      <g pointerEvents="none">
        {spinning && (
          <g transform={`translate(${cx}, ${h / 2})`}>
            <g>
              <animateTransform attributeName="transform" type="rotate" from={rpm >= 0 ? "0 0 0" : "360 0 0"} to={rpm >= 0 ? "360 0 0" : "0 0 0"} dur={`${dur.toFixed(2)}s`} repeatCount="indefinite" />
              <circle cx={0} cy={-r} r={4} fill="#38bdf8" />
              <circle cx={0} cy={r} r={4} fill="#f59e0b" opacity={0.85} />
              <line x1={-r} y1={0} x2={r} y2={0} stroke="#38bdf8" strokeWidth={1.6} opacity={0.65} />
            </g>
          </g>
        )}
        <rect x={cx - 30} y={h + 3} width={60} height={13} rx={3} fill="rgba(2,6,23,0.88)" stroke={spinning ? "#34d399" : "#64748b"} strokeWidth={0.8} />
        <text x={cx} y={h + 12} textAnchor="middle" fill={spinning ? "#6ee7b7" : "#cbd5e1"} fontSize={7.2} fontFamily="monospace" fontWeight="700">
          {spinning ? `${Math.round(rpm)} RPM` : "WHEEL 0"}
        </text>
      </g>
    );
  }

  // 0c. Batch-3 Interactive Overlays (TB6612FNG, VL53L0X, GY-271, LiPo 3S, LM2596, Pi Camera)
  if (modelId === "driver.tb6612fng") {
    const stby = Boolean(state?.standby ?? true);
    const activeA = Math.abs(Number(state?.out_a_v ?? 0)) > 0.3;
    const activeB = Math.abs(Number(state?.out_b_v ?? 0)) > 0.3;
    const label = !isSimRunning ? "TB6612" : stby ? "STBY" : `A:${activeA ? "ON" : "0"} B:${activeB ? "ON" : "0"}`;
    const color = !isSimRunning ? "#94a3b8" : stby ? "#f59e0b" : "#34d399";
    return (
      <g pointerEvents="none">
        <rect x={cx - 30} y={h + 3} width={60} height={13} rx={3} fill="rgba(2,6,23,0.88)" stroke={color} strokeWidth={0.8} />
        <text x={cx} y={h + 12} textAnchor="middle" fill={color} fontSize={7.2} fontFamily="monospace" fontWeight="700">
          {label}
        </text>
      </g>
    );
  }

  if (modelId === "sensor.vl53l0x") {
    const distMm = Number(state?.distance_mm ?? comp.parameters?.distance_mm ?? 250);
    const powered = Boolean(state?.powered);
    return (
      <g pointerEvents="none">
        {isSimRunning && powered && (
          <line x1={cx} y1={-16} x2={cx} y2={h * 0.25} stroke="#ef4444" strokeWidth={1.6} strokeDasharray="3 2" opacity={0.85} />
        )}
        <rect x={cx - 30} y={h + 3} width={60} height={13} rx={3} fill="rgba(2,6,23,0.88)" stroke={powered ? "#38bdf8" : "#64748b"} strokeWidth={0.8} />
        <text x={cx} y={h + 12} textAnchor="middle" fill={powered ? "#7dd3fc" : "#cbd5e1"} fontSize={7.4} fontFamily="monospace" fontWeight="700">
          {Math.round(distMm)}mm
        </text>
      </g>
    );
  }

  if (modelId === "sensor.gy271_compass") {
    const hdg = ((Number(state?.heading_deg ?? comp.parameters?.heading_deg ?? 0) % 360) + 360) % 360;
    const dirs = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"];
    const card = dirs[Math.round(hdg / 45) % 8];
    const dialCx = cx;
    const dialCy = h * 0.42;
    return (
      <g pointerEvents="none">
        <circle cx={dialCx} cy={dialCy} r={14} fill="rgba(2,6,23,0.72)" stroke="#38bdf8" strokeWidth={1} />
        <g transform={`translate(${dialCx}, ${dialCy}) rotate(${hdg})`}>
          <line x1={0} y1={7} x2={0} y2={-11} stroke="#ef4444" strokeWidth={2} strokeLinecap="round" />
          <line x1={0} y1={0} x2={0} y2={9} stroke="#cbd5e1" strokeWidth={1.4} strokeLinecap="round" />
          <circle r={2} fill="#f8fafc" />
        </g>
        <rect x={cx - 28} y={h + 3} width={56} height={13} rx={3} fill="rgba(2,6,23,0.88)" stroke="#38bdf8" strokeWidth={0.8} />
        <text x={cx} y={h + 12} textAnchor="middle" fill="#e2e8f0" fontSize={7.4} fontFamily="monospace" fontWeight="700">
          {Math.round(hdg)}° {card}
        </text>
      </g>
    );
  }

  if (modelId === "source.lipo_3s") {
    const vNom = Number(state?.voltage ?? comp.parameters?.voltage ?? 11.1);
    return (
      <g pointerEvents="none">
        <rect x={cx - 32} y={h + 3} width={64} height={13} rx={3} fill="rgba(2,6,23,0.88)" stroke="#f59e0b" strokeWidth={0.8} />
        <text x={cx} y={h + 12} textAnchor="middle" fill="#fde68a" fontSize={7.5} fontFamily="monospace" fontWeight="700">
          3S {vNom.toFixed(1)}V
        </text>
      </g>
    );
  }

  if (modelId === "power.lm2596_buck") {
    const vOut = isSimRunning && state?.v_out !== undefined
      ? Number(state.v_out)
      : Number(comp.parameters?.vout_target ?? 5.0);
    return (
      <g pointerEvents="none">
        <rect x={cx - 32} y={h + 3} width={64} height={13} rx={3} fill="rgba(2,6,23,0.88)" stroke="#34d399" strokeWidth={0.8} />
        <text x={cx} y={h + 12} textAnchor="middle" fill="#6ee7b7" fontSize={7.5} fontFamily="monospace" fontWeight="700">
          OUT {vOut.toFixed(2)}V
        </text>
      </g>
    );
  }

  if (modelId === "sensor.pi_camera") {
    const active = Boolean(Number(comp.parameters?.active ?? state?.active ?? 0));
    const powered = Boolean(state?.powered);
    const rec = active && (!isSimRunning || powered);
    return (
      <g
        style={{ cursor: "pointer" }}
        onMouseDown={(e) => {
          e.stopPropagation();
          const next = active ? 0 : 1;
          onUpdateComponent?.(comp.id, {
            parameters: { ...(comp.parameters || {}), active: next },
          });
        }}
      >
        <circle cx={w - 8} cy={10} r={4} fill={rec ? "#ef4444" : "#334155"} stroke="#f8fafc" strokeWidth={0.7} />
        <rect x={cx - 22} y={h + 3} width={44} height={13} rx={3} fill="rgba(2,6,23,0.88)" stroke={rec ? "#ef4444" : "#64748b"} strokeWidth={0.8} />
        <text x={cx} y={h + 12} textAnchor="middle" fill={rec ? "#fca5a5" : "#cbd5e1"} fontSize={7.4} fontFamily="monospace" fontWeight="700">
          {rec ? "● REC" : "STBY"}
        </text>
      </g>
    );
  }

  // 0b. Batch-2 Interactive Overlays (TTP223, Limit Switch, Rocker Switch, Slide Pot, 18650)
  if (modelId === "sensor.ttp223") {
    const touched = Boolean(Number(comp.parameters?.touched ?? state?.touched ?? 0));
    return (
      <g
        style={{ cursor: "pointer" }}
        onMouseDown={(e) => {
          e.stopPropagation();
          const next = touched ? 0 : 1;
          onUpdateComponent?.(comp.id, {
            parameters: { ...(comp.parameters || {}), touched: next },
            initialState: { ...(comp.initialState || {}), touched: Boolean(next) },
          });
        }}
      >
        <circle cx={cx} cy={h * 0.34} r={Math.min(w, h) * 0.24} fill={touched ? "rgba(56,189,248,0.32)" : "rgba(56,189,248,0.06)"} stroke={touched ? "#38bdf8" : "rgba(148,163,184,0.45)"} strokeWidth={1.4} />
        <text x={cx} y={h + 10} textAnchor="middle" fill={touched ? "#38bdf8" : "#94a3b8"} fontSize={7.5} fontFamily="monospace" fontWeight="700">
          {touched ? "TOUCH: HIGH" : "TOUCH"}
        </text>
      </g>
    );
  }

  if (modelId === "switch.limit") {
    const pressed = Boolean(Number(comp.parameters?.pressed ?? state?.pressed ?? 0));
    return (
      <g
        style={{ cursor: "pointer" }}
        onMouseDown={(e) => {
          e.stopPropagation();
          const next = pressed ? 0 : 1;
          onUpdateComponent?.(comp.id, {
            parameters: { ...(comp.parameters || {}), pressed: next },
            initialState: { ...(comp.initialState || {}), pressed: Boolean(next) },
          });
        }}
      >
        <rect x={cx - 24} y={h + 3} width={48} height={13} rx={4} fill={pressed ? "#065f46" : "#1e293b"} stroke={pressed ? "#34d399" : "#64748b"} strokeWidth={0.9} />
        <text x={cx} y={h + 12} textAnchor="middle" fill={pressed ? "#6ee7b7" : "#cbd5e1"} fontSize={7.5} fontFamily="monospace" fontWeight="700">
          {pressed ? "HIT (NO)" : "OPEN (NC)"}
        </text>
      </g>
    );
  }

  if (modelId === "switch.rocker") {
    const closed = Boolean(comp.initialState?.closed ?? (Number(comp.parameters?.closed ?? comp.parameters?.position ?? 0) > 0.5));
    return (
      <g
        style={{ cursor: "pointer" }}
        onMouseDown={(e) => {
          e.stopPropagation();
          const next = !closed;
          onUpdateComponent?.(comp.id, {
            initialState: { ...(comp.initialState || {}), closed: next },
            parameters: { ...(comp.parameters || {}), closed: next ? 1 : 0, position: next ? 1 : 0 },
          });
        }}
      >
        <rect x={cx - 18} y={h + 3} width={36} height={13} rx={6} fill={closed ? "#065f46" : "#1e293b"} stroke={closed ? "#10b981" : "#64748b"} strokeWidth={1} />
        <circle cx={closed ? cx + 10 : cx - 10} cy={h + 9.5} r={4} fill={closed ? "#34d399" : "#94a3b8"} />
        <text x={cx} y={h + 24} textAnchor="middle" fill={closed ? "#34d399" : "#94a3b8"} fontSize={7.5} fontFamily="monospace" fontWeight="700">
          {closed ? "ON" : "OFF"}
        </text>
      </g>
    );
  }

  if (modelId === "passive.slide_potentiometer") {
    return <SlidePotOverlay comp={comp} state={state} onUpdateComponent={onUpdateComponent} w={w} h={h} />;
  }

  if (modelId === "source.battery_18650") {
    const vNom = Number(state?.voltage ?? comp.parameters?.voltage ?? 3.7);
    return (
      <g pointerEvents="none">
        <rect x={cx - 24} y={h + 3} width={48} height={13} rx={3} fill="rgba(2,6,23,0.85)" stroke="#38bdf8" strokeWidth={0.8} />
        <text x={cx} y={h + 12} textAnchor="middle" fill="#e2e8f0" fontSize={7.5} fontFamily="monospace" fontWeight="700">
          {vNom.toFixed(2)}V
        </text>
      </g>
    );
  }

  // 0. Interactive 2-Axis Analog Joystick
  if (modelId === "sensor.joystick") {
    return <JoystickOverlay comp={comp} state={state} isSimRunning={isSimRunning} onUpdateComponent={onUpdateComponent} w={w} h={h} />;
  }

  // 1. Interactive Pushbuttons (hold mouse down to press, release to open)
  if (modelId === "switch.pushbutton" || modelId === "switch.push_button_no") {
    const pressed = Boolean(comp.initialState?.pressed ?? state?.pressed);
    return (
      <g
        style={{ cursor: "pointer" }}
        onMouseDown={(e) => {
          e.stopPropagation();
          onUpdateComponent?.(comp.id, { initialState: { ...(comp.initialState || {}), pressed: true } });
        }}
        onMouseUp={(e) => {
          e.stopPropagation();
          onUpdateComponent?.(comp.id, { initialState: { ...(comp.initialState || {}), pressed: false } });
        }}
        onMouseLeave={() => {
          if (pressed) {
            onUpdateComponent?.(comp.id, { initialState: { ...(comp.initialState || {}), pressed: false } });
          }
        }}
      >
        <circle
          cx={cx}
          cy={cy}
          r={Math.min(w, h) * 0.28}
          fill={pressed ? "#22c55e" : "rgba(15,23,42,0.45)"}
          stroke={pressed ? "#86efac" : "#94a3b8"}
          strokeWidth={1.5}
        />
        <text x={cx} y={h + 10} textAnchor="middle" fill={pressed ? "#4ade80" : "#94a3b8"} fontSize={8} fontFamily="monospace">
          {pressed ? "PRESSED" : "PUSH"}
        </text>
      </g>
    );
  }

  // 2. Interactive Slide / SPST / SPDT Toggle Switches (click to flip ON/OFF)
  if (modelId === "switch.slide" || modelId === "switch.spst" || modelId === "switch.spdt") {
    const closed = Boolean(
      comp.initialState?.closed ?? comp.parameters?.closed ?? (Number(comp.parameters?.position ?? 0) > 0.5)
    );
    return (
      <g
        style={{ cursor: "pointer" }}
        onMouseDown={(e) => {
          e.stopPropagation();
          const next = !closed;
          onUpdateComponent?.(comp.id, {
            initialState: { ...(comp.initialState || {}), closed: next },
            parameters: { ...(comp.parameters || {}), closed: next, position: next ? 1 : 0 },
          });
        }}
      >
        <rect
          x={cx - 16}
          y={h + 2}
          width={32}
          height={12}
          rx={6}
          fill={closed ? "#065f46" : "#1e293b"}
          stroke={closed ? "#10b981" : "#64748b"}
          strokeWidth={1}
        />
        <circle cx={closed ? cx + 9 : cx - 9} cy={h + 8} r={4} fill={closed ? "#34d399" : "#94a3b8"} />
        <text x={cx} y={h + 23} textAnchor="middle" fill={closed ? "#34d399" : "#94a3b8"} fontSize={8} fontFamily="monospace">
          {closed ? "ON" : "OFF"}
        </text>
      </g>
    );
  }

  // 3. Interactive 4-Position DIP Switch
  if (modelId === "switch.dip_4") {
    const bits = [1, 2, 3, 4].map((i) => Boolean(comp.parameters?.[`sw${i}`]));
    return (
      <g>
        {bits.map((on, idx) => {
          const bx = 10 + idx * ((w - 20) / 4);
          return (
            <rect
              key={idx}
              x={bx}
              y={cy - 10}
              width={10}
              height={20}
              rx={2}
              fill={on ? "#22c55e" : "#334155"}
              stroke="#e2e8f0"
              strokeWidth={0.8}
              style={{ cursor: "pointer" }}
              onMouseDown={(e) => {
                e.stopPropagation();
                onUpdateComponent?.(comp.id, {
                  parameters: { ...(comp.parameters || {}), [`sw${idx + 1}`]: !on },
                });
              }}
            />
          );
        })}
      </g>
    );
  }

  // 3b. Interactive 4x4 Matrix Keypad (white-glyph-centered 1:1 hitboxes)
  if (modelId === "switch.keypad_4x4") {
    const keys = [
      ["1", "2", "3", "A"],
      ["4", "5", "6", "B"],
      ["7", "8", "9", "C"],
      ["*", "0", "#", "D"],
    ];
    const cells = [
      { r: 0, c: 0, nx: 0.0637, ny: 0.0443, nw: 0.1903, nh: 0.1416 },
      { r: 0, c: 1, nx: 0.2903, ny: 0.0443, nw: 0.1903, nh: 0.1416 },
      { r: 0, c: 2, nx: 0.5182, ny: 0.0443, nw: 0.1903, nh: 0.1416 },
      { r: 0, c: 3, nx: 0.7436, ny: 0.0443, nw: 0.1903, nh: 0.1416 },
      { r: 1, c: 0, nx: 0.0637, ny: 0.2125, nw: 0.1903, nh: 0.1416 },
      { r: 1, c: 1, nx: 0.2903, ny: 0.2125, nw: 0.1903, nh: 0.1416 },
      { r: 1, c: 2, nx: 0.5182, ny: 0.2125, nw: 0.1903, nh: 0.1416 },
      { r: 1, c: 3, nx: 0.7436, ny: 0.2125, nw: 0.1903, nh: 0.1416 },
      { r: 2, c: 0, nx: 0.0637, ny: 0.3806, nw: 0.1903, nh: 0.1416 },
      { r: 2, c: 1, nx: 0.2903, ny: 0.3806, nw: 0.1903, nh: 0.1416 },
      { r: 2, c: 2, nx: 0.5182, ny: 0.3806, nw: 0.1903, nh: 0.1416 },
      { r: 2, c: 3, nx: 0.7436, ny: 0.3806, nw: 0.1903, nh: 0.1416 },
      { r: 3, c: 0, nx: 0.0637, ny: 0.55, nw: 0.1903, nh: 0.1416 },
      { r: 3, c: 1, nx: 0.2903, ny: 0.55, nw: 0.1903, nh: 0.1416 },
      { r: 3, c: 2, nx: 0.5182, ny: 0.55, nw: 0.1903, nh: 0.1416 },
      { r: 3, c: 3, nx: 0.7436, ny: 0.55, nw: 0.1903, nh: 0.1416 }
    ];
    const ar = Number(comp.parameters?.active_row ?? comp.initialState?.active_row ?? 0);
    const ac = Number(comp.parameters?.active_col ?? comp.initialState?.active_col ?? 0);

    const setKeyState = (rowNum, colNum) => {
      onUpdateComponent?.(comp.id, {
        parameters: { ...(comp.parameters || {}), active_row: rowNum, active_col: colNum },
        initialState: { ...(comp.initialState || {}), active_row: rowNum, active_col: colNum },
      });
    };

    return (
      <g>
        {cells.map(({ r: rIdx, c: cIdx, nx, ny, nw, nh }) => {
          const label = keys[rIdx][cIdx];
          const active = ar === rIdx + 1 && ac === cIdx + 1;
          return (
            <rect
              key={label}
              x={w * nx}
              y={h * ny}
              width={w * nw}
              height={h * nh}
              rx={2.5}
              style={{ cursor: "pointer" }}
              fill={active ? "rgba(34, 197, 94, 0.42)" : "rgba(255, 255, 255, 0.001)"}
              stroke={active ? "#4ade80" : "transparent"}
              strokeWidth={1.3}
              onMouseDown={(e) => {
                e.stopPropagation();
                setKeyState(rIdx + 1, cIdx + 1);
              }}
              onMouseUp={(e) => {
                e.stopPropagation();
                if (active) setKeyState(0, 0);
              }}
              onMouseLeave={() => {
                if (active) setKeyState(0, 0);
              }}
              onTouchStart={(e) => {
                e.stopPropagation();
                setKeyState(rIdx + 1, cIdx + 1);
              }}
              onTouchEnd={(e) => {
                e.stopPropagation();
                setKeyState(0, 0);
              }}
            />
          );
        })}
      </g>
    );
  }
  // 3c. Interactive Rotary Encoder (- / step+push / +)
  if (modelId === "switch.rotary_encoder") {
    const step = Number(comp.parameters?.step_position || 0);
    const pressed = Boolean(comp.initialState?.pressed ?? comp.parameters?.pressed);
    return (
      <g>
        <g
          style={{ cursor: "pointer" }}
          onMouseDown={(e) => {
            e.stopPropagation();
            onUpdateComponent?.(comp.id, {
              parameters: { ...(comp.parameters || {}), step_position: step - 1 },
            });
          }}
        >
          <rect x={cx - 26} y={h + 2} width={14} height={13} rx={3} fill="#1e293b" stroke="#64748b" strokeWidth={0.9} />
          <text x={cx - 19} y={h + 11} textAnchor="middle" fill="#e2e8f0" fontSize={9} fontFamily="monospace" pointerEvents="none">-</text>
        </g>
        <g
          style={{ cursor: "pointer" }}
          onMouseDown={(e) => {
            e.stopPropagation();
            onUpdateComponent?.(comp.id, {
              initialState: { ...(comp.initialState || {}), pressed: true },
              parameters: { ...(comp.parameters || {}), pressed: true },
            });
          }}
          onMouseUp={(e) => {
            e.stopPropagation();
            onUpdateComponent?.(comp.id, {
              initialState: { ...(comp.initialState || {}), pressed: false },
              parameters: { ...(comp.parameters || {}), pressed: false },
            });
          }}
        >
          <rect x={cx - 10} y={h + 2} width={20} height={13} rx={3} fill={pressed ? "#065f46" : "#0f172a"} stroke={pressed ? "#10b981" : "#38bdf8"} strokeWidth={0.9} />
          <text x={cx} y={h + 11} textAnchor="middle" fill="#38bdf8" fontSize={8} fontFamily="monospace" pointerEvents="none">{step}</text>
        </g>
        <g
          style={{ cursor: "pointer" }}
          onMouseDown={(e) => {
            e.stopPropagation();
            onUpdateComponent?.(comp.id, {
              parameters: { ...(comp.parameters || {}), step_position: step + 1 },
            });
          }}
        >
          <rect x={cx + 12} y={h + 2} width={14} height={13} rx={3} fill="#1e293b" stroke="#64748b" strokeWidth={0.9} />
          <text x={cx + 19} y={h + 11} textAnchor="middle" fill="#e2e8f0" fontSize={9} fontFamily="monospace" pointerEvents="none">+</text>
        </g>
      </g>
    );
  }

  const hasManualOverride =
    comp.parameters?.manual_angle !== undefined ||
    comp.parameters?.manual_rpm !== undefined ||
    comp.parameters?.manual_buzz ||
    comp.parameters?.manual_energized !== undefined ||
    comp.parameters?.manual_step !== undefined;
  if ((!isSimRunning || !state) && !hasManualOverride) return null;
  state = state || {};

  // 4 & 5. Single LED & RGB LED are rendered directly via TinkercadLedSvg
  if (kind === "led" || modelId === "semiconductor.led" || kind === "rgb_led" || modelId === "display.rgb_led") {
    return null;
  }

  // 6. NeoPixel 12-LED Ring
  if (kind === "neopixel_ring" || modelId === "display.neopixel_ring_12") {
    return <NeoPixelRingOverlay state={state} comp={comp} w={w} h={h} />;
  }

  // 7. 16x2 Character LCD Display (Bright Blue Backlight Glow + Crisp White 5x8 Dot-Matrix)
  if (kind === "lcd_character" || modelId === "display.lcd_16x2" || modelId === "display.lcd_character") {
    const lines = state.lines || ["", ""];
    const bl = Number(
      state.backlight_brightness !== undefined
        ? state.backlight_brightness
        : state.backlight === false
          ? 0
          : 1
    );
    const contrast = Number(state.contrast !== undefined ? state.contrast : 1.0);

    const HD44780_5X8 = {
      " ": [0,0,0,0,0,0,0,0], "!": [4,4,4,4,4,0,4,0], '"': [10,10,10,0,0,0,0,0],
      "#": [10,10,31,10,31,10,10,0], "$": [4,15,20,14,5,30,4,0], "%": [24,25,2,4,8,19,3,0],
      "&": [12,18,20,8,21,18,13,0], "'": [6,4,8,0,0,0,0,0], "(": [2,4,8,8,8,4,2,0],
      ")": [8,4,2,2,2,4,8,0], "*": [0,4,21,14,21,4,0,0], "+": [0,4,4,31,4,4,0,0],
      ",": [0,0,0,0,0,6,4,8], "-": [0,0,0,31,0,0,0,0], ".": [0,0,0,0,0,6,6,0],
      "/": [0,1,2,4,8,16,0,0], "0": [14,17,19,21,25,17,14,0], "1": [4,12,4,4,4,4,14,0],
      "2": [14,17,1,2,4,8,31,0], "3": [31,2,4,2,1,17,14,0], "4": [2,6,10,18,31,2,2,0],
      "5": [31,16,30,1,1,17,14,0], "6": [6,8,16,30,17,17,14,0], "7": [31,1,2,4,8,8,8,0],
      "8": [14,17,17,14,17,17,14,0], "9": [14,17,17,15,1,2,12,0], ":": [0,6,6,0,6,6,0,0],
      ";": [0,6,6,0,6,4,8,0], "<": [2,4,8,16,8,4,2,0], "=": [0,0,31,0,31,0,0,0],
      ">": [8,4,2,1,2,4,8,0], "?": [14,17,1,2,4,0,4,0], "@": [14,17,1,13,21,21,14,0],
      "A": [14,17,17,17,31,17,17,0], "B": [30,17,17,30,17,17,30,0], "C": [14,17,16,16,16,17,14,0],
      "D": [28,18,17,17,17,18,28,0], "E": [31,16,16,30,16,16,31,0], "F": [31,16,16,30,16,16,16,0],
      "G": [14,17,16,23,17,17,15,0], "H": [17,17,17,31,17,17,17,0], "I": [14,4,4,4,4,4,14,0],
      "J": [7,2,2,2,2,18,12,0], "K": [17,18,20,24,20,18,17,0], "L": [16,16,16,16,16,16,31,0],
      "M": [17,27,21,21,17,17,17,0], "N": [17,17,25,21,19,17,17,0], "O": [14,17,17,17,17,17,14,0],
      "P": [30,17,17,30,16,16,16,0], "Q": [14,17,17,17,21,18,13,0], "R": [30,17,17,30,20,18,17,0],
      "S": [15,16,16,14,1,1,30,0], "T": [31,4,4,4,4,4,4,0], "U": [17,17,17,17,17,17,14,0],
      "V": [17,17,17,17,17,10,4,0], "W": [17,17,17,21,21,21,10,0], "X": [17,17,10,4,10,17,17,0],
      "Y": [17,17,17,10,4,4,4,0], "Z": [31,1,2,4,8,16,31,0], "[": [14,8,8,8,8,8,14,0],
      "\\": [0,16,8,4,2,1,0,0], "]": [14,2,2,2,2,2,14,0], "^": [4,10,17,0,0,0,0,0],
      "_": [0,0,0,0,0,0,31,0], "`": [8,4,2,0,0,0,0,0],
      "a": [0,0,14,1,15,17,15,0], "b": [16,16,22,25,17,17,30,0], "c": [0,0,14,16,16,17,14,0],
      "d": [1,1,13,19,17,17,15,0], "e": [0,0,14,17,31,16,14,0], "f": [6,9,8,28,8,8,8,0],
      "g": [0,0,15,17,15,1,14], "h": [16,16,22,25,17,17,17,0], "i": [4,0,12,4,4,4,14,0],
      "j": [2,0,6,2,2,18,12], "k": [16,16,18,20,24,20,18,0], "l": [12,4,4,4,4,4,14,0],
      "m": [0,0,26,21,21,17,17,0], "n": [0,0,22,25,17,17,17,0], "o": [0,0,14,17,17,17,14,0],
      "p": [0,0,30,17,30,16,16], "q": [0,0,13,19,15,1,1], "r": [0,0,22,25,16,16,16,0],
      "s": [0,0,14,16,14,1,30,0], "t": [8,8,28,8,8,9,6,0], "u": [0,0,17,17,17,19,13,0],
      "v": [0,0,17,17,17,10,4,0], "w": [0,0,17,17,21,21,10,0], "x": [0,0,17,10,4,10,17,0],
      "y": [0,0,17,17,15,1,14], "z": [0,0,31,2,4,8,31,0],
    };

    const scrX = w * 0.096341;
    const scrY = h * 0.310811;
    const scrW = w * 0.807317;
    const scrH = h * 0.383784;

    const CELL_COLS = [[0.14878, 0.185366], [0.192683, 0.230488], [0.237805, 0.27439], [0.281707, 0.318293], [0.326829, 0.363415], [0.370732, 0.407317], [0.414634, 0.45122], [0.459756, 0.496341], [0.503659, 0.540244], [0.54878, 0.585366], [0.592683, 0.629268], [0.636585, 0.673171], [0.681707, 0.718293], [0.72561, 0.762195], [0.769512, 0.807317], [0.814634, 0.85122]];
    const CELL_ROWS = [[0.343243, 0.497297], [0.508108, 0.662162]];

    let onDotsPath = "";
    for (let r = 0; r < 2; r++) {
      const rowStr = String(lines[r] || "").padEnd(16, " ").slice(0, 16);
      const [ry0, ry1] = CELL_ROWS[r];
      const cellY = h * ry0;
      const cellH = h * (ry1 - ry0);
      const insetY = cellH * 0.06;
      const dotPitchY = (cellH - insetY * 2) / 8;
      const dotH = dotPitchY * 0.84;
      for (let c = 0; c < 16; c++) {
        const [cx0n, cx1n] = CELL_COLS[c];
        const cellX = w * cx0n;
        const cellW = w * (cx1n - cx0n);
        const insetX = cellW * 0.07;
        const dotPitchX = (cellW - insetX * 2) / 5;
        const dotW = dotPitchX * 0.84;
        const ch = rowStr[c];
        const glyph = HD44780_5X8[ch] || HD44780_5X8[" "];
        for (let gy = 0; gy < 8; gy++) {
          const rowBits = glyph[gy];
          if (!rowBits) continue;
          const py = cellY + insetY + gy * dotPitchY;
          for (let gx = 0; gx < 5; gx++) {
            if (rowBits & (1 << (4 - gx))) {
              const px = cellX + insetX + gx * dotPitchX;
              onDotsPath += `M${px.toFixed(2)},${py.toFixed(2)}h${dotW.toFixed(2)}v${dotH.toFixed(2)}h-${dotW.toFixed(2)}Z`;
            }
          }
        }
      }
    }

    const glowOpacity = bl > 0.1 ? Math.max(0.12, Math.min(0.28, bl * 0.28)) : 0;
    const offDimOpacity = bl <= 0.1 ? 0.48 : 0;
    const pixelOpacity = Math.max(0.0, Math.min(1.0, contrast));

    return (
      <g pointerEvents="none">
        {glowOpacity > 0.01 && (
          <rect x={scrX} y={scrY} width={scrW} height={scrH} fill={`rgba(56, 189, 248, ${glowOpacity.toFixed(3)})`} />
        )}
        {offDimOpacity > 0.01 && (
          <rect x={scrX} y={scrY} width={scrW} height={scrH} fill={`rgba(3, 10, 28, ${offDimOpacity.toFixed(3)})`} />
        )}
        {onDotsPath && pixelOpacity > 0.02 && (
          <path d={onDotsPath} fill="#ffffff" opacity={pixelOpacity} />
        )}
      </g>
    );
  }

  // 8. OLED SSD1306 Display (Transparent Overlay on Default Screen Color + Live Frame Playback)
  if (kind === "oled_display" || modelId === "display.oled_ssd1306") {
    return <OledDisplayOverlay state={state} w={w} h={h} />;
  }

  // 9. TM1637 4-Digit Display & Single 7-Segment Display
  if (kind === "tm1637" || modelId === "display.tm1637") {
    return <Tm1637Overlay state={state} w={w} h={h} />;
  }
  if (kind === "max7219_matrix" || modelId === "display.max7219_matrix") {
    return <Max7219MatrixOverlay state={state} w={w} h={h} />;
  }
  if (kind === "seven_segment" || modelId === "display.seven_segment") {
    return <SevenSegmentOverlay state={state} w={w} h={h} />;
  }

  // 10. DC Motor (Side-View Cylindrical Shaft) & Stepper Motor (Exact Center D-Shaft)
  if (kind === "dc_motor" || kind === "stepper_motor" || modelId === "actuator.dc_motor" || modelId.startsWith("actuator.stepper")) {
    const isStepper = kind === "stepper_motor" || modelId.startsWith("actuator.stepper");
    const effRpm = activeRpm;
    const hasManualStep = comp.parameters?.manual_step !== undefined;
    const stepPos = hasManualStep
      ? Number(comp.parameters.manual_step)
      : Number(state.steps ?? comp.parameters?.step_position ?? 0);
    const stepAng = hasManualStep
      ? stepPos * Number(comp.parameters?.step_angle ?? 1.8)
      : Number(state.angle ?? (stepPos * Number(comp.parameters?.step_angle ?? 1.8)));
    const active = Math.abs(effRpm) >= 0.2 || Boolean(state.energized) || hasManualStep;

    if (isStepper) {
      // Exact measured shaft center inside trimmed stepper-motor.png: (0.4992w, 0.2893h)
      const hubX = w * 0.4992;
      const hubY = h * 0.2893;
      const shaftAngle = (isSimRunning && !hasManualStep) ? rotorDeg : stepAng;
      return (
        <g pointerEvents="none">
          {/* High-contrast rotating rotor indicator & steel D-shaft on NEMA-17 bearing hub */}
          <g transform={`translate(${hubX}, ${hubY}) rotate(${shaftAngle})`}>
            <circle r={11.5} fill="rgba(15, 23, 42, 0.82)" stroke={active ? "#38bdf8" : "#64748b"} strokeWidth={1.3} />
            <line x1={-10} y1={0} x2={10} y2={0} stroke="#475569" strokeWidth={1.4} />
            <line x1={0} y1={-10} x2={0} y2={10} stroke="#475569" strokeWidth={1.4} />
            <line x1={0} y1={0} x2={10.5} y2={0} stroke="#f59e0b" strokeWidth={2.4} strokeLinecap="round" />
            <circle cx={8.2} cy={0} r={2.1} fill="#38bdf8" />
            <circle r={4.2} fill="#e2e8f0" stroke="#334155" strokeWidth={0.9} />
          </g>
          <rect x={cx - 32} y={-15} width={64} height={13} rx={3} fill="rgba(2,6,23,0.88)" stroke={active ? "#38bdf8" : "#475569"} strokeWidth={0.8} />
          <text x={cx} y={-6} textAnchor="middle" fill="#e2e8f0" fontSize={8} fontFamily="monospace" fontWeight="700">
            {Math.round(((shaftAngle % 360) + 360) % 360)}° • {Math.round(Math.abs(effRpm))}RPM
          </text>
        </g>
      );
    }

    // Side-view DC motor (dc-motor.png): horizontal steel shaft spans x=[0.802w .. 0.994w], centerline y=0.4987h
    const shX = w * 0.802;
    const shW = w * 0.192;
    const shCy = h * 0.4987;
    const shR = 3.4;
    const rad = (rotorDeg * Math.PI) / 180;
    const clipId = `dc-shaft-clip-${comp.id}`;
    return (
      <g pointerEvents="none">
        <defs>
          <clipPath id={clipId}>
            <rect x={shX} y={shCy - shR} width={shW} height={shR * 2} rx={1.1} />
          </clipPath>
        </defs>
        {/* 3D cylindrical side-view machined keyway & specular highlight bands rolling across shaft */}
        <g clipPath={`url(#${clipId})`}>
          {[0, (2 * Math.PI) / 3, (4 * Math.PI) / 3].map((phase, idx) => {
            const theta = rad + phase;
            const yOff = Math.sin(theta) * (shR - 0.6);
            const facing = Math.cos(theta);
            if (facing <= -0.15) return null;
            const bandH = Math.max(0.7, 1.5 * Math.max(0.15, facing));
            const opacity = Math.min(0.85, Math.max(0.15, facing * 0.85));
            return (
              <rect
                key={idx}
                x={shX}
                y={shCy + yOff - bandH / 2}
                width={shW}
                height={bandH}
                fill={idx === 0 ? "#1e293b" : "#f8fafc"}
                opacity={opacity.toFixed(2)}
              />
            );
          })}
        </g>
        <rect x={cx - 31} y={-15} width={62} height={13} rx={3} fill="rgba(2,6,23,0.88)" stroke={active ? "#38bdf8" : "#475569"} strokeWidth={0.8} />
        <text x={cx} y={-6} textAnchor="middle" fill="#e2e8f0" fontSize={8} fontFamily="monospace" fontWeight="700">
          {Math.round(Math.abs(effRpm))} RPM {effRpm < -0.2 ? "↺" : effRpm > 0.2 ? "↻" : ""}
        </text>
      </g>
    );
  }

  // 11. Micro Servo SG90: Live angle badge overlay (horn is rendered directly in main component sprite)
  if (kind === "servo" || modelId === "actuator.servo" || modelId === "actuator.servo_motor") {
    return (
      <TinkercadServoOverlay
        comp={comp}
        spec={spec}
        state={state}
        isSimRunning={isSimRunning}
        w={w}
        h={h}
        cx={cx}
      />
    );
  }

  // 12. Digital Voltmeter, Ammeter, Voltage Source & Current Source Readouts (No Backlight, Pixel-Aligned)
  const isVoltmeter = kind === "voltmeter" || modelId === "instrument.voltmeter";
  const isAmmeter = kind === "ammeter" || modelId === "instrument.ammeter";
  const isVoltSource =
    kind === "dc_supply" ||
    kind === "voltage_source" ||
    modelId === "source.dc_supply" ||
    modelId === "source.voltage_ideal";
  const isCurrSource =
    kind === "current_source" ||
    modelId === "source.current_ideal";

  if (isVoltmeter || isAmmeter || isVoltSource || isCurrSource) {
    // In OFF / paused mode, do not display 0 on Voltmeter or Ammeter
    if ((isVoltmeter || isAmmeter) && !isSimRunning && !state?.powered) {
      return null;
    }

    const rawVal = isVoltSource
      ? Number(state?.voltage ?? state?.v_out ?? comp?.parameters?.voltage ?? comp?.initialState?.voltage ?? 5.0)
      : isCurrSource
      ? Number(state?.current_a ?? state?.current ?? state?.i_out ?? comp?.parameters?.current ?? comp?.parameters?.current_a ?? comp?.initialState?.current ?? 1.0)
      : primarySmoothedVal;

    const isNeg = rawVal < -1e-4;
    let absV = Math.abs(rawVal);
    let kPrefix = false;
    if (absV >= 1000.0) {
      kPrefix = true;
      absV = absV / 1000.0;
    }

    let digits = ["0", "0", "0"];
    let dpIdx = 1;
    if (absV >= 1000.0) {
      digits = ["O", "L", " "];
      dpIdx = -1;
    } else if (isNeg) {
      if (absV >= 100.0) {
        const s = Math.min(999, Math.round(absV)).toString().padStart(3, "0");
        digits = ["-", s[0], s[1]];
        dpIdx = -1;
      } else if (absV >= 10.0) {
        const s = Math.round(absV).toString().padStart(2, "0");
        digits = ["-", s[0], s[1]];
        dpIdx = -1;
      } else {
        const s = absV.toFixed(1).replace(".", "").padStart(2, "0").slice(0, 2);
        digits = ["-", s[0], s[1]];
        dpIdx = 1;
      }
    } else {
      if (absV >= 100.0) {
        const s = Math.min(999, Math.round(absV)).toString().padStart(3, "0");
        digits = [s[0], s[1], s[2]];
        dpIdx = -1;
      } else if (absV >= 10.0) {
        const s = absV.toFixed(1).replace(".", "").padStart(3, "0").slice(0, 3);
        digits = [s[0], s[1], s[2]];
        dpIdx = 1;
      } else {
        const s = absV.toFixed(2).replace(".", "").padStart(3, "0").slice(0, 3);
        digits = [s[0], s[1], s[2]];
        dpIdx = 0;
      }
    }

    const SEG_MAP = {
      "0": ["a", "b", "c", "d", "e", "f"],
      "1": ["b", "c"],
      "2": ["a", "b", "g", "e", "d"],
      "3": ["a", "b", "g", "c", "d"],
      "4": ["f", "g", "b", "c"],
      "5": ["a", "f", "g", "c", "d"],
      "6": ["a", "f", "g", "e", "c", "d"],
      "7": ["a", "b", "c"],
      "8": ["a", "b", "c", "d", "e", "f", "g"],
      "9": ["a", "b", "c", "d", "f", "g"],
      "-": ["g"],
      "O": ["a", "b", "c", "d", "e", "f"],
      "L": ["f", "e", "d"],
      " ": [],
    };

    const segFill = isAmmeter ? "#22c55e" : "#ff3b3b";
    const segStroke = isAmmeter ? "rgba(74, 222, 128, 0.45)" : "rgba(255, 68, 68, 0.45)";

    const meterGeo = isVoltmeter
      ? {'x0s': [0.09238, 0.27021, 0.44919], 'glyphW': 0.14588, 'y0': 0.13261, 'h': 0.25246, 'slant': 0.01463}
      : isAmmeter
      ? {'x0s': [0.09238, 0.27021, 0.44919], 'glyphW': 0.14588, 'y0': 0.13261, 'h': 0.25246, 'slant': 0.01463}
      : { x0s: [0.662, 0.752, 0.842], glyphW: 0.076, y0: 0.422, h: 0.146, slant: 0.008 };

    const glyphW = meterGeo.glyphW * w;
    const slotW = glyphW / 0.70044;
    const inkY0 = meterGeo.y0 * h;
    const inkH = meterGeo.h * h;
    const winH = inkH / 0.61342;
    const winY = inkY0 - 0.19329 * winH;
    const slantPx = meterGeo.slant * w;
    const gapW = (meterGeo.x0s[1] - meterGeo.x0s[0] - meterGeo.glyphW) * w;
    const dotR = isVoltSource || isCurrSource ? Math.max(0.95, w * 0.009) : Math.max(1.4, w * 0.014);

    return (
      <g pointerEvents="none">
        {digits.map((ch, idx) => {
          const lit = new Set(SEG_MAP[ch] || []);
          const glyphX0 = meterGeo.x0s[idx] * w;
          const dx = glyphX0 - 0.14868 * slotW;
          return (
            <g key={idx}>
              {Object.entries(SEVEN_SEG_NORM_POLYS).map(([segKey, pts]) => {
                const isOn = lit.has(segKey);
                if (!isOn) return null;
                const polyStr = pts
                  .map(([nx, ny]) => {
                    const yPos = winY + ny * winH;
                    const yFrac = Math.max(0, Math.min(1, (yPos - inkY0) / Math.max(1, inkH)));
                    const shearX = (0.5 - yFrac) * slantPx;
                    return `${(dx + nx * slotW + shearX).toFixed(2)},${yPos.toFixed(2)}`;
                  })
                  .join(" ");
                return (
                  <polygon
                    key={segKey}
                    points={polyStr}
                    fill={segFill}
                    stroke="none" 
                  />
                );
              })}
              {dpIdx === idx && (
                <circle
                  cx={glyphX0 + glyphW + Math.max(1.2, gapW * 0.42)}
                  cy={inkY0 + inkH * 0.94}
                  r={dotR}
                  fill={segFill}
                />
              )}
            </g>
          );
        })}
        {kPrefix && (
          <text
            x={(meterGeo.x0s[2] + meterGeo.glyphW) * w + 2}
            y={inkY0 + inkH * 0.94}
            textAnchor="start"
            fill={segFill}
            fontSize={isVoltSource || isCurrSource ? 6.5 : 9.0}
            fontFamily="monospace"
            fontWeight="900"
          >
            k
          </text>
        )}
      </g>
    );
  }

  // 12b. Sensor Readouts (MQ-2 Gas Sensor & HC-SR04 Ultrasonic — 36 FPS linear smoothing)
  if (kind === "gas_sensor" || modelId === "sensor.gas_mq2") {
    const ppm = Math.round(primarySmoothedVal);
    const vOut = gasVoutSmoothed;
    const alarm = Boolean(state.alarm);
    return (
      <g pointerEvents="none">
        <rect x={cx - 38} y={-15} width={76} height={13} rx={3} fill="rgba(2,6,23,0.88)" stroke={alarm ? "#ef4444" : "#38bdf8"} strokeWidth={0.8} />
        <text x={cx} y={-6} textAnchor="middle" fill={alarm ? "#f87171" : "#e2e8f0"} fontSize={7.5} fontFamily="monospace" fontWeight="700">
          {ppm}ppm • {vOut.toFixed(2)}V
        </text>
      </g>
    );
  }

  if (kind === "ultrasonic" || modelId === "sensor.ultrasonic_hcsr04") {
    const dist = primarySmoothedVal;
    return (
      <g pointerEvents="none">
        <rect x={cx - 30} y={-15} width={60} height={13} rx={3} fill="rgba(2,6,23,0.88)" stroke="#38bdf8" strokeWidth={0.8} />
        <text x={cx} y={-6} textAnchor="middle" fill="#e2e8f0" fontSize={8} fontFamily="monospace" fontWeight="700">
          {dist.toFixed(0)} cm
        </text>
      </g>
    );
  }

  // 12c. Linear Solenoid (36 FPS quadratic plunger travel + force readout)
  if (kind === "solenoid" || modelId === "actuator.solenoid") {
    const maxStroke = Math.max(1, Number(comp.parameters?.max_stroke_mm ?? 10));
    const stroke = primarySmoothedVal;
    const ratio = Math.min(1, Math.max(0, stroke / maxStroke));
    const energized = Boolean(state.energized) || ratio > 0.05;
    const travelPx = ratio * (w * 0.16);
    return (
      <g pointerEvents="none">
        <rect x={w * 0.72 + travelPx} y={cy - 4.5} width={w * 0.22} height={9} rx={2} fill="#cbd5e1" stroke="#475569" strokeWidth={0.9} />
        <rect x={cx - 34} y={-15} width={68} height={13} rx={3} fill="rgba(2,6,23,0.88)" stroke={energized ? "#22c55e" : "#475569"} strokeWidth={0.8} />
        <text x={cx} y={-6} textAnchor="middle" fill={energized ? "#4ade80" : "#e2e8f0"} fontSize={7.5} fontFamily="monospace" fontWeight="700">
          {stroke.toFixed(1)}mm • {Number(state.force_n ?? 0).toFixed(1)}N
        </text>
      </g>
    );
  }

  // 13. Audio Buzzer (Acoustic waves centered on top aperture 0.4980w, 0.1549h — no label above buzzer)
  if ((kind === "buzzer" || modelId === "audio.buzzer" || modelId === "actuator.buzzer") && ((isSimRunning && state.active) || comp.parameters?.manual_buzz)) {
    const holeX = w * 0.4980;
    const holeY = h * 0.1549;
    const pulse = (rotorDeg % 360) / 360;
    return (
      <g pointerEvents="none">
        <circle cx={holeX} cy={holeY} r={5 + pulse * 12} fill="none" stroke="#fbbf24" strokeWidth={1.4} opacity={0.9 - pulse * 0.7} />
        <circle cx={holeX} cy={holeY} r={11 + pulse * 12} fill="none" stroke="#f59e0b" strokeWidth={1.0} opacity={0.65 - pulse * 0.55} />
      </g>
    );
  }

  // 14. 5V Relay SPDT (Exact PCB SMD LED Positions + Contact Pill)
  if (kind === "relay" || modelId === "actuator.relay_5v" || modelId === "switch.relay_5v") {
    const manualOv = comp.parameters?.manual_energized;
    const energized = manualOv === true || manualOv === false ? manualOv : Boolean(state.energized);
    const pwrOk = Number(state.vcc ?? 0) >= 3.5 || energized || isSimRunning;
    // Exact measured SMD LED centers on relay-5v.png: Red=(0.1152w, 0.1561h), Green=(0.6628w, 0.1549h)
    const redX = w * 0.1152;
    const redY = h * 0.1561;
    const grnX = w * 0.6628;
    const grnY = h * 0.1549;
    return (
      <g pointerEvents="none">
        {/* Top-Right Green Power SMD LED */}
        {pwrOk && <circle cx={grnX} cy={grnY} r={5.5} fill="rgba(74,222,128,0.42)" />}
        <rect x={grnX - 2.4} y={grnY - 1.6} width={4.8} height={3.2} rx={0.8} fill={pwrOk ? "#4ade80" : "#14532d"} />
        {/* Top-Left Red Trigger SMD LED */}
        {energized && <circle cx={redX} cy={redY} r={5.5} fill="rgba(248,113,113,0.48)" />}
        <rect x={redX - 2.4} y={redY - 1.6} width={4.8} height={3.2} rx={0.8} fill={energized ? "#f87171" : "#450a0a"} />
        {/* Contact state readout above relay */}
        <rect x={cx - 32} y={-15} width={64} height={13} rx={3} fill="rgba(2,6,23,0.88)" stroke={energized ? "#22c55e" : "#f59e0b"} strokeWidth={0.8} />
        <text x={cx} y={-6} textAnchor="middle" fill={energized ? "#4ade80" : "#fbbf24"} fontSize={8} fontFamily="monospace" fontWeight="700">
          {energized ? "COM → NO" : "COM → NC"}
        </text>
      </g>
    );
  }

  return null;
});

const StaticWiresLayer = React.memo(function StaticWiresLayer({ routedWires, selectedWireId }) {
  return routedWires.map(({ wire, p1, p2, d }) => {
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
  });
});

const MemoPartPins = React.memo(function MemoPartPins({
  compId,
  portsWithHoles,
  pinEditMode,
  hoveredPortKey,
  draggingPinPort,
  onSelectComponent,
  setHoveredPort,
  setDraggingPin,
  onStartOrFinishWire,
}) {
  return portsWithHoles.map((wp) => {
    const { portKey, insertedHole, localPort } = wp;
    const isHovered = hoveredPortKey === portKey;
    return (
      <g
        key={portKey}
        transform={`translate(${wp.x}, ${wp.y})`}
        style={{ cursor: pinEditMode ? "move" : "crosshair" }}
        onMouseEnter={() =>
          setHoveredPort({
            key: portKey,
            worldNet: insertedHole?.worldNet || null,
          })
        }
        onMouseLeave={() => setHoveredPort(null)}
        onMouseDown={(e) => {
          e.stopPropagation();
          if (pinEditMode) {
            onSelectComponent?.(compId);
            setDraggingPin({
              compId,
              portName: wp.portName,
            });
            return;
          }
          onStartOrFinishWire({
            componentId: compId,
            portName: wp.portName,
          });
        }}
      >
        <circle r={6} fill="transparent" />
        <circle
          r={isHovered ? 3.2 : pinEditMode ? 2.6 : 1.8}
          fill={insertedHole ? "#10b981" : "#f59e0b"}
          stroke={pinEditMode ? "#38bdf8" : "#0f172a"}
          strokeWidth={pinEditMode ? 1.1 : 0.7}
        />
        {(isHovered || draggingPinPort === wp.portName) && (
          <g transform="translate(0, -16)" pointerEvents="none">
            <rect
              x={-54}
              y={-11}
              width={108}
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
              {pinEditMode && localPort
                ? `${wp.label} (${localPort.x}, ${localPort.y})`
                : insertedHole
                ? `${wp.label} [${insertedHole.id}]`
                : wp.label}
            </text>
          </g>
        )}
      </g>
    );
  });
});

const MemoPlacedPart = React.memo(function MemoPlacedPart({
  item,
  isSelected,
  compState,
  isSimRunning,
  pinEditMode,
  hoveredPortKey,
  draggingPinPort,
  clientToWorld,
  onSelectComponent,
  setDraggingComp,
  onUpdateComponent,
  setHoveredPort,
  setDraggingPin,
  onStartOrFinishWire,
}) {
  const { comp, modelId, spec, rot, cx, cy, hb, portsWithHoles } = item;
  return (
    <g>
      <g transform={`translate(${comp.x}, ${comp.y}) rotate(${rot}, ${cx}, ${cy})`}>
        {(modelId === "semiconductor.led" || modelId === "display.rgb_led") ? (
          <TinkercadLedSvg
            comp={comp}
            modelId={modelId}
            spec={spec}
            state={compState}
            isSimRunning={isSimRunning}
          />
        ) : (spec.imageUrl === "/components/micro-servo-sg90.png" || spec.imageUrl === "/components/servo-motor.png") ? (
          <TinkercadServoSvg
            comp={comp}
            spec={spec}
            state={compState}
            isSimRunning={isSimRunning}
          />
        ) : spec.imageUrl ? (
          <TrimmedComponentImage
            imageUrl={getJoystickSpriteUrl(modelId, comp, compState, spec.imageUrl)}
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

        {/lcd|oled|tm1637|max7219|seven_segment|motor|stepper|servo|voltmeter|ammeter|supply|source|gas|ultrasonic|solenoid|buzzer|relay|potentiometer|switch|button|neopixel|rgb|joystick|ttp223|battery_18650|tb6612|vl53|gy271|compass|lipo|lm2596|pi_camera|esp32_c3|st7735|tft|bldc|wheel/i.test(modelId) && (
          <LiveComponentOverlay
            comp={comp}
            modelId={modelId}
            spec={spec}
            state={compState}
            isSimRunning={isSimRunning}
            onUpdateComponent={onUpdateComponent}
          />
        )}
      </g>

      <MemoPartPins
        compId={comp.id}
        portsWithHoles={portsWithHoles}
        pinEditMode={pinEditMode}
        hoveredPortKey={hoveredPortKey}
        draggingPinPort={draggingPinPort}
        onSelectComponent={onSelectComponent}
        setHoveredPort={setHoveredPort}
        setDraggingPin={setDraggingPin}
        onStartOrFinishWire={onStartOrFinishWire}
      />
    </g>
  );
});

const Tinkercad2DCanvas = React.memo(function Tinkercad2DCanvas({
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
  simState = {},
  componentStates,
  isSimRunning = false,
  onUpdateComponent,
  onCancelWireMode,
}) {
  const calVer = usePortCalibrationVersion();

  const svgRef = useRef(null);
  const [pan, setPan] = useState({ x: 50, y: 45 });
  const [zoom, setZoom] = useState(0.95);
  const [panning, setPanning] = useState(null);
  const [draggingComp, setDraggingComp] = useState(null);
  const [draggingPin, setDraggingPin] = useState(null);
  const [pinEditMode, setPinEditMode] = useState(false);
  const [copiedPins, setCopiedPins] = useState(false);
  const [pinOverrides, setPinOverrides] = useState(() => {
    try {
      const parsed = JSON.parse(localStorage.getItem("mgix_pin_overrides") || "{}");
      for (const k of ["mcu.arduino_pro_mini", "mcu.arduino_due", "actuator.servo_motor"]) {
        delete parsed[k];
      }
      localStorage.setItem("mgix_pin_overrides", JSON.stringify(parsed));
      return parsed;
    } catch {
      return {};
    }
  });
  const [snapPreviewHoles, setSnapPreviewHoles] = useState([]);
  const [pendingWireStart, setPendingWireStart] = useState(null);
  const [pointerWorld, setPointerWorld] = useState(null);
  const [hoveredPort, setHoveredPort] = useState(null);
  const [hoveredHole, setHoveredHole] = useState(null);

  const getEffectiveSpec = (modelId) => {
    const base = getCalibratedSpec(modelId);
    if (!base) return null;
    const ov = pinOverrides[modelId];
    if (!ov || !base.ports) return base;
    const nextPorts = { ...base.ports };
    for (const [portName, coords] of Object.entries(ov)) {
      if (nextPorts[portName]) {
        nextPorts[portName] = { ...nextPorts[portName], x: coords.x, y: coords.y };
      }
    }
    return { ...base, ports: nextPorts };
  };

  const worldToCompLocal = (wPos, comp, spec) => {
    const rot = comp.rotation || 0;
    const cx = spec.width / 2;
    const cy = spec.height / 2;
    const dx = wPos.x - comp.x - cx;
    const dy = wPos.y - comp.y - cy;
    const rad = (-rot * Math.PI) / 180;
    const ux = dx * Math.cos(rad) - dy * Math.sin(rad);
    const uy = dx * Math.sin(rad) + dy * Math.cos(rad);
    return {
      x: Number((ux + cx).toFixed(1)),
      y: Number((uy + cy).toFixed(1)),
    };
  };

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

  const partGeometries = useMemo(() => {
    return placedParts
      .map((comp) => {
        const modelId = comp.modelId || comp.type;
        const spec = getEffectiveSpec(modelId);
        if (!spec) return null;
        const rot = comp.rotation || 0;
        const cx = spec.width / 2;
        const cy = spec.height / 2;
        const hb = spec.hitbox || { x: 0, y: 0, width: spec.width, height: spec.height };
        const rawPorts = getAllComponentWorldPorts(comp, spec);
        const portsWithHoles = rawPorts.map((wp) => ({
          ...wp,
          portKey: `${comp.id}:${wp.portName}`,
          insertedHole: findNearestBoardHole(wp.x, wp.y, boards, 2.5),
          localPort: spec.ports?.[wp.portName] || null,
        }));
        return { comp, modelId, spec, rot, cx, cy, hb, portsWithHoles };
      })
      .filter(Boolean);
  }, [placedParts, boards, pinOverrides, calVer]);

  const routedWires = useMemo(() => {
    const compMap = new Map(components.map((c) => [c.id, c]));
    const boardMap = new Map(boards.map((b) => [b.id, b]));
    return wires
      .map((wire) => {
        const p1 = resolveEndpointPosition(wire.from, components, boards, compMap, boardMap);
        const p2 = resolveEndpointPosition(wire.to, components, boards, compMap, boardMap);
        if (!p1 || !p2) return null;
        return { wire, p1, p2, d: computeOrthogonalWirePath(p1, p2, wire.waypoints) };
      })
      .filter(Boolean);
  }, [wires, components, boards]);

  const activeHoveredNet = hoveredPort?.worldNet || hoveredHole?.worldNet || null;

  const panZoomRef = React.useRef({ pan, zoom });
  panZoomRef.current = { pan, zoom };

  const clientToWorld = React.useCallback((clientX, clientY) => {
    const rect = svgRef.current?.getBoundingClientRect();
    if (!rect) return { x: 0, y: 0 };
    const pz = panZoomRef.current;
    return {
      x: (clientX - rect.left - pz.pan.x) / pz.zoom,
      y: (clientY - rect.top - pz.pan.y) / pz.zoom,
    };
  }, []);

  const wireInteractionRef = React.useRef({ pendingWireStart: null, activeWireColor, onAddWire });
  wireInteractionRef.current = { pendingWireStart, activeWireColor, onAddWire };

  const handleStartDragBoard = React.useCallback((e, b) => {
    const wPos = clientToWorld(e.clientX, e.clientY);
    onSelectComponent?.(b.id);
    setDraggingComp({
      id: b.id,
      isBoard: true,
      offsetX: wPos.x - b.x,
      offsetY: wPos.y - b.y,
    });
  }, [clientToWorld, onSelectComponent]);

  const handleStartOrFinishWire = React.useCallback((endpoint) => {
    const cur = wireInteractionRef.current;
    if (!cur.pendingWireStart) {
      setPendingWireStart(endpoint);
      return;
    }
    cur.onAddWire?.({
      id: `wire_${Date.now()}_${Math.random().toString(36).slice(2, 6)}`,
      from: cur.pendingWireStart,
      to: endpoint,
      color: cur.activeWireColor,
    });
    setPendingWireStart(null);
  }, []);

  const handleMouseMove = (e) => {
    const wPos = clientToWorld(e.clientX, e.clientY);
    if (pendingWireStart) {
      setPointerWorld(wPos);
    }

    if (draggingPin) {
      const comp = components.find((c) => c.id === draggingPin.compId);
      if (!comp) return;
      const modelId = comp.modelId || comp.type;
      const spec = getEffectiveSpec(modelId);
      if (!spec) return;
      const local = worldToCompLocal(wPos, comp, spec);
      setPinOverrides((prev) => {
        const next = {
          ...prev,
          [modelId]: {
            ...(prev[modelId] || {}),
            [draggingPin.portName]: local,
          },
        };
        try {
          localStorage.setItem("mgix_pin_overrides", JSON.stringify(next));
        } catch {}
        return next;
      });
      return;
    }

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

      const spec = getEffectiveSpec(comp.modelId || comp.type);
      const snapped = snapComponentToBreadboard(comp, rawX, rawY, boards, spec);
      setSnapPreviewHoles(snapped.snappedHoles);
      onMoveComponent?.(comp.id, snapped.x, snapped.y);
    }
  };

  const handleMouseUp = () => {
    setPanning(null);
    setDraggingComp(null);
    setDraggingPin(null);
    setSnapPreviewHoles([]);
  };

  const pendingStartPos = pendingWireStart
    ? resolveEndpointPosition(pendingWireStart, components, boards)
    : null;

  useEffect(() => {
    const svg = svgRef.current;
    if (!svg) return;

    const onNativeWheel = (e) => {
      e.preventDefault();
      if (e.ctrlKey || e.metaKey) {
        const rect = svg.getBoundingClientRect();
        const mouseX = e.clientX - rect.left;
        const mouseY = e.clientY - rect.top;
        const clamped = Math.max(-40, Math.min(40, e.deltaY));
        const factor = Math.exp(-clamped * 0.008);

        setZoom((prevZoom) => {
          const nextZoom = Math.max(0.25, Math.min(3.5, prevZoom * factor));
          const ratio = nextZoom / prevZoom;
          setPan((prevPan) => ({
            x: mouseX - (mouseX - prevPan.x) * ratio,
            y: mouseY - (mouseY - prevPan.y) * ratio,
          }));
          return nextZoom;
        });
        return;
      }

      setPan((p) => ({ x: p.x - e.deltaX, y: p.y - e.deltaY }));
    };

    svg.addEventListener("wheel", onNativeWheel, { passive: false });
    return () => svg.removeEventListener("wheel", onNativeWheel);
  }, []);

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
        const spec = getEffectiveSpec(modelId);
        const rawX = wPos.x - (spec?.width || 80) / 2;
        const rawY = wPos.y - (spec?.height || 60) / 2;
        const snapped = snapComponentToBreadboard({ modelId }, rawX, rawY, boards, spec);
        onDropNewComponent?.(modelId, snapped.x, snapped.y);
      }}
    >
      <svg
        ref={svgRef}
        style={{
          width: "100%",
          height: "100%",
          display: "block",
          touchAction: "none",
          overscrollBehavior: "none",
        }}
        onMouseDown={(e) => {
          if (e.button !== 0) return;
          const wPos = clientToWorld(e.clientX, e.clientY);

          if (pendingWireStart) {
            const nearHole = findNearestBoardHole(wPos.x, wPos.y, boards, 10);
            if (nearHole) {
              handleStartOrFinishWire({
                boardId: nearHole.boardId,
                holeId: nearHole.id,
                net: nearHole.net,
                x: nearHole.x,
                y: nearHole.y,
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
              hoveredNet={null}
              onHoverHole={setHoveredHole}
              onHoleClick={handleStartOrFinishWire}
              onStartDragBoard={handleStartDragBoard}
            />
          ))}
          <BreadboardNetHighlight boards={boards} hoveredNet={activeHoveredNet} />

          {partGeometries.map((item) => {
            const compId = item.comp.id;
            const liveCompStates = componentStates || simState?.componentStates;
            return (
              <MemoPlacedPart
                key={compId}
                item={item}
                isSelected={compId === selectedComponentId}
                compState={liveCompStates?.[compId]}
                isSimRunning={isSimRunning}
                pinEditMode={pinEditMode}
                hoveredPortKey={hoveredPort?.key?.startsWith(`${compId}:`) ? hoveredPort.key : null}
                draggingPinPort={draggingPin?.compId === compId ? draggingPin.portName : null}
                clientToWorld={clientToWorld}
                onSelectComponent={onSelectComponent}
                setDraggingComp={setDraggingComp}
                onUpdateComponent={onUpdateComponent}
                setHoveredPort={setHoveredPort}
                setDraggingPin={setDraggingPin}
                onStartOrFinishWire={handleStartOrFinishWire}
              />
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

          <StaticWiresLayer routedWires={routedWires} selectedWireId={selectedWireId} />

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

      {pinEditMode && (
        <div
          style={{
            position: "absolute",
            top: 12,
            left: "50%",
            transform: "translateX(-50%)",
            backgroundColor: "rgba(15, 23, 42, 0.95)",
            border: "1px solid #f59e0b",
            color: "#fef3c7",
            padding: "6px 14px",
            borderRadius: 999,
            fontSize: 12,
            display: "flex",
            alignItems: "center",
            gap: 10,
          }}
        >
          <span>Pin Move Mode ON — drag any yellow dot onto its exact pin</span>
          <span
            role="button"
            tabIndex={0}
            onClick={() => setPinEditMode(false)}
            style={{
              padding: "2px 8px",
              borderRadius: 4,
              backgroundColor: "#f59e0b",
              color: "#0f172a",
              fontWeight: 700,
              cursor: "pointer",
              fontSize: 11,
            }}
          >
            Done
          </span>
        </div>
      )}

      {pendingWireStart && !pinEditMode && (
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
        <span
          role="button"
          tabIndex={0}
          onClick={() => {
            setPendingWireStart(null);
            setPinEditMode((m) => !m);
          }}
          style={{
            marginLeft: 4,
            padding: "2px 8px",
            borderRadius: 5,
            backgroundColor: pinEditMode ? "#f59e0b" : "#1e293b",
            color: pinEditMode ? "#0f172a" : "#fbbf24",
            border: "1px solid #f59e0b",
            fontWeight: 700,
            cursor: "pointer",
            fontSize: 11,
          }}
        >
          {pinEditMode ? "Move Pins: ON" : "Move Pins"}
        </span>
        {pinEditMode && (
          <>
            <span
              role="button"
              tabIndex={0}
              onClick={() => {
                navigator.clipboard?.writeText(JSON.stringify(pinOverrides, null, 2));
                setCopiedPins(true);
                setTimeout(() => setCopiedPins(false), 1800);
              }}
              style={{
                padding: "2px 7px",
                borderRadius: 5,
                backgroundColor: "#0284c7",
                color: "#fff",
                cursor: "pointer",
                fontSize: 11,
              }}
            >
              {copiedPins ? "Copied!" : "Copy JSON"}
            </span>
            <span
              role="button"
              tabIndex={0}
              onClick={() => {
                setPinOverrides({});
                try {
                  localStorage.removeItem("mgix_pin_overrides");
                } catch {}
              }}
              style={{
                padding: "2px 7px",
                borderRadius: 5,
                backgroundColor: "#1e293b",
                color: "#94a3b8",
                cursor: "pointer",
                fontSize: 11,
              }}
            >
              Clear
            </span>
          </>
        )}
      </div>
    </div>
  );
});

export default Tinkercad2DCanvas;

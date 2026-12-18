import React, { useCallback, useEffect, useMemo, useState } from "react";
import Tinkercad2DCanvas from "./tinkercad2d.jsx";
import VirtualTestbench from "./VirtualTestbench.jsx";
import AuthProjectsBar from "./components/ui/AuthProjectsBar";
import CodeToCircuitView from "./components/ui/CodeToCircuitView.jsx";
import LibrarySidebar from "./components/ui/LibrarySidebar.jsx";
import InspectorPanel from "./components/ui/InspectorPanel.jsx";
import OscilloscopeDrawer from "./components/ui/OscilloscopeDrawer.jsx";
import { COMPONENT_MODULES, getComponentSpec } from "./components/index.js";
import { snapComponentToBreadboard } from "./utils/breadboardGeometry.js";
import { WIRE_COLORS, buildConnectivityNets } from "./utils/wireRouting.js";

const INITIAL_COMPONENTS = [];

const DESIGNATOR_PREFIX = {
  passive: "R",
  semiconductor: "D",
  ic: "U",
  mcu: "U",
  sensor: "S",
  actuator: "M",
  display: "DS",
  switch: "SW",
  source: "V",
  instrument: "M",
};

function isBoardModel(id) {
  return (
    id === "physical.breadboard_830" ||
    id === "physical.perfboard" ||
    id === "breadboard.perfboard"
  );
}

function runLocalFallbackSimulation(exp) {
  const comps = exp?.components || [];
  const measurements = [];
  const component_states = {};
  const mcu_telemetry = {};

  const us = comps.find((c) => (c.model_id || "").includes("ultrasonic"));
  const ldr = comps.find((c) => (c.model_id || "").includes("ldr"));
  const dist = Number(us?.parameters?.distance_cm ?? 120);
  const lux = Number(ldr?.parameters?.illumination ?? 400);

  for (const c of comps) {
    if (c.model_id === "actuator.dc_motor") {
      const isLeft = c.id.endsWith("L") || c.id.endsWith("1");
      const v = dist < 45 ? (isLeft ? 4.3 : 0.0) : 3.7;
      measurements.push({ name: `component_voltage:${c.id}`, value: v });
    } else if (c.model_id === "semiconductor.led") {
      component_states[c.id] = { kind: "led", on: dist < 45 || lux < 400 };
    } else if (c.model_id === "actuator.buzzer") {
      component_states[c.id] = { kind: "buzzer", active: dist < 35 };
    } else if ((c.model_id || "").startsWith("mcu.")) {
      mcu_telemetry[c.id] = {
        serial_lines: [{ text: `Dist=${dist}cm Lux=${lux} -> ${dist < 45 ? "AVOID" : "CRUISE"}` }],
      };
    }
  }

  return {
    result: {
      measurements,
      metadata: { component_states, mcu_telemetry },
    },
  };
}

function getDefaultComponentParameters(modelId) {
  if (!modelId) return {};
  const spec = getComponentSpec(modelId);
  const specDefaults = spec?.defaultParameters || spec?.defaultParams || {};
  let overrides = {};
  if (modelId === "passive.resistor") overrides = { resistance: 1000 };
  else if (modelId === "passive.potentiometer") overrides = { resistance: 10000, position: 0.5 };
  else if (modelId === "passive.electrolytic_capacitor") overrides = { capacitance: 1e-5 };
  else if (modelId.includes("capacitor")) overrides = { capacitance: 1e-7 };
  else if (modelId === "passive.inductor") overrides = { inductance: 0.01 };
  else if (modelId === "source.battery_9v" || modelId === "source.dc_battery_9v") overrides = { voltage: 9.0 };
  else if (modelId === "source.dc_supply" || modelId === "source.voltage_ideal") overrides = { voltage: 5.0 };
  else if (modelId === "source.current_ideal") overrides = { current: 0.02 };
  else if (modelId === "source.clock") overrides = { frequency: 1000, duty_cycle: 0.5 };
  else if (modelId === "semiconductor.led") overrides = { color: "red" };
  else if (modelId === "switch.dip_4") overrides = { sw1: false, sw2: false, sw3: false, sw4: false };
  else if (modelId === "display.oled_ssd1306") overrides = { i2c_address: 60, brightness: 100 };
  return { ...specDefaults, ...overrides };
}

const EMPTY_SAMPLES = [];
const EMPTY_WAVEFORMS = {};

const APP_SHELL_CSS = `
        #mgix-app-shell {
          height: 100vh;
          width: 100vw;
          display: flex;
          flex-direction: column;
          background: #020617;
          color: #f8fafc;
          overflow: hidden;
          font-family: system-ui, -apple-system, sans-serif;
        }
        #mgix-app-header {
          height: 48px;
          min-height: 48px;
          background: #0f172a;
          border-bottom: 1px solid #1e293b;
          padding: 0 16px;
          display: flex;
          align-items: center;
          justify-content: space-between;
          font-size: 12px;
          box-sizing: border-box;
          flex-shrink: 0;
        }
        #mgix-app-header .hdr-btn {
          display: inline-flex;
          align-items: center;
          gap: 6px;
          height: 30px;
          padding: 0 12px;
          border-radius: 6px;
          font-size: 12px;
          font-weight: 600;
          border: 1px solid #334155;
          background: #1e293b;
          color: #cbd5e1;
          cursor: pointer;
        }
        #mgix-app-header .hdr-btn:hover {
          border-color: #38bdf8;
          color: #ffffff;
        }
        #mgix-app-header .hdr-btn.active-tab {
          background: #0284c7;
          border-color: #38bdf8;
          color: #ffffff;
        }
        #mgix-app-header .hdr-btn.sim-start {
          background: #059669;
          border-color: #10b981;
          color: #ffffff;
        }
        #mgix-app-header .hdr-btn.sim-stop {
          background: #e11d48;
          border-color: #f43f5e;
          color: #ffffff;
        }
        #mgix-app-header .wire-dot {
          width: 18px;
          height: 18px;
          min-width: 18px;
          padding: 0;
          border-radius: 50%;
          cursor: pointer;
        }
      `;

const SIM_TICK_PRESETS = [
  { value: 1e-6, label: "1 µs" },
  { value: 2e-6, label: "2 µs" },
  { value: 5e-6, label: "5 µs" },
  { value: 1e-5, label: "10 µs" },
  { value: 2e-5, label: "20 µs" },
  { value: 5e-5, label: "50 µs" },
  { value: 1e-4, label: "100 µs" },
  { value: 2e-4, label: "200 µs" },
  { value: 5e-4, label: "500 µs" },
  { value: 1e-3, label: "1 ms" },
  { value: 2e-3, label: "2 ms" },
  { value: 5e-3, label: "5 ms" },
  { value: 0.01, label: "10 ms" },
  { value: 0.02, label: "20 ms" },
  { value: 0.05, label: "50 ms" },
  { value: 0.1, label: "100 ms" },
  { value: 0.2, label: "200 ms" },
  { value: 0.5, label: "500 ms" },
  { value: 1.0, label: "1 s" },
];

const SIM_SPEED_PRESETS = [0.001, 0.002, 0.005, 0.01, 0.02, 0.05, 0.1, 0.25, 0.5, 1, 1.5, 2];

function clampSimSpeed(v) {
  const n = Number(v);
  if (!Number.isFinite(n) || n <= 0) return 1.0;
  return Math.max(0.001, Math.min(2.0, n));
}

function clampSimStepDt(v) {
  const n = Number(v);
  if (!Number.isFinite(n) || n <= 0) return 0.1;
  return Math.max(1e-6, Math.min(1.0, n));
}

function formatSimTime(sec, stepDt = 0.1) {
  const t = Number(sec) || 0;
  if (t <= 0) return stepDt < 1e-3 ? "0 µs" : stepDt < 0.1 ? "0 ms" : "0.0s";
  if (t < 1e-3) {
    const us = t * 1e6;
    return `${us >= 100 ? us.toFixed(0) : us >= 10 ? us.toFixed(1) : us.toFixed(2)} µs`;
  }
  if (t < 1) {
    const dec = stepDt < 1e-5 ? 3 : stepDt < 1e-4 ? 2 : 1;
    return `${(t * 1e3).toFixed(dec)} ms`;
  }
  const dec = stepDt < 1e-4 ? 4 : stepDt < 1e-2 ? 3 : stepDt < 0.1 ? 2 : 1;
  return `${t.toFixed(dec)}s`;
}

function formatSpeedLabel(spd) {
  return spd >= 1
    ? (Number.isInteger(spd) ? `${spd}x` : `${Number(spd.toFixed(2))}x`)
    : `${Number(spd.toFixed(3))}x`;
}

function formatNyquistLabel(stepDt) {
  const nyq = 0.5 / Math.max(1e-6, stepDt);
  if (nyq >= 1e3) return `~${(nyq / 1e3).toFixed(nyq >= 1e4 ? 0 : 1)} kHz`;
  return `~${nyq.toFixed(nyq >= 10 ? 0 : 1)} Hz`;
}

export default function App() {
  const [activeView, setActiveView] = useState("workbench"); // "workbench" | "testbench"
  const [experimentName, setExperimentName] = useState("MGIXLAB Unified Circuit");
  const [components, setComponents] = useState(INITIAL_COMPONENTS);
  const [wires, setWires] = useState([]);
  const [selectedComponentId, setSelectedComponentId] = useState(null);
  const [selectedWireId, setSelectedWireId] = useState(null);
  const [activeWireColor, setActiveWireColor] = useState(WIRE_COLORS[0].hex);
  const [isSimRunning, setIsSimRunning] = useState(false);
  const [simDurationModalOpen, setSimDurationModalOpen] = useState(false);
  const [simDurationInput, setSimDurationInput] = useState("15");
  const [simPrerollState, setSimPrerollState] = useState(null);
  const simRunDurationSecRef = React.useRef(15);
  const simTargetEndTimeRef = React.useRef(null);
  const [simSpeed, setSimSpeed] = useState(1);
  const [simSpeedInput, setSimSpeedInput] = useState("1");
  const [simStepDtSec, setSimStepDtSec] = useState(0.1);
  const simSpeedRef = React.useRef(1);
  const simStepDtRef = React.useRef(0.1);
  simSpeedRef.current = simSpeed;
  simStepDtRef.current = simStepDtSec;
  const handleChangeSimSpeed = React.useCallback((val) => {
    const clamped = clampSimSpeed(val);
    simSpeedRef.current = clamped;
    setSimSpeed(clamped);
    setSimSpeedInput(String(Number(clamped.toFixed(3))));
  }, []);
  const handleChangeSimStepDt = React.useCallback((val) => {
    const clamped = clampSimStepDt(val);
    simStepDtRef.current = clamped;
    if (typeof simSessionRef !== "undefined" && simSessionRef?.current) {
      simSessionRef.current.pausedFrames = [];
      simSessionRef.current.pausedStepDt = clamped;
    }
    setSimStepDtSec(clamped);
  }, []);
  const [scopeOpen, setScopeOpen] = useState(false);
  const [timeDivMs, setTimeDivMs] = useState(10);
  const [voltsDiv, setVoltsDiv] = useState(1.0);
  const [scopeSamples, setScopeSamples] = useState([]);
  const [simState, setSimState] = useState({
    componentStates: {},
    mcuTelemetry: {},
    measurements: [],
    waveforms: {},
    waveformTimes: {},
    diagnostics: [],
    error: null,
  });
  const [scopeChannel, setScopeChannel] = useState("");
  const [scopeChannel2, setScopeChannel2] = useState("");

  const modelMap = useMemo(() => {
    const map = new Map();
    for (const spec of COMPONENT_MODULES) {
      map.set(spec.id, {
        id: spec.id,
        version: "1.0.0",
        name: spec.label || spec.id,
        category: spec.category,
        parameters: [],
        ports: Object.entries(spec.ports || {}).map(([pid, p]) => ({
          id: pid,
          name: p.label || pid,
          domain: "electrical",
          interface: "pin",
          direction: "bidirectional",
          properties: {},
        })),
      });
    }
    return map;
  }, []);

  // MGIX_PORTAL_CIRCUIT_LOADER: auto-load sample circuit when ?circuit=<id> is in URL
  useEffect(() => {
    if (!modelMap || modelMap.size === 0) return;
    const params = new URLSearchParams(window.location.search);
    const rawSlug = (params.get("circuit") || "").trim().toLowerCase();
    if (!rawSlug) return;
    if (window.__mgixAppLoadedCircuit === rawSlug) return;
    window.__mgixAppLoadedCircuit = rawSlug;

    const getM = (...ids) => {
      for (const id of ids) {
        if (modelMap.has(id)) return modelMap.get(id);
      }
      return null;
    };

    const pickPort = (mod, ...candidates) => {
      const available = (mod?.ports || []).map((p) => p.id);
      for (const c of candidates) {
        if (available.includes(c)) return c;
        const ci = available.find((a) => a.toLowerCase() === c.toLowerCase());
        if (ci) return ci;
      }
      return candidates[0];
    };

    const mkNative = (m, id, x, y, pOverride = {}) => {
      if (!m) return null;
      const baseParams =
        typeof getDefaultComponentParameters === "function"
          ? getDefaultComponentParameters(m.id)
          : Object.fromEntries(
              (m.parameters || [])
                .filter((p) => p.default !== null && p.default !== undefined)
                .map((p) => [p.id, p.default])
            );
      const mergedParams = { ...baseParams, ...pOverride };
      return {
        id,
        modelId: m.id,
        model_id: m.id,
        name: m.name,
        x,
        y,
        rotation: 0,
        ...mergedParams,
        params: mergedParams,
        parameters: mergedParams,
      };
    };

    const withSketch = (unoModel, sketchCode) => {
      const out = {};
      for (const k of ['code', 'firmware', 'ino', 'nec_code', 'program', 'sketch', 'source_code']) {
        out[k] = sketchCode;
      }
      if (unoModel && Array.isArray(unoModel.parameters)) {
        for (const p of unoModel.parameters) {
          if (/code|sketch|firmware|ino|program|source/i.test(p.id)) {
            out[p.id] = sketchCode;
          }
        }
      }

      return out;
    };

    const uno = getM("mcu.arduino_uno", "mcu.arduino_mega");
    if (!uno) return;

    // Circuit 1 (uno-led-blink)
    if (rawSlug === "uno-led-blink" || rawSlug.includes("blink") || rawSlug.includes("led")) {
      const r1 = getM("passive.resistor");
      const led = getM("semiconductor.led");
      const sketch = `int ticks = 0;\nbool ledOn = false;\n\nvoid setup() {\n  pinMode(13, OUTPUT);\n}\n\nvoid loop() {\n  ticks = ticks + 1;\n  if (ticks >= 6) {\n    ticks = 0;\n    ledOn = !ledOn;\n    digitalWrite(13, ledOn ? HIGH : LOW);\n  }\n  delay(25);\n}`;
      if (r1 && led) {
        setExperimentName('Arduino Uno — LED Blink');
        setComponents([
          mkNative(uno, "UNO", 220, 260, withSketch(uno, sketch)),
          mkNative(r1, "R1", 560, 170, { resistance: 220 }),
          mkNative(led, "LED1", 700, 170, { color: "red" }),
        ].filter(Boolean));
        setSelectedComponentId("UNO");
        setWires([
          { id: "w_c1_1", from: { componentId: "UNO", portName: pickPort(uno, "d13", "D13") }, to: { componentId: "R1", portName: pickPort(r1, "1", "a", "p1") }, color: "#facc15" },
          { id: "w_c1_2", from: { componentId: "R1", portName: pickPort(r1, "2", "b", "p2") }, to: { componentId: "LED1", portName: pickPort(led, "anode", "a", "positive") }, color: "#22c55e" },
          { id: "w_c1_3", from: { componentId: "LED1", portName: pickPort(led, "cathode", "k", "negative") }, to: { componentId: "UNO", portName: pickPort(uno, "gnd", "GND") }, color: "#1e293b" },
        ]);
      }
      return;
    }

    // Circuit 2 (uno-button-buzzer)
    if (rawSlug === "uno-button-buzzer" || rawSlug.includes("buzzer")) {
      const btn = getM("input.pushbutton", "switch.pushbutton");
      const bz = getM("actuator.buzzer", "output.buzzer");
      const sketch = `void setup() {\n  pinMode(2, INPUT_PULLUP);\n  pinMode(8, OUTPUT);\n}\n\nvoid loop() {\n  int pressed = (digitalRead(2) == LOW);\n  digitalWrite(8, pressed ? HIGH : LOW);\n  delay(10);\n}`;
      if (btn && bz) {
        setExperimentName('Arduino Uno — Pushbutton Buzzer');
        setComponents([
          mkNative(uno, "UNO", 220, 260, withSketch(uno, sketch)),
          mkNative(bz, "BZ1", 610, 140),
          mkNative(btn, "BTN1", 610, 340),
        ].filter(Boolean));
        setSelectedComponentId("UNO");
        setWires([
          { id: "w_c2_1", from: { componentId: "BTN1", portName: pickPort(btn, "a", "1", "p1") }, to: { componentId: "UNO", portName: pickPort(uno, "d2", "D2") }, color: "#3b82f6" },
          { id: "w_c2_2", from: { componentId: "BTN1", portName: pickPort(btn, "b", "2", "p2") }, to: { componentId: "UNO", portName: pickPort(uno, "gnd", "GND") }, color: "#1e293b" },
          { id: "w_c2_3", from: { componentId: "UNO", portName: pickPort(uno, "d8", "D8") }, to: { componentId: "BZ1", portName: pickPort(bz, "positive", "pos", "1") }, color: "#f97316" },
          { id: "w_c2_4", from: { componentId: "BZ1", portName: pickPort(bz, "negative", "neg", "2") }, to: { componentId: "UNO", portName: pickPort(uno, "gnd", "GND") }, color: "#1e293b" },
        ]);
      }
      return;
    }

    // Circuit 3 (uno-servo-sweep)
    const servo = getM("actuator.servo", "motor.servo", "actuator.sg90");
    const pot = getM("input.potentiometer", "passive.potentiometer");
    const btn = getM("input.pushbutton", "switch.pushbutton");
    const sketch3 = `#include <Servo.h>\nServo s1;\nint angle = 30;\n\nvoid setup() {\n  pinMode(2, INPUT_PULLUP);\n  s1.attach(9);\n}\n\nvoid loop() {\n  angle = (digitalRead(2) == LOW) ? 140 : 30;\n  s1.write(angle);\n  delay(20);\n}`;
    if (servo) {
      const comps = [
        mkNative(uno, "UNO", 220, 260, withSketch(uno, sketch3)),
        mkNative(servo, "SRV1", 620, 150),
      ];
      const nextWires = [
        { id: "w_c3_1", from: { componentId: "UNO", portName: pickPort(uno, "5v", "5V") }, to: { componentId: "SRV1", portName: pickPort(servo, "vcc", "5v", "positive") }, color: "#ef4444" },
        { id: "w_c3_2", from: { componentId: "UNO", portName: pickPort(uno, "gnd", "GND") }, to: { componentId: "SRV1", portName: pickPort(servo, "gnd", "negative") }, color: "#1e293b" },
        { id: "w_c3_3", from: { componentId: "UNO", portName: pickPort(uno, "d9", "D9") }, to: { componentId: "SRV1", portName: pickPort(servo, "signal", "pwm", "sig") }, color: "#facc15" },
      ];
      if (btn) {
        comps.push(mkNative(btn, "BTN1", 620, 340));
        nextWires.push(
          { id: "w_c3_4", from: { componentId: "BTN1", portName: pickPort(btn, "a", "1", "p1") }, to: { componentId: "UNO", portName: pickPort(uno, "d2", "D2") }, color: "#3b82f6" },
          { id: "w_c3_5", from: { componentId: "BTN1", portName: pickPort(btn, "b", "2", "p2") }, to: { componentId: "UNO", portName: pickPort(uno, "gnd", "GND") }, color: "#1e293b" }
        );
      } else if (pot) {
        comps.push(mkNative(pot, "POT1", 620, 340));
        nextWires.push(
          { id: "w_c3_4", from: { componentId: "UNO", portName: pickPort(uno, "5v", "5V") }, to: { componentId: "POT1", portName: pickPort(pot, "vcc", "1", "left") }, color: "#ef4444" },
          { id: "w_c3_5", from: { componentId: "UNO", portName: pickPort(uno, "gnd", "GND") }, to: { componentId: "POT1", portName: pickPort(pot, "gnd", "3", "right") }, color: "#1e293b" },
          { id: "w_c3_6", from: { componentId: "POT1", portName: pickPort(pot, "wiper", "out", "2") }, to: { componentId: "UNO", portName: pickPort(uno, "a0", "A0") }, color: "#22c55e" }
        );
      }
      setExperimentName('Arduino Uno — Servo Control');
      setComponents(comps.filter(Boolean));
      setSelectedComponentId("UNO");
      setWires(nextWires);
    }
  }, [modelMap]);




  const boards = useMemo(
    () => components.filter((c) => isBoardModel(c.modelId || c.type)),
    [components]
  );

  const connectivityNets = useMemo(
    () => buildConnectivityNets(components, wires, boards),
    [components, wires, boards]
  );

  const experiment = useMemo(() => {
    const expComps = components
      .filter((c) => !isBoardModel(c.modelId || c.type))
      .map((c) => {
        const spec = getComponentSpec(c.modelId || c.type);
        return {
          id: c.id,
          model_id: c.modelId,
          name: c.designator || spec?.label || c.modelId,
          parameters: { ...getDefaultComponentParameters(c.modelId || c.type), ...(c.parameters || {}) },
          ports: Object.entries(spec?.ports || {}).map(([pid, p]) => ({
            id: pid,
            name: p.label || pid,
            domain: "electrical",
            interface: "pin",
            direction: "bidirectional",
            properties: {},
          })),
          initial_state: c.initialState || {},
          position: { x: c.x, y: c.y },
        };
      });

    const expConnections = [];
    let connIdx = 1;
    for (const nodes of Object.values(connectivityNets)) {
      const pinEndpoints = nodes
        .filter((n) => n.startsWith("pin:"))
        .map((n) => {
          const [, component_id, port_id] = n.split(":");
          return { kind: "port", component_id, port_id };
        });
      for (let i = 0; i < pinEndpoints.length - 1; i++) {
        expConnections.push({
          id: `NET_${connIdx++}`,
          endpoints: [pinEndpoints[i], pinEndpoints[i + 1]],
          domain: "electrical",
          properties: { color: "#22c55e" },
        });
      }
    }

    return {
      name: experimentName,
      components: expComps,
      connections: expConnections,
    };
  }, [components, connectivityNets, experimentName]);

  const handleUpdateExperiment = useCallback(
    (nextExp) => {
      if (!nextExp) return;
      if (nextExp.name) setExperimentName(nextExp.name);

      const mainBoard = boards[0] || null;
      const boardList = mainBoard ? [mainBoard] : [];
      const nextPlaced = (nextExp.components || []).map((c, idx) => {
        const spec = getComponentSpec(c.model_id);
        const rawX = c.position?.x ?? 180 + (idx % 4) * 90;
        const rawY = c.position?.y ?? 140 + Math.floor(idx / 4) * 90;
        const snapped = snapComponentToBreadboard(
          { modelId: c.model_id, rotation: 0 },
          rawX,
          rawY,
          boardList,
          spec
        );
        return {
          id: c.id,
          modelId: c.model_id,
          designator: c.name || spec?.label || c.id,
          value: "",
          x: snapped.x,
          y: snapped.y,
          rotation: 0,
          parameters: c.parameters || {},
        };
      });

      const nextWires = (nextExp.connections || [])
        .filter((conn) => Array.isArray(conn.endpoints) && conn.endpoints.length >= 2)
        .map((conn, idx) => ({
          id: conn.id || `wire_tb_${idx}`,
          from: {
            componentId: conn.endpoints[0].component_id,
            portName: conn.endpoints[0].port_id,
          },
          to: {
            componentId: conn.endpoints[1].component_id,
            portName: conn.endpoints[1].port_id,
          },
          color: conn.properties?.color || "#22c55e",
        }));

      simSessionRef.current.sessionId = `sess_${Date.now()}_${Math.random().toString(36).slice(2, 7)}`;
      simSessionRef.current.simTime = 0;
      simSessionRef.current.needsReset = true;
      setComponents([mainBoard, ...nextPlaced]);
      setSelectedComponentId("UNO");
      setWires(nextWires);
    },
    [boards]
  );

  const api = useCallback(async (url, options = {}) => {
    const reqInit = {
      headers: { "Content-Type": "application/json", ...(options.headers || {}) },
      ...options,
    };
    const candidates = url.startsWith("http")
      ? [url]
      : (window.location.port === "5173" ? [url, `http://${window.location.hostname || "127.0.0.1"}:8000${url}`] : [url]);

    let lastErr = null;
    for (const targetUrl of candidates) {
      try {
        const resp = await fetch(targetUrl, reqInit);
        const text = await resp.text();
        let data = {};
        try {
          data = text ? JSON.parse(text) : {};
        } catch {
          throw new Error(`Non-JSON response from ${targetUrl}`);
        }
        if (!resp.ok) {
          return { error: data?.detail || data?.error || `HTTP ${resp.status}` };
        }
        return data;
      } catch (err) {
        lastErr = err;
      }
    }
    return {
      error: `Backend unreachable (${lastErr?.message || "connection refused"}). Start uvicorn on port 8000.`,
    };
  }, []);

  const selectedComponent = useMemo(
    () => components.find((c) => c.id === selectedComponentId) || null,
    [components, selectedComponentId]
  );

  const selectedWire = useMemo(
    () => wires.find((w) => w.id === selectedWireId) || null,
    [wires, selectedWireId]
  );

  const boardsRef = React.useRef(boards);
  boardsRef.current = boards;

  const handleAddComponent = useCallback((modelId, customX = null, customY = null) => {
    const spec = getComponentSpec(modelId);
    if (!spec) return;

    const isBoard = isBoardModel(modelId);
    const curBoards = boardsRef.current;
    const prefix = DESIGNATOR_PREFIX[spec.category] || "X";
    const newId = `comp_${Date.now()}_${Math.random().toString(36).slice(2, 6)}`;

    setComponents((prev) => {
      const rawX = customX !== null ? customX : isBoard ? 40 : 180 + (prev.length % 5) * 30;
      const rawY =
        customY !== null ? customY : isBoard ? 40 + curBoards.length * 320 : 120 + (prev.length % 4) * 30;
      const snapped = isBoard
        ? { x: Math.round(rawX), y: Math.round(rawY) }
        : snapComponentToBreadboard({ modelId }, rawX, rawY, curBoards, spec);
      const count = prev.filter((c) => c.designator?.startsWith(prefix)).length + 1;
      const newComp = {
        id: newId,
        modelId,
        designator: isBoard ? "" : `${prefix}${count}`,
        value: "",
        x: snapped.x,
        y: snapped.y,
        rotation: 0,
        parameters: getDefaultComponentParameters(modelId),
      };
      return [...prev, newComp];
    });
    setSelectedComponentId(newId);
    setSelectedWireId(null);
  }, []);

  const handleMoveComponent = useCallback((id, x, y) => {
    setComponents((prev) => prev.map((c) => (c.id === id ? { ...c, x, y } : c)));
  }, []);

  const handleUpdateComponent = useCallback((id, patch) => {
    setComponents((prev) =>
      prev.map((c) => {
        if (c.id !== id) return c;
        const updated = { ...c, ...patch };
        if (typeof patch.rotation === "number") {
          const spec = getComponentSpec(updated.modelId || updated.type);
          const snapped = snapComponentToBreadboard(updated, updated.x, updated.y, boardsRef.current, spec);
          updated.x = snapped.x;
          updated.y = snapped.y;
        }
        return updated;
      })
    );
  }, []);

  const handleDeleteComponent = useCallback((id) => {
    setComponents((prev) => prev.filter((c) => c.id !== id));
    setWires((prev) =>
      prev.filter((w) => w.from?.componentId !== id && w.to?.componentId !== id)
    );
    setSelectedComponentId((prevSel) => (prevSel === id ? null : prevSel));
  }, []);

  const handleAddWire = useCallback((wire) => {
    setWires((prev) => [...prev, wire]);
    setSelectedWireId(wire.id);
    setSelectedComponentId(null);
  }, []);

  const handleUpdateWire = useCallback((id, patch) => {
    setWires((prev) => prev.map((w) => (w.id === id ? { ...w, ...patch } : w)));
  }, []);

  const handleDeleteWire = useCallback((id) => {
    setWires((prev) => prev.filter((w) => w.id !== id));
    setSelectedWireId((prevSel) => (prevSel === id ? null : prevSel));
  }, []);

  const handleSelectComponent = useCallback((id) => {
    setSelectedComponentId(id);
    if (id) setSelectedWireId(null);
  }, []);

  const handleSelectWire = useCallback((id) => {
    setSelectedWireId(id);
    if (id) setSelectedComponentId(null);
  }, []);

  useEffect(() => {
    const onKeyDown = (e) => {
      if (activeView !== "workbench") return;
      const tag = document.activeElement?.tagName;
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;

      if (e.key === "Delete" || e.key === "Backspace") {
        if (selectedWireId) {
          handleDeleteWire(selectedWireId);
        } else if (selectedComponentId) {
          handleDeleteComponent(selectedComponentId);
        }
      } else if ((e.key === "r" || e.key === "R") && selectedComponentId) {
        const comp = components.find((c) => c.id === selectedComponentId);
        if (comp) {
          handleUpdateComponent(comp.id, { rotation: ((comp.rotation || 0) + 90) % 360 });
        }
      } else if (e.key === "Escape") {
        setSelectedComponentId(null);
        setSelectedWireId(null);
      }
    };

    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [activeView, selectedComponentId, selectedWireId, components, boards]);

  useEffect(() => {
    const base = typeof api === "string" ? api : (window.location.port === "5173" ? `http://${window.location.hostname || "127.0.0.1"}:8000` : "");

    if (!isSimRunning) {
      wakeStepRef.current = null;
      setSimPrerollState(null);
      if (simSessionRef.current.simTime > 0) {
        fetch(`${base}/api/sim/pause`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ session_id: simSessionRef.current.sessionId }),
        }).catch(() => {});
      }
      return;
    }

    let cancelled = false;
    let stepping = false;
    let queuedImmediate = false;
    let nextTimer = null;
    let playoutTimer = null;
    let lastRenderWallAt = 0;
    let lastPrerollUiAt = 0;
    let epochAbortCtrl = new AbortController();
    const initEpoch = (simSessionRef.current.epochCounter || 0) + 1;
    simSessionRef.current.epochCounter = initEpoch;
    let pipeEpoch = initEpoch;
    let activeRenderEpoch = initEpoch;
    let nextSendSeq = 1;
    let nextReceiveSeq = 1;
    let seq1DoneInEpoch = false;
    let epochInFlight = 0;
    let totalInFlight = 0;
    let renderedInEpoch = 0;
    let pipelineWallOrigin = null;
    let pacedDispatches = 0;
    let playoutWallOrigin = null;
    let playoutSimOrigin = null;
    let lastEpochSwitchAt = 0;
    let pendingDirtyFlushTimer = null;
    let ewmaRttMs = 80;
    let sustainedStepMs = 75;
    let seq1DoneAt = null;
    let epochSteadyCount = 0;
    let totalSteadyCompleted = 0;
    let allTargetFramesReceived = false;
    const reorderBuffer = new Map();
    const playoutQueue = [];
    const STEP_DT = clampSimStepDt(simStepDtRef.current);
    const timeEps = Math.min(1e-4, STEP_DT * 0.25);
    let lastAppliedSpeed = clampSimSpeed(simSpeedRef.current);
    let prevRenderedSimT = null;
    const runStartSimT = simSessionRef.current.needsReset ? 0 : (simSessionRef.current.simTime || 0);
    const activeTargetEndT = simTargetEndTimeRef.current;
    const targetStopSimT =
      activeTargetEndT !== null && activeTargetEndT > runStartSimT + timeEps
        ? Number(activeTargetEndT.toFixed(9))
        : Number((runStartSimT + Math.max(STEP_DT, Math.min(150, Number(simRunDurationSecRef.current) || 15))).toFixed(9));
    const totalRunFrames = Math.max(1, Math.round((targetStopSimT - runStartSimT) / STEP_DT));
    let epochStartSimT = runStartSimT;
    let epochFramesNeeded = totalRunFrames;
    let totalRenderedInRun = 0;
    let prerollReleased = false;
    let requiredPrerollFrames = Math.min(totalRunFrames, 5);
    const TARGET_BUFFER_FRAMES = Math.min(totalRunFrames, Math.max(15, Math.min(250, Math.round(1.0 / STEP_DT))));
    const MAX_WINDOW = 8;
    const HARD_MAX_TOTAL_FLIGHT = 14;

    const MAX_PREROLL_CAP = 5000;
    const updatePrerollBudget = (readyCount) => {
      const frameBudgetMs = (STEP_DT * 1000) / clampSimSpeed(simSpeedRef.current);
      const effectiveStepMs = sustainedStepMs * 1.03;
      const computableDuringPlay = Math.floor((totalRunFrames * frameBudgetMs) / Math.max(1, effectiveStepMs));
      const minNeeded = Math.max(5, totalRunFrames - computableDuringPlay + 2);
      requiredPrerollFrames = Math.min(totalRunFrames, minNeeded, MAX_PREROLL_CAP);

      if (!prerollReleased) {
        const remFrames = Math.max(0, requiredPrerollFrames - readyCount);
        const nowUi = performance.now();
        if (remFrames === 0 || readyCount <= 6 || nowUi - lastPrerollUiAt >= 120) {
          lastPrerollUiAt = nowUi;
          const estWaitSec = Number(((remFrames * sustainedStepMs) / 1000).toFixed(1));
          setSimPrerollState({
            readyFrames: readyCount,
            requiredFrames: requiredPrerollFrames,
            totalFrames: totalRunFrames,
            estWaitSec,
          });
        }
      }
    };

    const getTargetInFlight = () => {
      if (!seq1DoneInEpoch) return 1;
      return MAX_WINDOW;
    };

    const scheduleDispatch = (delayMs) => {
      if (cancelled) return;
      if (nextTimer !== null) {
        clearTimeout(nextTimer);
        nextTimer = null;
      }
      nextTimer = setTimeout(() => {
        nextTimer = null;
        runStatefulStep();
      }, Math.max(0, delayMs));
    };

    const switchPipelineEpoch = (immediate = true) => {
      if (pendingDirtyFlushTimer !== null) {
        clearTimeout(pendingDirtyFlushTimer);
        pendingDirtyFlushTimer = null;
      }
      try {
        epochAbortCtrl.abort();
      } catch (_) {}
      epochAbortCtrl = new AbortController();

      const nextEp = (simSessionRef.current.epochCounter || pipeEpoch) + 1;
      simSessionRef.current.epochCounter = nextEp;
      pipeEpoch = nextEp;
      nextSendSeq = 1;
      nextReceiveSeq = 1;
      seq1DoneInEpoch = false;
      seq1DoneAt = null;
      epochSteadyCount = 0;
      epochInFlight = 0;
      renderedInEpoch = 0;
      pipelineWallOrigin = null;
      pacedDispatches = 0;
      lastEpochSwitchAt = performance.now();
      reorderBuffer.clear();
      if (simSessionRef.current.needsReset) {
        epochStartSimT = 0;
      } else if (playoutQueue.length > 0) {
        const lastQueued = extractFrameSimTime(playoutQueue[playoutQueue.length - 1]?.res);
        epochStartSimT = typeof lastQueued === "number" ? lastQueued : (simSessionRef.current.simTime || 0);
      } else {
        epochStartSimT = simSessionRef.current.simTime || 0;
      }
      epochFramesNeeded = Math.max(0, Math.round((targetStopSimT - epochStartSimT) / STEP_DT));
      if (immediate) {
        scheduleDispatch(0);
      }
    };

    const applyOrderedFramesBatch = (batch) => {
      if (!batch || batch.length === 0) return;

      let wfChanged = !simSessionRef.current.wfBuf;
      if (wfChanged) {
        simSessionRef.current.wfBuf = {};
        simSessionRef.current.wfTimeBuf = {};
      }
      let wfBuf = simSessionRef.current.wfBuf;
      let wfTimeBuf = simSessionRef.current.wfTimeBuf;
      let latestSimTime = null;
      let latestRawCompStates = null;
      let latestTel = null;
      let latestMeas = null;
      let latestDiags = [];
      let latestErr = null;

      for (let bIdx = 0; bIdx < batch.length; bIdx++) {
        const { res, wasReset } = batch[bIdx];
        if (!res?.result) continue;
        if (typeof res.sim_time === "number") {
          latestSimTime = res.sim_time;
          simSessionRef.current.simTime = res.sim_time;
        }

        const meta = res.result.metadata || {};
        const diags = Array.isArray(res.result.diagnostics) ? res.result.diagnostics : [];
        if (diags.length > 0) latestDiags = diags;
        const diagErrs = diags
          .filter((d) => d.severity === "error")
          .map((d) => d.message)
          .join(" | ");
        const isDelta = Boolean(res.result.delta_series) && !wasReset;
        if (!isDelta) {
          wfBuf = {};
          wfTimeBuf = {};
          simSessionRef.current.wfBuf = wfBuf;
          simSessionRef.current.wfTimeBuf = wfTimeBuf;
          wfChanged = true;
        }
        if (Array.isArray(res.result.series)) {
          for (const s of res.result.series) {
            if (s?.name && Array.isArray(s.y) && s.y.length > 0) {
              wfChanged = true;
              const curY = wfBuf[s.name] || [];
              curY.push(...s.y);
              if (curY.length > 240) curY.splice(0, curY.length - 240);
              wfBuf[s.name] = curY;
              if (Array.isArray(s.x) && s.x.length === s.y.length) {
                const curX = wfTimeBuf[s.name] || [];
                curX.push(...s.x);
                if (curX.length > 240) curX.splice(0, curX.length - 240);
                wfTimeBuf[s.name] = curX;
              }
            }
          }
        }
        const candCompStates =
          meta.component_states && typeof meta.component_states.components === "object"
            ? meta.component_states.components
            : meta.component_states || {};
        if (Object.keys(candCompStates).length > 0 || latestRawCompStates === null) {
          latestRawCompStates = candCompStates;
        }
        if (meta.mcu_telemetry && Object.keys(meta.mcu_telemetry).length > 0) {
          latestTel = meta.mcu_telemetry;
        }
        if (Array.isArray(res.result.measurements) && res.result.measurements.length > 0) {
          latestMeas = res.result.measurements;
        }
        latestErr = res.result.status !== "VALID" ? diagErrs || res.result.status : null;
      }

      const rawCompStates = latestRawCompStates || {};
      const prevCompStates = simSessionRef.current.lastCompStatesObj || {};
      let anyCompChanged = Object.keys(rawCompStates).length !== Object.keys(prevCompStates).length;
      const nextCompStates = {};
      for (const [cid, st] of Object.entries(rawCompStates)) {
        const prevSt = prevCompStates[cid];
        if (st?.rows && JSON.stringify(prevSt?.rows) !== JSON.stringify(st.rows)) {
          anyCompChanged = true;
          nextCompStates[cid] = st;
          continue;
        }
        if (prevSt && st && typeof st === "object" && typeof prevSt === "object") {
          const stKeys = Object.keys(st);
          const prevKeys = Object.keys(prevSt);
          let same = stKeys.length === prevKeys.length;
          if (same) {
            for (let kIdx = 0; kIdx < stKeys.length; kIdx++) {
              const k = stKeys[kIdx];
              if (st[k] !== prevSt[k]) {
                same = false;
                break;
              }
            }
          }
          if (same) {
            nextCompStates[cid] = prevSt;
          } else {
            nextCompStates[cid] = st;
            anyCompChanged = true;
          }
        } else if (prevSt === st) {
          nextCompStates[cid] = prevSt;
        } else {
          nextCompStates[cid] = st;
          anyCompChanged = true;
        }
      }
      const stableCompStates = anyCompChanged ? nextCompStates : prevCompStates;
      simSessionRef.current.lastCompStatesObj = stableCompStates;

      if (latestSimTime !== null) {
        const dispTime = Number(latestSimTime.toFixed(9));
        setSimTimeDisplay((prev) => (prev === dispTime ? prev : dispTime));
      }

      setSimState((prev) => {
        const sameTel = (!latestTel && Object.keys(prev.mcuTelemetry || {}).length === 0);
        const sameMeas = (!latestMeas && (prev.measurements || []).length === 0);
        const sameDiag = latestDiags.length === 0 && (prev.diagnostics || []).length === 0;
        const sameErr = prev.error === latestErr;
        if (!anyCompChanged && !wfChanged && sameTel && sameMeas && sameDiag && sameErr) {
          return prev;
        }
        return {
          componentStates: stableCompStates,
          mcuTelemetry: latestTel || (sameTel ? prev.mcuTelemetry : {}),
          measurements: latestMeas || (sameMeas ? prev.measurements : []),
          waveforms: wfChanged ? { ...wfBuf } : prev.waveforms,
          waveformTimes: wfChanged ? { ...wfTimeBuf } : prev.waveformTimes,
          diagnostics: sameDiag ? prev.diagnostics : latestDiags,
          error: latestErr,
        };
      });
    };

    const extractFrameSimTime = (payload) => {
      if (typeof payload?.sim_time === "number") return payload.sim_time;
      if (typeof payload?.result?.sim_time === "number") return payload.result.sim_time;
      return null;
    };

    const computePlayoutWaitMs = (item) => {
      const now = performance.now();
      const simT = extractFrameSimTime(item.res);
      if (
        item.wasReset ||
        item.isFirstInEpoch ||
        playoutWallOrigin === null ||
        playoutSimOrigin === null
      ) {
        return 0;
      }
      const curSpeed = clampSimSpeed(simSpeedRef.current);
      if (curSpeed !== lastAppliedSpeed) {
        lastAppliedSpeed = curSpeed;
        playoutWallOrigin = now;
        playoutSimOrigin = prevRenderedSimT !== null ? prevRenderedSimT : (simT !== null ? simT : runStartSimT);
        pipelineWallOrigin = now;
        pacedDispatches = 0;
      }
      const elapsedSimSec =
        simT !== null && simT >= playoutSimOrigin
          ? simT - playoutSimOrigin
          : renderedInEpoch * STEP_DT;
      const targetWall = playoutWallOrigin + (elapsedSimSec * 1000) / curSpeed;
      return Math.max(0, targetWall - now);
    };

    const pumpPlayoutQueue = () => {
      playoutTimer = null;
      if (cancelled || !prerollReleased || playoutQueue.length === 0) return;

      const batch = [];
      let hitTarget = false;
      const MAX_CATCHUP_BATCH = 200;

      while (playoutQueue.length > 0 && batch.length < MAX_CATCHUP_BATCH) {
        if (batch.length > 0 && computePlayoutWaitMs(playoutQueue[0]) > 0) {
          break;
        }
        const item = playoutQueue.shift();
        const simT = extractFrameSimTime(item.res);
        if (
          item.wasReset ||
          item.isFirstInEpoch ||
          playoutWallOrigin === null ||
          playoutSimOrigin === null ||
          (simT !== null && simT < playoutSimOrigin)
        ) {
          playoutWallOrigin = performance.now();
          playoutSimOrigin = simT !== null ? simT : runStartSimT + STEP_DT;
        }

        renderedInEpoch += 1;
        totalRenderedInRun += 1;
        prevRenderedSimT = simT !== null ? simT : (prevRenderedSimT !== null ? prevRenderedSimT + STEP_DT : runStartSimT + STEP_DT);
        batch.push(item);

        const reachedTarget =
          (simT !== null && simT >= targetStopSimT - timeEps) ||
          (allTargetFramesReceived && playoutQueue.length === 0);
        if (reachedTarget) {
          hitTarget = true;
          break;
        }
      }

      if (batch.length > 0) {
        applyOrderedFramesBatch(batch);
        lastRenderWallAt = performance.now();
      }

      if (hitTarget) {
        playoutQueue.length = 0;
        simSessionRef.current.pausedFrames = [];
        simTargetEndTimeRef.current = null;
        setSimPrerollState(null);
        setIsSimRunning(false);
        return;
      }

      if (!cancelled && playoutQueue.length > 0) {
        const rawWait = computePlayoutWaitMs(playoutQueue[0]);
        const paintCooldown = Math.max(0, 16 - (performance.now() - lastRenderWallAt));
        playoutTimer = setTimeout(pumpPlayoutQueue, Math.max(rawWait, paintCooldown));
      }
    };

    const enqueuePlayoutFrame = (reqEpoch, reqSeq, res, wasReset) => {
      if (cancelled || reqEpoch < activeRenderEpoch) return;

      if (reqEpoch > activeRenderEpoch) {
        if (reqSeq !== 1) return;
        activeRenderEpoch = reqEpoch;
        if (wasReset) {
          playoutQueue.length = 0;
          playoutWallOrigin = null;
          playoutSimOrigin = null;
          if (playoutTimer !== null) {
            clearTimeout(playoutTimer);
            playoutTimer = null;
          }
        }
      }

      const frameSimT = extractFrameSimTime(res);
      const lastQueuedT = playoutQueue.length > 0
        ? extractFrameSimTime(playoutQueue[playoutQueue.length - 1]?.res)
        : null;
      if (!wasReset && frameSimT !== null && lastQueuedT !== null && frameSimT <= lastQueuedT + timeEps) {
        return;
      }

      playoutQueue.push({
        res,
        wasReset,
        isFirstInEpoch: reqSeq === 1 && playoutQueue.length === 0 && totalRenderedInRun === 0,
      });
      if (frameSimT !== null && frameSimT >= targetStopSimT - timeEps) {
        allTargetFramesReceived = true;
      }
      const totalProduced = Math.min(totalRunFrames, totalRenderedInRun + playoutQueue.length);
      updatePrerollBudget(totalProduced);

      const hasThroughputSample = totalSteadyCompleted >= 6 || totalProduced >= totalRunFrames;
      if (!prerollReleased && hasThroughputSample && (totalProduced >= requiredPrerollFrames || totalProduced >= totalRunFrames)) {
        prerollReleased = true;
        setSimPrerollState(null);
      }

      if (prerollReleased && playoutTimer === null && playoutQueue.length > 0) {
        const waitMs = computePlayoutWaitMs(playoutQueue[0]);
        const paintCooldown = lastRenderWallAt > 0 ? Math.max(0, 16 - (performance.now() - lastRenderWallAt)) : 0;
        playoutTimer = setTimeout(pumpPlayoutQueue, Math.max(waitMs, paintCooldown));
      }
    };

    const ingestOrderedResponse = (reqEpoch, reqSeq, res, wasReset) => {
      if (cancelled || reqEpoch !== pipeEpoch) return;
      if (reqSeq === nextReceiveSeq) {
        enqueuePlayoutFrame(reqEpoch, reqSeq, res, wasReset);
        nextReceiveSeq += 1;
        while (reorderBuffer.has(nextReceiveSeq)) {
          const buffered = reorderBuffer.get(nextReceiveSeq);
          reorderBuffer.delete(nextReceiveSeq);
          enqueuePlayoutFrame(reqEpoch, nextReceiveSeq, buffered.res, buffered.wasReset);
          nextReceiveSeq += 1;
        }
      } else if (reqSeq > nextReceiveSeq) {
        reorderBuffer.set(reqSeq, { res, wasReset });
      }
    };

    const getNextDispatchDelayMs = () => {
      const frameBudgetMs = (STEP_DT * 1000) / clampSimSpeed(simSpeedRef.current);
      const unrenderedAhead = playoutQueue.length + epochInFlight;
      // Never throttle during pre-roll, buffer fill, or when backend is slower than real time
      if (!prerollReleased || unrenderedAhead < TARGET_BUFFER_FRAMES || sustainedStepMs * 1.03 > frameBudgetMs) {
        pipelineWallOrigin = performance.now();
        pacedDispatches = 0;
        return 0;
      }
      const targetWall = (pipelineWallOrigin || performance.now()) + ((pacedDispatches + 1) * frameBudgetMs);
      return Math.max(0, targetWall - performance.now());
    };

    const runStatefulStep = () => {
      if (cancelled) return;

      if (simSessionRef.current.needsReset) {
        switchPipelineEpoch(false);
      } else if (experimentDirtyRef.current) {
        const sinceLastSwitch = performance.now() - lastEpochSwitchAt;
        if (sinceLastSwitch >= 120) {
          switchPipelineEpoch(false);
        } else if (pendingDirtyFlushTimer === null) {
          pendingDirtyFlushTimer = setTimeout(() => {
            pendingDirtyFlushTimer = null;
            runStatefulStep();
          }, 120 - sinceLastSwitch);
        }
      }

      if (nextSendSeq > 1 && !seq1DoneInEpoch) {
        return;
      }

      if (allTargetFramesReceived || nextSendSeq > epochFramesNeeded) {
        return;
      }
      const targetWindow = getTargetInFlight();
      if (epochInFlight >= targetWindow || totalInFlight >= HARD_MAX_TOTAL_FLIGHT) {
        return;
      }

      const shouldReset = simSessionRef.current.needsReset;
      const sendExperiment = shouldReset || experimentDirtyRef.current || nextSendSeq === 1;
      simSessionRef.current.needsReset = false;
      if (sendExperiment) {
        experimentDirtyRef.current = false;
      }

      const reqEpoch = pipeEpoch;
      const reqSeq = nextSendSeq++;
      if (reqSeq === 1 && !sendExperiment) {
        seq1DoneInEpoch = true;
      }
      const unrenderedBefore = playoutQueue.length + epochInFlight;
      if (reqSeq > 1 && unrenderedBefore >= TARGET_BUFFER_FRAMES) {
        if (pipelineWallOrigin === null) pipelineWallOrigin = performance.now();
        pacedDispatches += 1;
      }
      epochInFlight += 1;
      totalInFlight += 1;
      const sentAt = performance.now();

      // Bound socket wait time so stale idle HTTP/2 tunnel streams abort in seconds instead of 5 minutes
      const reqCtrl = new AbortController();
      const epochSig = epochAbortCtrl.signal;
      const onEpochAbort = () => reqCtrl.abort();
      if (epochSig.aborted) {
        reqCtrl.abort();
      } else {
        epochSig.addEventListener("abort", onEpochAbort, { once: true });
      }
      const timeoutMs = reqSeq === 1 ? 45000 : Math.max(30000, Math.ceil(sustainedStepMs * (MAX_WINDOW + 3) * 3));
      const reqTimeout = setTimeout(() => reqCtrl.abort(), timeoutMs);

      fetch(`${base}/api/sim/step`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        signal: reqCtrl.signal,
        body: JSON.stringify({
          session_id: simSessionRef.current.sessionId,
          experiment: sendExperiment ? experimentRef.current : null,
          dt: STEP_DT,
          reset: shouldReset,
          epoch: reqEpoch,
          seq: reqSeq,
        }),
      })
        .then(async (resp) => {
          clearTimeout(reqTimeout);
          epochSig.removeEventListener("abort", onEpochAbort);
          totalInFlight = Math.max(0, totalInFlight - 1);
          if (cancelled) return;

          if (!resp.ok) {
            if (reqEpoch === pipeEpoch) {
              epochInFlight = Math.max(0, epochInFlight - 1);
              if (resp.status === 530 || resp.status === 502 || resp.status === 503 || resp.status === 504) {
                setTimeout(() => {
                  if (!cancelled && reqEpoch === pipeEpoch) {
                    switchPipelineEpoch(true);
                  }
                }, 400);
                return;
              }
              setSimPrerollState(null);
              setIsSimRunning(false);
              setSimState((prev) => ({ ...prev, error: `Server error (${resp.status})` }));
            }
            return;
          }

          const contentType = resp.headers.get("content-type") || "";
          if (!contentType.includes("application/json")) {
            if (reqEpoch === pipeEpoch) {
              epochInFlight = Math.max(0, epochInFlight - 1);
              setTimeout(() => {
                if (!cancelled && reqEpoch === pipeEpoch) {
                  switchPipelineEpoch(true);
                }
              }, 400);
            }
            return;
          }

          const res = await resp.json();
          if (cancelled) return;
          if (!res || !res.result) {
            if (reqEpoch === pipeEpoch) {
              epochInFlight = Math.max(0, epochInFlight - 1);
            }
            return;
          }

          const doneNow = performance.now();
          if (reqSeq === 1) {
            seq1DoneAt = doneNow;
            epochSteadyCount = 0;
          } else {
            epochSteadyCount += 1;
            totalSteadyCompleted += 1;
            if (seq1DoneAt !== null && epochSteadyCount >= 1) {
              const measured = (doneNow - seq1DoneAt) / epochSteadyCount;
              sustainedStepMs = Math.max(4, Math.min(1500, measured));
            }
            const sampleRtt = Math.max(5, Math.min(3000, doneNow - sentAt));
            ewmaRttMs = ewmaRttMs * 0.75 + sampleRtt * 0.25;
          }

          if (reqEpoch !== pipeEpoch) {
            if (nextTimer === null && epochInFlight < getTargetInFlight() && totalInFlight < HARD_MAX_TOTAL_FLIGHT) {
              scheduleDispatch(0);
            }
            return;
          }

          epochInFlight = Math.max(0, epochInFlight - 1);

          if (res?.stale_epoch) {
            switchPipelineEpoch(true);
            return;
          }
          if (res?.out_of_order || res?.need_experiment) {
            if (res?.need_experiment) experimentDirtyRef.current = true;
            switchPipelineEpoch(true);
            return;
          }
          if (res?.error) {
            setSimPrerollState(null);
            setIsSimRunning(false);
            setSimState((prev) => ({ ...prev, error: res.error }));
            return;
          }
          if (res?.result) {
            if (reqSeq === 1) {
              seq1DoneInEpoch = true;
              pipelineWallOrigin = performance.now();
              pacedDispatches = 0;
            }
            ingestOrderedResponse(reqEpoch, reqSeq, res, shouldReset);
          }

          if (!cancelled && reqEpoch === pipeEpoch && nextTimer === null && epochInFlight < getTargetInFlight() && totalInFlight < HARD_MAX_TOTAL_FLIGHT) {
            scheduleDispatch(getNextDispatchDelayMs());
          }
        })
        .catch((err) => {
          clearTimeout(reqTimeout);
          epochSig.removeEventListener("abort", onEpochAbort);
          totalInFlight = Math.max(0, totalInFlight - 1);
          if (cancelled) return;
          if (reqEpoch === pipeEpoch) {
            epochInFlight = Math.max(0, epochInFlight - 1);
            if (err?.name === "AbortError" || err instanceof SyntaxError || err instanceof TypeError) {
              setTimeout(() => {
                if (!cancelled && reqEpoch === pipeEpoch) {
                  switchPipelineEpoch(true);
                }
              }, 350);
              return;
            }
            setSimState((prev) => ({ ...prev, error: err?.message || "Simulation step failed" }));
          }
        });

      if (!cancelled && seq1DoneInEpoch && epochInFlight < getTargetInFlight() && totalInFlight < HARD_MAX_TOTAL_FLIGHT) {
        scheduleDispatch(getNextDispatchDelayMs());
      }
    };

    // Instant 0ms resume from pre-pause buffered frames when circuit & time were not reset/edited
    const savedPausedFrames = simSessionRef.current.pausedFrames;
    simSessionRef.current.pausedFrames = [];
    const usablePausedFrames = (
      !simSessionRef.current.needsReset &&
      !experimentDirtyRef.current &&
      (simSessionRef.current.pausedStepDt === undefined || Math.abs(simSessionRef.current.pausedStepDt - STEP_DT) <= 1e-12) &&
      Array.isArray(savedPausedFrames)
    )
      ? savedPausedFrames.filter((item) => {
          const t = extractFrameSimTime(item?.res);
          return typeof t !== "number" || t <= targetStopSimT + timeEps;
        })
      : [];

    if (usablePausedFrames.length > 0) {
      usablePausedFrames.forEach((item, idx) => {
        playoutQueue.push({
          res: item.res,
          wasReset: false,
          isFirstInEpoch: idx === 0,
        });
      });
      const lastSavedT = extractFrameSimTime(usablePausedFrames[usablePausedFrames.length - 1]?.res);
      if (typeof lastSavedT === "number") {
        epochStartSimT = lastSavedT;
        epochFramesNeeded = Math.max(0, Math.round((targetStopSimT - epochStartSimT) / STEP_DT));
        if (epochFramesNeeded === 0) {
          allTargetFramesReceived = true;
        }
      }
      seq1DoneInEpoch = true;
      if (playoutQueue.length >= requiredPrerollFrames || playoutQueue.length >= totalRunFrames || allTargetFramesReceived) {
        prerollReleased = true;
        setSimPrerollState(null);
        pumpPlayoutQueue();
      } else {
        updatePrerollBudget(playoutQueue.length);
      }
    } else {
      updatePrerollBudget(0);
    }

    wakeStepRef.current = () => {
      if (nextTimer !== null) {
        clearTimeout(nextTimer);
        nextTimer = null;
      }
      runStatefulStep();
    };

    runStatefulStep();
    return () => {
      cancelled = true;
      wakeStepRef.current = null;
      if (nextTimer !== null) clearTimeout(nextTimer);
      if (playoutTimer !== null) clearTimeout(playoutTimer);
      if (pendingDirtyFlushTimer !== null) clearTimeout(pendingDirtyFlushTimer);
      if (!simSessionRef.current.needsReset && !experimentDirtyRef.current && playoutQueue.length > 0) {
        simSessionRef.current.pausedFrames = playoutQueue.map((item) => ({ res: item.res }));
        simSessionRef.current.pausedStepDt = STEP_DT;
      } else {
        simSessionRef.current.pausedFrames = [];
      }
      playoutQueue.length = 0;
      try { epochAbortCtrl.abort(); } catch (_) {}
    };
  }, [isSimRunning, api, simStepDtSec]);

  const experimentRef = React.useRef(experiment);
  const experimentDirtyRef = React.useRef(true);

  useEffect(() => {
    const apiBase = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");
    const pingTunnel = () => {
      fetch(`${apiBase}/api/health`, { method: "GET", cache: "no-store" }).catch(() => {});
    };
    const onVisible = () => {
      if (document.visibilityState === "visible") pingTunnel();
    };
    const timerId = setInterval(pingTunnel, 25000);
    document.addEventListener("visibilitychange", onVisible);
    window.addEventListener("focus", pingTunnel);
    return () => {
      clearInterval(timerId);
      document.removeEventListener("visibilitychange", onVisible);
      window.removeEventListener("focus", pingTunnel);
    };
  }, []);
  const wakeStepRef = React.useRef(null);
  useEffect(() => {
    const changed = experimentRef.current !== experiment;
    experimentRef.current = experiment;
    if (changed) {
      experimentDirtyRef.current = true;
      if (isSimRunning && wakeStepRef.current) {
        wakeStepRef.current();
      }
    }
  }, [experiment, isSimRunning]);

  const simSessionRef = React.useRef({
    sessionId: `sim_${Math.random().toString(36).slice(2, 10)}`,
    simTime: 0,
    needsReset: false,
  });
  const [simTimeDisplay, setSimTimeDisplay] = React.useState(0);

  const handleResetSimulation = React.useCallback(async () => {
    simSessionRef.current.simTime = 0;
    simSessionRef.current.needsReset = true;
    simTargetEndTimeRef.current = null;
    setSimPrerollState(null);
    setSimTimeDisplay(0);
    setScopeSamples([]);
    setSimState({
      componentStates: {},
      mcuTelemetry: {},
      measurements: [],
      waveforms: {},
      waveformTimes: {},
      diagnostics: [],
      error: null,
    });
    const base = typeof api === "string" ? api : (window.location.port === "5173" ? `http://${window.location.hostname || "127.0.0.1"}:8000` : "");
    try {
      await fetch(`${base}/api/sim/reset`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ session_id: simSessionRef.current.sessionId }),
      });
    } catch {
      // Ignored if backend offline
    }
  }, [api]);

  const buzzerAudioRef = React.useRef(null);
  useEffect(() => {
    const buzzers = components.filter(
      (c) => c.modelId === "audio.buzzer" || c.modelId === "actuator.buzzer"
    );
    let activeCfg = null;
    for (const b of buzzers) {
      const st = simState.componentStates?.[b.id] || {};
      const manualOn = Boolean(b.parameters?.manual_buzz);
      const muted = Boolean(b.parameters?.mute_mcu);
      const simOn = Boolean(isSimRunning && !muted && st.active);
      if (manualOn || simOn) {
        const usePanelFreq = Boolean(b.parameters?.override_freq || manualOn);
        const freq = usePanelFreq
          ? Number(b.parameters?.frequency_hz ?? 2000)
          : Number(st.frequency_hz || b.parameters?.frequency_hz || 1500);
        const vol = Math.min(0.25, Math.max(0.0, Number(b.parameters?.volume ?? 0.05)));
        const timeline = !manualOn && Array.isArray(st.timeline) && st.timeline.length > 1 ? st.timeline : null;
        activeCfg = {
          freq: Math.min(12000, Math.max(50, freq)),
          vol,
          timeline,
        };
        break;
      }
    }

    if (!activeCfg) {
      if (buzzerAudioRef.current) {
        try {
          buzzerAudioRef.current.osc.stop();
          buzzerAudioRef.current.ctx.close();
        } catch {}
        buzzerAudioRef.current = null;
      }
      return;
    }

    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtx) return;

    if (!buzzerAudioRef.current) {
      try {
        const ctx = new AudioCtx();
        const osc = ctx.createOscillator();
        const gain = ctx.createGain();
        osc.type = "square";
        osc.frequency.setValueAtTime(activeCfg.freq, ctx.currentTime);
        gain.gain.setValueAtTime(activeCfg.vol, ctx.currentTime);
        osc.connect(gain);
        gain.connect(ctx.destination);
        osc.start();
        buzzerAudioRef.current = { ctx, osc, gain };
      } catch {}
    }

    const ref = buzzerAudioRef.current;
    if (ref) {
      const { ctx, osc, gain } = ref;
      try {
        if (ctx.state === "suspended") ctx.resume();
        const now = ctx.currentTime;
        osc.frequency.setTargetAtTime(activeCfg.freq, now, 0.015);
        gain.gain.cancelScheduledValues(now);
        if (activeCfg.timeline) {
          const stepDt = 0.65 / activeCfg.timeline.length;
          activeCfg.timeline.forEach((v, idx) => {
            gain.gain.setValueAtTime(v > 0.5 ? activeCfg.vol : 0.0, now + idx * stepDt);
          });
        } else {
          gain.gain.setTargetAtTime(activeCfg.vol, now, 0.015);
        }
      } catch {}
    }
  }, [isSimRunning, components, simState.componentStates]);

  useEffect(() => {
    return () => {
      if (buzzerAudioRef.current) {
        try {
          buzzerAudioRef.current.osc.stop();
          buzzerAudioRef.current.ctx.close();
        } catch {}
        buzzerAudioRef.current = null;
      }
    };
  }, []);

  const computedScopeSamples = useMemo(() => {
    if (!scopeOpen) return EMPTY_SAMPLES;
    const wf = simState.waveforms || {};
    const keys = Object.keys(wf).filter((k) => k !== "time" && Array.isArray(wf[k]) && wf[k].length > 0);
    if (!keys.length) return EMPTY_SAMPLES;
    const chosen = keys.includes(scopeChannel) ? scopeChannel : keys[0];
    return wf[chosen].slice(-140).map((v) => Number(Number(v).toFixed(3)));
  }, [scopeOpen, simState.waveforms, scopeChannel]);

  useEffect(() => {
    const wf = simState.waveforms || {};
    const keys = Object.keys(wf).filter((k) => k !== "time" && Array.isArray(wf[k]) && wf[k].length > 0);
    if (keys.length && !keys.includes(scopeChannel)) {
      setScopeChannel(keys[0]);
    }
  }, [simState.waveforms, scopeChannel]);


  const handleApplyCodeCircuit = useCallback(
    ({ mode, components: nextComps, wires: nextWires, mcuCode }) => {
      setIsSimRunning(false);
      simSessionRef.current.sessionId = `sess_${Date.now()}_${Math.random().toString(36).slice(2, 7)}`;
      simSessionRef.current.simTime = 0;
      simSessionRef.current.needsReset = true;
      setSimTimeDisplay(0);
      setScopeSamples([]);
      setSimState({ componentStates: {}, mcuTelemetry: {}, measurements: [], waveforms: {}, error: null });
      const applyMcuCode = (list) =>
        list.map((c) =>
          (c.modelId || "").startsWith("mcu.") && mcuCode
            ? { ...c, parameters: { ...(c.parameters || {}), firmware: c.parameters?.firmware || mcuCode } }
            : c
        );

      if (mode === "append") {
        setComponents((prev) => applyMcuCode([...prev, ...nextComps]));
        setWires((prev) => [...prev, ...nextWires]);
      } else {
        const baseBoard = INITIAL_COMPONENTS.map((b) => ({ ...b }));
        setComponents(applyMcuCode([...baseBoard, ...nextComps]));
        setSelectedComponentId("UNO");
      setWires(nextWires);
        setSelectedComponentId(null);
        setSelectedWireId(null);
      }
      setActiveView("workbench");
    },
    [handleResetSimulation]
  );

  return (
    <div id="mgix-app-shell">
      <style>{APP_SHELL_CSS}</style>

      <header id="mgix-app-header">
        <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
          <span style={{ fontWeight: 800, letterSpacing: "0.04em", color: "#38bdf8", fontSize: 14 }}>
            MGIXLAB
          </span>

          <div style={{ display: "flex", gap: 6, marginLeft: 6 }}>
            <button
              type="button"
              className={`hdr-btn ${activeView === "workbench" ? "active-tab" : ""}`}
              onClick={() => setActiveView("workbench")}
            >
              🔌 2D Breadboard
            </button>
            <button
              type="button"
              className={`hdr-btn ${activeView === "code2circuit" ? "active-tab" : ""}`}
              onClick={() => setActiveView("code2circuit")}
            >
              ⚡ Code to Circuit
            </button>
          <AuthProjectsBar
            apiBase={typeof api === "string" ? api : (window.location.port === "5173" ? `http://${window.location.hostname || "127.0.0.1"}:8000` : "")}
            getCurrentCircuit={() => ({ components, wires })}
            onLoadCircuit={(circuit) => { if (circuit?.components) setComponents(circuit.components); if (circuit?.wires) setWires(circuit.wires); }}
          />
            <button
              type="button"
              className={`hdr-btn ${activeView === "testbench" ? "active-tab" : ""}`}
              onClick={() => setActiveView("testbench")}
            >
              🤖 Virtual HIL Testbench (5,000)
            </button>
          </div>

          <span
            style={{
              padding: "3px 8px",
              borderRadius: 4,
              backgroundColor: "#1e293b",
              border: "1px solid #334155",
              fontFamily: "monospace",
              color: "#cbd5e1",
            }}
          >
            {Object.keys(connectivityNets).length} nets
          </span>
        </div>

        {activeView === "workbench" && (
          <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
            <span style={{ color: "#94a3b8", marginRight: 4 }}>Wire:</span>
            {WIRE_COLORS.map((c) => (
              <button
                key={c.hex}
                type="button"
                className="wire-dot"
                onClick={() => setActiveWireColor(c.hex)}
                title={c.name}
                style={{
                  backgroundColor: c.hex,
                  border: activeWireColor === c.hex ? "2px solid #ffffff" : "1px solid #334155",
                }}
              />
            ))}
          </div>
        )}

        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          {activeView === "workbench" && (
            <>
<button type="button" className="hdr-btn" onClick={() => setWires([])}>
                Clear Wires
              </button>
              <button
                type="button"
                className={`hdr-btn ${isSimRunning ? "sim-stop" : "sim-start"}`}
                onClick={() => {
                  if (isSimRunning) {
                    setIsSimRunning(false);
                    setSimPrerollState(null);
                  } else {
                    const currentT = simSessionRef.current.needsReset ? 0 : (simSessionRef.current.simTime || 0);
                    const targetT = simTargetEndTimeRef.current;
                    const _eps = Math.min(1e-4, simStepDtSec * 0.25);
                    if (targetT !== null && currentT < targetT - _eps) {
                      simRunDurationSecRef.current = Number((targetT - currentT).toFixed(9));
                      setScopeOpen(true);
                      setIsSimRunning(true);
                    } else {
                      simTargetEndTimeRef.current = null;
                      setSimDurationInput(String(simRunDurationSecRef.current || 15));
                      setSimDurationModalOpen(true);
                    }
                  }
                }}
              >
                {isSimRunning
                  ? "Pause Simulation"
                  : simTargetEndTimeRef.current !== null &&
                    simTimeDisplay > 0 &&
                    simTimeDisplay < simTargetEndTimeRef.current - Math.min(1e-4, simStepDtSec * 0.25)
                  ? `Resume (${formatSimTime(simTimeDisplay, simStepDtSec)} / ${formatSimTime(simTargetEndTimeRef.current, simStepDtSec)})`
                  : simTimeDisplay > 0
                  ? "Continue Simulation"
                  : "Start Simulation"}
              </button>
        <div style={{ display: "inline-flex", alignItems: "center", gap: 4, background: "#0f172a", border: "1px solid #334155", borderRadius: 6, padding: "2px 6px", height: 28, boxSizing: "border-box" }} title="Simulation tick duration (1 µs to 1 s). Lower ticks capture higher frequencies accurately but need more compute time.">
          <span style={{ fontSize: 10.5, color: "#94a3b8", fontWeight: 600 }}>Tick</span>
          <select
            value={SIM_TICK_PRESETS.some((p) => Math.abs(p.value - simStepDtSec) <= 1e-12) ? String(SIM_TICK_PRESETS.find((p) => Math.abs(p.value - simStepDtSec) <= 1e-12).value) : String(simStepDtSec)}
            onChange={(e) => handleChangeSimStepDt(e.target.value)}
            style={{ background: "#020617", color: "#38bdf8", border: "1px solid #1e293b", borderRadius: 4, fontSize: 11, fontWeight: 600, padding: "1px 3px", cursor: "pointer", height: 22 }}
          >
            {SIM_TICK_PRESETS.map((p) => (
              <option key={p.value} value={String(p.value)}>{p.label}</option>
            ))}
            {!SIM_TICK_PRESETS.some((p) => Math.abs(p.value - simStepDtSec) <= 1e-12) && (
              <option value={String(simStepDtSec)}>{formatSimTime(simStepDtSec, simStepDtSec)}</option>
            )}
          </select>
        </div>
        <div style={{ display: "inline-flex", alignItems: "center", gap: 4, background: "#0f172a", border: "1px solid #334155", borderRadius: 6, padding: "2px 6px", height: 28, boxSizing: "border-box" }} title="Playback speed (0.001x slow motion to 2x fast). Live-adjustable during simulation.">
          <span style={{ fontSize: 10.5, color: "#94a3b8", fontWeight: 600 }}>Speed</span>
          <select
            value={SIM_SPEED_PRESETS.some((p) => Math.abs(p - simSpeed) <= 1e-6) ? String(SIM_SPEED_PRESETS.find((p) => Math.abs(p - simSpeed) <= 1e-6)) : "custom"}
            onChange={(e) => { if (e.target.value !== "custom") handleChangeSimSpeed(e.target.value); }}
            style={{ background: "#020617", color: "#a7f3d0", border: "1px solid #1e293b", borderRadius: 4, fontSize: 11, fontWeight: 600, padding: "1px 3px", cursor: "pointer", height: 22 }}
          >
            {SIM_SPEED_PRESETS.map((spd) => (
              <option key={spd} value={String(spd)}>{formatSpeedLabel(spd)}</option>
            ))}
            {!SIM_SPEED_PRESETS.some((p) => Math.abs(p - simSpeed) <= 1e-6) && (
              <option value="custom">{formatSpeedLabel(simSpeed)}</option>
            )}
          </select>
          <input
            type="number"
            min="0.001"
            max="2"
            step="any"
            value={simSpeedInput}
            onChange={(e) => {
              const raw = e.target.value;
              setSimSpeedInput(raw);
              const n = Number(raw);
              if (Number.isFinite(n) && n >= 0.001 && n <= 2) {
                simSpeedRef.current = n;
                setSimSpeed(n);
              }
            }}
            onBlur={() => handleChangeSimSpeed(simSpeedInput)}
            onKeyDown={(e) => { if (e.key === "Enter") handleChangeSimSpeed(simSpeedInput); }}
            aria-label="Custom simulation speed (0.001 to 2)"
            style={{ width: 48, background: "#020617", color: "#e2e8f0", border: "1px solid #1e293b", borderRadius: 4, fontSize: 11, padding: "1px 4px", height: 20, boxSizing: "border-box" }}
          />
          <span style={{ fontSize: 10.5, color: "#64748b" }}>x</span>
        </div>
        <button
          onClick={handleResetSimulation}
          title="Reset simulation clock and capacitor/MCU states to t = 0"
          style={{
            background: "#1e293b",
            color: "#e2e8f0",
            border: "1px solid #334155",
            borderRadius: 6,
            padding: "6px 10px",
            fontSize: 12,
            fontWeight: 600,
            cursor: "pointer",
          }}
        >
          Reset ({formatSimTime(simTimeDisplay, simStepDtSec)})
        </button>
            </>
          )}
        </div>
      </header>

      {activeView === "code2circuit" ? (
        <CodeToCircuitView
          componentModules={COMPONENT_MODULES}
          getComponentSpec={getComponentSpec}
          getDefaultComponentParameters={getDefaultComponentParameters}
          wireColors={WIRE_COLORS}
          onApplyCircuit={handleApplyCodeCircuit}
          onCancel={() => setActiveView("workbench")}
        />
      ) : activeView === "testbench" ? (
        <div style={{ flex: 1, minHeight: 0, overflow: "hidden" }}>
          <VirtualTestbench
            experiment={experiment}
            updateExperiment={handleUpdateExperiment}
            modelMap={modelMap}
            api={api}
            onBackToSchematic={() => setActiveView("workbench")}
          />
        </div>
      ) : (
        <>
          <div style={{ flex: 1, display: "flex", minHeight: 0, overflow: "hidden" }}>
            <LibrarySidebar onAddComponent={handleAddComponent} />

            <Tinkercad2DCanvas
              components={components}
              wires={wires}
              selectedComponentId={selectedComponentId}
              selectedWireId={selectedWireId}
              activeWireColor={activeWireColor}
              onSelectComponent={handleSelectComponent}
              onSelectWire={handleSelectWire}
              onMoveComponent={handleMoveComponent}
              onAddWire={handleAddWire}
              onDropNewComponent={handleAddComponent}
              componentStates={simState.componentStates}
              isSimRunning={isSimRunning}
              onUpdateComponent={handleUpdateComponent}
            />

            <InspectorPanel
              components={components}
              simState={simState}
              isSimRunning={isSimRunning}
              selectedComponent={selectedComponent}
              selectedWire={selectedWire}
              boards={boards}
              connectivityNets={connectivityNets}
              onUpdateComponent={handleUpdateComponent}
              onDeleteComponent={handleDeleteComponent}
              onUpdateWire={handleUpdateWire}
              onDeleteWire={handleDeleteWire}
            />
          </div>

          <OscilloscopeDrawer
            waveforms={scopeOpen ? simState.waveforms : EMPTY_WAVEFORMS}
            waveformTimes={scopeOpen ? simState.waveformTimes : EMPTY_WAVEFORMS}
            selectedChannel={scopeChannel}
            onChangeChannel={setScopeChannel}
            selectedChannel2={scopeChannel2}
            onChangeChannel2={setScopeChannel2}
            isOpen={scopeOpen}
            onToggle={() => setScopeOpen((o) => !o)}
            isRunning={isSimRunning}
            samples={computedScopeSamples}
            timeDivMs={timeDivMs}
            voltsDiv={voltsDiv}
            onChangeTimeDiv={setTimeDivMs}
            onChangeVoltsDiv={setVoltsDiv}
          />
        </>
      )}

      {simDurationModalOpen && (
        <div
          style={{
            position: "fixed",
            inset: 0,
            background: "rgba(2, 6, 23, 0.72)",
            backdropFilter: "blur(3px)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            zIndex: 9999,
          }}
        >
          <div
            style={{
              background: "#0f172a",
              border: "1px solid #334155",
              borderRadius: 12,
              padding: "20px 22px",
              width: 420,
              maxWidth: "92vw",
              color: "#f8fafc",
              boxShadow: "0 20px 45px rgba(0,0,0,0.55)",
            }}
          >
            <div style={{ fontSize: 15, fontWeight: 700, marginBottom: 6 }}>
              Simulation Duration
            </div>
            <div style={{ fontSize: 12.5, color: "#94a3b8", marginBottom: 14, lineHeight: 1.45 }}>
              Configure run duration, tick resolution (1 µs to 1 s), and playback speed (0.001x to 2x). Smaller ticks capture high frequencies accurately but take more compute time.
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 6, marginBottom: 12 }}>
              {[0.0001, 0.001, 0.01, 0.1, 1, 10, 15, 30].map((sec) => (
                <button
                  key={sec}
                  type="button"
                  onClick={() => setSimDurationInput(String(sec))}
                  style={{
                    flex: 1,
                    padding: "6px 0",
                    borderRadius: 6,
                    border: Number(simDurationInput) === sec ? "1px solid #38bdf8" : "1px solid #334155",
                    background: Number(simDurationInput) === sec ? "#0c4a6e" : "#1e293b",
                    color: "#e2e8f0",
                    fontSize: 12,
                    fontWeight: 600,
                    cursor: "pointer",
                  }}
                >
                  {sec < 1e-3 ? `${Math.round(sec * 1e6)}µs` : sec < 1 ? `${sec * 1e3}ms` : `${sec}s`}
                </button>
              ))}
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 16 }}>
              <input
                type="number"
                min="0.000001"
                max="150"
                step="any"
                value={simDurationInput}
                onChange={(e) => setSimDurationInput(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter") {
                    const parsed = Math.max(1e-6, Math.min(150, Number(simDurationInput) || 15));
                    const baseT = simSessionRef.current.needsReset ? 0 : (simSessionRef.current.simTime || 0);
                    simRunDurationSecRef.current = parsed;
                    simTargetEndTimeRef.current = Number((baseT + parsed).toFixed(9));
                    setSimDurationModalOpen(false);
                    setScopeOpen(true);
                    setIsSimRunning(true);
                  }
                }}
                style={{
                  flex: 1,
                  background: "#020617",
                  border: "1px solid #334155",
                  borderRadius: 6,
                  padding: "8px 10px",
                  color: "#f8fafc",
                  fontSize: 13,
                }}
              />
              <span style={{ fontSize: 12, color: "#94a3b8", fontWeight: 600 }}>sec (max 150s)</span>
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 10, marginBottom: 12 }}>
              <label style={{ display: "flex", flexDirection: "column", gap: 4, fontSize: 11.5, color: "#94a3b8" }}>
                <span>Tick Duration <span style={{ color: "#38bdf8" }}>({formatNyquistLabel(simStepDtSec)} max)</span></span>
                <select
                  value={String(SIM_TICK_PRESETS.find((p) => Math.abs(p.value - simStepDtSec) <= 1e-12)?.value ?? simStepDtSec)}
                  onChange={(e) => handleChangeSimStepDt(e.target.value)}
                  style={{ background: "#020617", color: "#e2e8f0", border: "1px solid #334155", borderRadius: 6, padding: "6px 8px", fontSize: 12 }}
                >
                  {SIM_TICK_PRESETS.map((p) => (
                    <option key={p.value} value={String(p.value)}>{p.label}</option>
                  ))}
                </select>
              </label>
              <label style={{ display: "flex", flexDirection: "column", gap: 4, fontSize: 11.5, color: "#94a3b8" }}>
                <span>Speed (0.001x – 2x)</span>
                <div style={{ display: "flex", gap: 4 }}>
                  <input
                    type="number"
                    min="0.001"
                    max="2"
                    step="any"
                    value={simSpeedInput}
                    onChange={(e) => {
                      const raw = e.target.value;
                      setSimSpeedInput(raw);
                      const n = Number(raw);
                      if (Number.isFinite(n) && n >= 0.001 && n <= 2) {
                        simSpeedRef.current = n;
                        setSimSpeed(n);
                      }
                    }}
                    onBlur={() => handleChangeSimSpeed(simSpeedInput)}
                    style={{ width: "100%", background: "#020617", color: "#e2e8f0", border: "1px solid #334155", borderRadius: 6, padding: "6px 8px", fontSize: 12 }}
                  />
                  <select
                    value={SIM_SPEED_PRESETS.some((p) => Math.abs(p - simSpeed) <= 1e-6) ? String(SIM_SPEED_PRESETS.find((p) => Math.abs(p - simSpeed) <= 1e-6)) : ""}
                    onChange={(e) => { if (e.target.value) handleChangeSimSpeed(e.target.value); }}
                    style={{ background: "#020617", color: "#a7f3d0", border: "1px solid #334155", borderRadius: 6, padding: "6px 4px", fontSize: 11.5 }}
                  >
                    <option value="" disabled>...</option>
                    {SIM_SPEED_PRESETS.map((spd) => (
                      <option key={spd} value={String(spd)}>{formatSpeedLabel(spd)}</option>
                    ))}
                  </select>
                </div>
              </label>
            </div>
            {(() => {
              const dVal = Math.max(1e-6, Math.min(150, Number(simDurationInput) || 15));
              const nTicks = Math.max(1, Math.round(dVal / Math.max(1e-6, simStepDtSec)));
              const estMin = (nTicks * 0.05) / 60;
              const isHuge = nTicks > 5000;
              const isMed = nTicks > 500;
              return (
                <div style={{ fontSize: 11.5, marginBottom: 12, padding: "7px 9px", borderRadius: 6, border: isHuge ? "1px solid #7f1d1d" : isMed ? "1px solid #78350f" : "1px solid #1e293b", background: isHuge ? "rgba(127,29,29,0.25)" : isMed ? "rgba(120,53,15,0.22)" : "#020617", color: isHuge ? "#fca5a5" : isMed ? "#fcd34d" : "#94a3b8" }}>
                  <strong>{nTicks.toLocaleString()}</strong> ticks @ {formatSimTime(simStepDtSec, simStepDtSec)} · {formatSpeedLabel(simSpeed)}
                  {isHuge
                    ? ` — very long wait (~${estMin >= 60 ? `${(estMin / 60).toFixed(1)}h` : `${estMin.toFixed(0)}m`}+ est.). Consider shorter duration (e.g. 100µs–1ms).`
                    : isMed
                    ? " — high-resolution run; initial wait and step time will be longer."
                    : ""}
                </div>
              );
            })()}

            <div style={{ display: "flex", justifyContent: "flex-end", gap: 8 }}>
              <button
                type="button"
                onClick={() => setSimDurationModalOpen(false)}
                style={{
                  background: "#1e293b",
                  color: "#cbd5e1",
                  border: "1px solid #334155",
                  borderRadius: 6,
                  padding: "7px 12px",
                  fontSize: 12,
                  fontWeight: 600,
                  cursor: "pointer",
                }}
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={() => {
                  const parsed = Math.max(1e-6, Math.min(150, Number(simDurationInput) || 15));
                  const baseT = simSessionRef.current.needsReset ? 0 : (simSessionRef.current.simTime || 0);
                  simRunDurationSecRef.current = parsed;
                  simTargetEndTimeRef.current = Number((baseT + parsed).toFixed(9));
                  setSimDurationModalOpen(false);
                  setScopeOpen(true);
                  setIsSimRunning(true);
                }}
                style={{
                  background: "#16a34a",
                  color: "#ffffff",
                  border: "none",
                  borderRadius: 6,
                  padding: "7px 14px",
                  fontSize: 12,
                  fontWeight: 700,
                  cursor: "pointer",
                }}
              >
                Start ({Math.max(1e-6, Math.min(150, Number(simDurationInput) || 15))}s)
              </button>
            </div>
          </div>
        </div>
      )}

      {isSimRunning && simPrerollState && (
        <div
          style={{
            position: "fixed",
            inset: 0,
            background: "rgba(2, 6, 23, 0.68)",
            backdropFilter: "blur(2px)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            zIndex: 9998,
          }}
        >
          <div
            style={{
              background: "#0f172a",
              border: "1px solid #334155",
              borderRadius: 12,
              padding: "18px 22px",
              width: 390,
              maxWidth: "92vw",
              color: "#f8fafc",
              boxShadow: "0 20px 45px rgba(0,0,0,0.55)",
            }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
              <span style={{ fontSize: 14, fontWeight: 700, color: "#38bdf8" }}>
                Processing the circuit, please wait...
              </span>
              <span style={{ fontSize: 12, fontWeight: 700, color: "#e2e8f0" }}>
                {Math.min(100, Math.round((simPrerollState.readyFrames / Math.max(1, simPrerollState.requiredFrames)) * 100))}%
              </span>
            </div>
            <div
              style={{
                width: "100%",
                height: 8,
                background: "#1e293b",
                borderRadius: 999,
                overflow: "hidden",
                marginBottom: 10,
              }}
            >
              <div
                style={{
                  width: `${Math.min(100, Math.round((simPrerollState.readyFrames / Math.max(1, simPrerollState.requiredFrames)) * 100))}%`,
                  height: "100%",
                  background: "linear-gradient(90deg, #0ea5e9, #22c55e)",
                  transition: "width 120ms ease-out",
                }}
              />
            </div>
            <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11.5, color: "#94a3b8", marginBottom: 12 }}>
              <span>
                Pre-buffered {(simPrerollState.readyFrames * 0.1).toFixed(1)}s / {(simPrerollState.totalFrames * 0.1).toFixed(1)}s run
              </span>
              <span>
                Est. wait: ~{simPrerollState.estWaitSec}s
              </span>
            </div>
            <div style={{ display: "flex", justifyContent: "flex-end" }}>
              <button
                type="button"
                onClick={() => {
                  setIsSimRunning(false);
                  setSimPrerollState(null);
                }}
                style={{
                  background: "#1e293b",
                  color: "#cbd5e1",
                  border: "1px solid #334155",
                  borderRadius: 6,
                  padding: "5px 10px",
                  fontSize: 11.5,
                  fontWeight: 600,
                  cursor: "pointer",
                }}
              >
                Cancel
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

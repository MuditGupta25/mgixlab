import React from "react";
import { getComponentSpec } from "../index.js";
import {
  getAllComponentWorldPorts,
  findNearestBoardHole,
} from "../../utils/breadboardGeometry.js";
import { WIRE_COLORS } from "../../utils/wireRouting.js";

const DEMO_SKETCH = `#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <Adafruit_NeoPixel.h>

Adafruit_SSD1306 display(128, 64, &Wire, -1);
Adafruit_NeoPixel ring(12, 6, NEO_GRB + NEO_KHZ800);

void setup() {
  Serial.begin(9600);
  pinMode(13, OUTPUT);
  pinMode(9, OUTPUT);
  pinMode(10, OUTPUT);
  pinMode(11, OUTPUT);

  digitalWrite(13, HIGH);
  analogWrite(9, 40);
  analogWrite(10, 220);
  analogWrite(11, 255);

  display.begin(SSD306_SWITCHCAPVCC, 0x3C);
  display.clearDisplay();
  display.println("MGIXLAB LIVE OK");
  display.println("OLED + RGB + RING");
  display.display();

  ring.begin();
  for (int i = 0; i < 12; i++) {
    ring.setPixelColor(i, ring.Color(0, 180, 255));
  }
  ring.show();

  Serial.println("System booted: D13=HIGH, RGB=CYAN, OLED+Ring ON");
}

void loop() {
  delay(100);
}`;

const PICO_MICROPYTHON_SKETCH = `from machine import Pin, I2C
import time, math

led = Pin(25, Pin.OUT)
oled = SSD1306_I2C(128, 64, I2C(0, scl=Pin(5), sda=Pin(4)), addr=0x3C)

bx, by, vx, vy = 24, 26, 5, 3
frame = 0
while True:
    led.value(frame % 2)
    oled.fill(0)
    oled.rect(0, 0, 128, 64, 1)
    oled.line(0, 14, 127, 14, 1)
    oled.text("PICO PYTHON #" + str(frame), 4, 3, 1)
    oled.fillCircle(bx, by, 5, 1)
    oled.drawCircle(bx, by, 9 + (frame % 4), 1)
    for b in range(10):
        bh = 6 + int(10 * abs(math.sin((frame + b) * 0.45)))
        oled.fill_rect(10 + b * 11, 62 - bh, 7, bh, 1)
    oled.show()
    bx += vx
    by += vy
    if bx <= 10 or bx >= 117:
        vx = -vx
    if by <= 22 or by >= 46:
        vy = -vy
    frame += 1
    time.sleep_ms(60)
`;

const ESP32_SKETCH = `#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

Adafruit_SSD1306 display(128, 64, &Wire, -1);
int frame = 0;

void setup() {
  Serial.begin(115200);
  pinMode(2, OUTPUT);
  display.begin(SSD1306_SWITCHCAPVCC, 0x3C);
}

void loop() {
  digitalWrite(2, frame % 2);
  display.clearDisplay();
  display.setCursor(0, 0);
  display.println("ESP32 LIVE #" + String(frame));
  display.display();
  frame++;
  delay(200);
}`;

const LED_COLORS = [
  { id: "red", label: "Red", hex: "#ef4444" },
  { id: "green", label: "Green", hex: "#22c55e" },
  { id: "blue", label: "Blue", hex: "#38bdf8" },
  { id: "yellow", label: "Yellow", hex: "#facc15" },
  { id: "orange", label: "Orange", hex: "#fb923c" },
  { id: "white", label: "White", hex: "#f8fafc" },
];

const KEYPAD_KEYS = [
  ["1", 1, 1], ["2", 1, 2], ["3", 1, 3], ["A", 1, 4],
  ["4", 2, 1], ["5", 2, 2], ["6", 2, 3], ["B", 2, 4],
  ["7", 3, 1], ["8", 3, 2], ["9", 3, 3], ["C", 3, 4],
  ["*", 4, 1], ["0", 4, 2], ["#", 4, 3], ["D", 4, 4],
];

function parseEngineeringValue(raw) {
  const num = parseFloat(raw);
  if (Number.isNaN(num)) return null;
  const low = String(raw).toLowerCase().trim();
  if (low.includes("meg")) return num * 1e6;
  if (low.endsWith("k") || low.includes("kohm") || low.includes("khz")) return num * 1e3;
  if (low.endsWith("m") || low.includes("mohm") || low.includes("mh") || low.includes("mf") || low.includes("ma")) return num * 1e-3;
  if (low.includes("u") || low.includes("µ")) return num * 1e-6;
  if (low.includes("n")) return num * 1e-9;
  if (low.includes("p")) return num * 1e-12;
  return num;
}

function formatEngineering(val, unit = "") {
  if (val === undefined || val === null || Number.isNaN(Number(val))) return "";
  const n = Number(val);
  const abs = Math.abs(n);
  if (abs === 0) return `0${unit}`;
  if (abs >= 1e6) return `${+(n / 1e6).toPrecision(3)}M${unit}`;
  if (abs >= 1e3) return `${+(n / 1e3).toPrecision(3)}k${unit}`;
  if (abs >= 1) return `${+n.toPrecision(4)}${unit}`;
  if (abs >= 1e-3) return `${+(n * 1e3).toPrecision(3)}m${unit}`;
  if (abs >= 1e-6) return `${+(n * 1e6).toPrecision(3)}u${unit}`;
  if (abs >= 1e-9) return `${+(n * 1e9).toPrecision(3)}n${unit}`;
  return `${n}${unit}`;
}

function formatComponentStateSummary(st) {
  if (!st || typeof st !== "object") return "Idle";
  if (st.kind === "relay") return `${st.energized ? "ENERGIZED (COM → NO)" : "IDLE (COM → NC)"}${st.vcc ? ` · Vcc=${st.vcc}V` : ""}`;
  if (st.kind === "led") {
    const dutyPart = st.on && typeof st.duty_cycle_pct === "number" && st.duty_cycle_pct < 99 ? ` · ${st.duty_cycle_pct}% PWM` : "";
    const currPart = typeof st.avg_current_ma === "number" && st.duty_cycle_pct < 99 ? `${st.avg_current_ma}mA avg` : `${st.current_ma ?? 0}mA`;
    return `${st.on ? "ON" : "OFF"}${dutyPart} · Vf=${st.voltage_drop ?? 0}V · ${currPart}`;
  }
  if (st.kind === "rgb_led") return `R:${st.red_pct ?? 0}% G:${st.green_pct ?? 0}% B:${st.blue_pct ?? 0}%`;
  if (st.kind === "neopixel_ring") {
    const px = st.pixels || [];
    const lit = st.lit_count ?? px.filter((p) => (Array.isArray(p) ? p[0] + p[1] + p[2] > 0 : p?.on)).length;
    return `${lit > 0 ? "ACTIVE" : "OFF"} · ${lit}/${px.length || 12} LEDs lit`;
  }
  if (st.kind === "seven_segment") {
    const active = Object.entries(st.segments || {}).filter(([, v]) => v).map(([k]) => k.toUpperCase());
    const dStr = st.digit ? `Digit "${st.digit}" · ` : "";
    return active.length ? `${dStr}Segments: ${active.join("")}` : "OFF (All segments low)";
  }
  if (st.kind === "max7219_matrix") {
    const lit = Array.isArray(st.rows)
      ? st.rows.reduce((acc, b) => acc + (Number(b) & 0xff).toString(2).split("1").length - 1, 0)
      : 0;
    return st.powered ? (st.on ? `Powered (Active) · ${lit}/64 LEDs` : "Powered (Standby)") : "Unpowered";
  }
  if (st.kind === "tm1637") {
    const SEG_DEC = { 63: "0", 6: "1", 91: "2", 79: "3", 102: "4", 109: "5", 125: "6", 7: "7", 127: "8", 111: "9", 119: "A", 124: "b", 57: "C", 94: "d", 121: "E", 113: "F", 64: "-", 0: " " };
    const rawSegs = (Array.isArray(st.segments) ? st.segments : [0, 0, 0, 0]).slice(0, 4);
    const dotsArr = Array.isArray(st.dots) ? st.dots : [false, false, false, false];
    const digs = rawSegs.map((b, i) => {
      const ch = SEG_DEC[Number(b) & 0x7f] ?? "?";
      const hasDot = Boolean(Number(b) & 0x80) || Boolean(dotsArr[i]);
      return hasDot ? `${ch}.` : ch;
    });
    const sep = st.colon ? ":" : "";
    const txt = `${digs[0]}${digs[1]}${sep}${digs[2]}${digs[3]}`;
    return `${st.on === false ? "OFF" : txt} · Brightness ${st.brightness ?? 7}/7`;
  }
  if (st.kind === "oled_display" || st.kind === "lcd_character") {
    const lines = (st.lines || []).filter(Boolean);
    return lines.length ? lines.join(" | ") : st.powered || st.backlight ? "Powered (Ready)" : "Unpowered";
  }
  if (st.kind === "dc_motor" || st.kind === "stepper_motor") return `${st.rpm ?? 0} RPM · ${st.current_ma ?? 0}mA · ${st.direction || ""}`;
  if (st.kind === "servo") return `${st.angle ?? 90}° (${st.pulse_us ?? 1500}µs)`;
  if (st.kind === "voltmeter") return `${st.voltage ?? 0} V`;
  if (st.kind === "ammeter") return `${st.current_ma ?? 0} mA`;
  if (st.kind === "buzzer") return st.active ? `BUZZING (${st.frequency_hz ?? 0}Hz${st.rms_voltage ? ` · ${st.rms_voltage}Vrms` : ""})` : "Silent";
  if (st.kind === "switch") return st.pressed || st.closed ? "CLOSED (ON)" : "OPEN (OFF)";
  if (st.kind === "regulator") return `Vin=${st.vin ?? 0}V → Vout=${st.vout ?? 0}V`;
  if (st.kind === "timer_ic") return `Out=${st.out_v ?? 0}V · ${st.frequency_hz ?? 0}Hz`;
  if (st.kind === "driver_ic") return `Vmot=${st.motor_v ?? 0}V · Out1=${st.out1_v ?? 0}V · Out2=${st.out2_v ?? 0}V`;
  if (typeof st.voltage === "number") return `${st.voltage} V`;
  return st.kind || "Active";
}

function EditableNumberInput({ value, onCommit, min, max, step = "any", style }) {
  const [draft, setDraft] = React.useState(value === undefined || value === null ? "" : String(value));
  const [focused, setFocused] = React.useState(false);

  React.useEffect(() => {
    if (!focused) {
      setDraft(value === undefined || value === null ? "" : String(value));
    }
  }, [value, focused]);

  return (
    <input
      type="text"
      inputMode="decimal"
      className="insp-input"
      style={style}
      value={draft}
      onFocus={() => setFocused(true)}
      onChange={(e) => {
        const raw = e.target.value;
        setDraft(raw);
        if (raw.trim() === "" || raw === "-" || raw === "." || raw === "-.") return;
        const num = Number(raw);
        if (!Number.isNaN(num) && Number.isFinite(num)) {
          let clamped = num;
          if (typeof min === "number") clamped = Math.max(min, clamped);
          if (typeof max === "number") clamped = Math.min(max, clamped);
          onCommit(clamped, raw);
        }
      }}
      onBlur={() => {
        setFocused(false);
        const num = Number(draft);
        if (draft.trim() === "" || Number.isNaN(num) || !Number.isFinite(num)) {
          setDraft(value === undefined || value === null ? "" : String(value));
        } else {
          let clamped = num;
          if (typeof min === "number") clamped = Math.max(min, clamped);
          if (typeof max === "number") clamped = Math.min(max, clamped);
          onCommit(clamped, String(clamped));
          setDraft(String(clamped));
        }
      }}
    />
  );
}

const INSPECTOR_PANEL_CSS = `
        #mgix-inspector-panel {
          width: 310px;
          min-width: 310px;
          max-width: 310px;
          height: 100%;
          background: #0f172a;
          border-left: 1px solid #1e293b;
          padding: 12px;
          display: flex;
          flex-direction: column;
          gap: 10px;
          overflow-y: auto;
          box-sizing: border-box;
          font-size: 12px;
          color: #e2e8f0;
        }
        #mgix-inspector-panel * {
          box-sizing: border-box;
        }
        #mgix-inspector-panel .insp-btn {
          display: inline-flex;
          align-items: center;
          justify-content: center;
          height: 28px;
          padding: 0 10px;
          border-radius: 6px;
          font-size: 11px;
          font-weight: 600;
          cursor: pointer;
          border: 1px solid #334155;
          background: #1e293b;
          color: #f8fafc;
        }
        #mgix-inspector-panel .insp-btn:hover {
          border-color: #38bdf8;
        }
        #mgix-inspector-panel .insp-btn.accent {
          background: #0284c7;
          border-color: #38bdf8;
          color: #ffffff;
        }
        #mgix-inspector-panel .insp-btn.danger {
          background: #7f1d1d;
          border-color: #991b1b;
          color: #fecaca;
          height: 26px;
          padding: 0 8px;
        }
        #mgix-inspector-panel .insp-input {
          width: 100%;
          height: 28px;
          padding: 0 8px;
          background: #020617;
          border: 1px solid #334155;
          border-radius: 5px;
          color: #f8fafc;
          font-size: 12px;
          outline: none;
        }
        #mgix-inspector-panel .insp-textarea {
          width: 100%;
          min-height: 150px;
          padding: 8px;
          background: #020617;
          border: 1px solid #334155;
          border-radius: 6px;
          color: #a5f3fc;
          font-family: monospace;
          font-size: 11px;
          line-height: 1.4;
          resize: vertical;
          outline: none;
        }
        #mgix-inspector-panel .card-box {
          padding: 9px;
          border-radius: 6px;
          background: #020617;
          border: 1px solid #1e293b;
        }
      `;

const InspectorPanel = React.memo(function InspectorPanel({
  components = [],
  selectedComponent,
  selectedWire,
  boards = [],
  connectivityNets = {},
  simState = {},
  isSimRunning = false,
  onUpdateComponent,
  onDeleteComponent,
  onUpdateWire,
  onDeleteWire,
}) {
  const netCount = Object.keys(connectivityNets).length;
  const spec = selectedComponent
    ? getComponentSpec(selectedComponent.modelId || selectedComponent.type)
    : null;
  const worldPorts = selectedComponent
    ? getAllComponentWorldPorts(selectedComponent, spec)
    : [];

  const modelId = selectedComponent?.modelId || "";
  const params = selectedComponent?.parameters || {};
  const initState = selectedComponent?.initialState || {};

  const isBoard =
    modelId === "physical.breadboard_830" ||
    modelId === "physical.perfboard" ||
    modelId === "breadboard.perfboard";
  const isGround = modelId === "reference.electrical_ground";
  const isMcu =
    modelId.startsWith("mcu.") || typeof params.firmware === "string";

  const circuitHasMcu =
    isMcu ||
    components.some(
      (c) =>
        (c.modelId || "").startsWith("mcu.") ||
        typeof c.parameters?.firmware === "string"
    );

  const compStates = simState?.componentStates || {};
  const mcuTelemetry = simState?.mcuTelemetry || {};
  const simError = simState?.error || null;

  const compLabelById = React.useMemo(() => {
    const map = {};
    for (const c of components) {
      map[c.id] = c.designator || getComponentSpec(c.modelId)?.label || c.id;
    }
    return map;
  }, [components]);

  const pinConnectionsMap = React.useMemo(() => {
    const map = {};
    if (!selectedComponent) return map;
    for (const nodes of Object.values(connectivityNets)) {
      const myPrefix = `pin:${selectedComponent.id}:`;
      const myPins = nodes.filter((n) => n.startsWith(myPrefix));
      if (!myPins.length) continue;
      const peers = nodes
        .filter((n) => n.startsWith("pin:") && !n.startsWith(myPrefix))
        .map((n) => {
          const [, cid, pid] = n.split(":");
          return `${compLabelById[cid] || cid}.${pid.toUpperCase()}`;
        });
      for (const mp of myPins) {
        const pid = mp.slice(myPrefix.length);
        map[pid] = peers;
      }
    }
    return map;
  }, [selectedComponent, connectivityNets, compLabelById]);

  const serialLines = Object.entries(mcuTelemetry).flatMap(([mcuId, tel]) =>
    (tel?.serial_lines || []).map((ln, idx) => ({
      key: `${mcuId}_${idx}`,
      mcuId,
      text: typeof ln === "string" ? ln : ln?.text ?? "",
    }))
  );

  const diagnostics = [
    ...(simState?.diagnostics || [])
      .filter((d) => d && (d.severity === "error" || d.severity === "warning"))
      .map((d) => d.message || d.code),
    ...Object.entries(mcuTelemetry).flatMap(([mcuId, tel]) => [
      ...(Array.from(new Set(tel?.diagnostics || []))).map((d) => `${mcuId}: ${d}`),
      ...(tel?.electrical_alerts || []).map((a) => `${mcuId}: ${a.message || a.code}`),
    ]),
  ];

  const selectedLiveState = selectedComponent ? compStates[selectedComponent.id] : null;

  const setParam = (patchParams, extraCompPatch = {}) => {
    if (!selectedComponent) return;
    onUpdateComponent(selectedComponent.id, {
      ...extraCompPatch,
      parameters: { ...params, ...patchParams },
    });
  };

  const renderComponentSpecificControls = () => {
    const _selId =
      (typeof selectedComponent !== "undefined" && selectedComponent?.id) ||
      (typeof component !== "undefined" && component?.id) ||
      (typeof comp !== "undefined" && comp?.id) ||
      (typeof item !== "undefined" && item?.id) ||
      null;
    const _stateMap =
      (typeof simState !== "undefined" && simState) ||
      (typeof simulationState !== "undefined" && simulationState) ||
      (typeof visualStates !== "undefined" && visualStates) ||
      (typeof componentVisualStates !== "undefined" && componentVisualStates) ||
      (typeof componentStates !== "undefined" && componentStates) ||
      {};
    const liveState = selectedLiveState || (_selId && (_stateMap?.componentStates?.[_selId] || _stateMap?.[_selId])) || {};

    if (!selectedComponent || isBoard) return null;

    if (isGround) {
      return (
        <div className="card-box" style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <span style={{ color: "#94a3b8", fontSize: 11 }}>Reference Potential</span>
          <span style={{ fontFamily: "monospace", fontWeight: 700, color: "#10b981" }}>0.00 V (GND)</span>
        </div>
      );
    }

    // 1. Single LED
    if (modelId === "semiconductor.led") {
      const curColor = (params.color || "red").toLowerCase();
      return (
        <div>
          <label style={{ display: "block", color: "#94a3b8", marginBottom: 5 }}>LED Color</label>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 6 }}>
            {LED_COLORS.map((c) => (
              <button
                key={c.id}
                type="button"
                onClick={() => setParam({ color: c.id })}
                className="insp-btn"
                style={{
                  justifyContent: "flex-start",
                  gap: 6,
                  borderColor: curColor === c.id ? "#38bdf8" : "#334155",
                  background: curColor === c.id ? "#0f2942" : "#1e293b",
                }}
              >
                <span style={{ width: 9, height: 9, borderRadius: "50%", background: c.hex, flexShrink: 0 }} />
                <span>{c.label}</span>
              </button>
            ))}
          </div>
        </div>
      );
    }

    // 2. RGB LED
    if (modelId === "display.rgb_led") {
      return (
        <div>
          <label style={{ display: "block", color: "#94a3b8", marginBottom: 4 }}>Max Channel Current (mA)</label>
          <EditableNumberInput
            value={params.max_current_ma ?? 20}
            min={1}
            max={100}
            onCommit={(v) => setParam({ max_current_ma: v })}
          />
        </div>
      );
    }

    // 3. NeoPixel Ring
    if (modelId === "display.neopixel_ring_12") {
      return (
        <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
          <div>
            <div style={{ display: "flex", justifyContent: "space-between", color: "#94a3b8", marginBottom: 2 }}>
              <span>Default Brightness</span>
              <span style={{ fontFamily: "monospace", color: "#f8fafc" }}>{params.brightness ?? 80}%</span>
            </div>
            <input
              type="range"
              min={0}
              max={100}
              value={params.brightness ?? 80}
              onChange={(e) => setParam({ brightness: Number(e.target.value) })}
              style={{ width: "100%" }}
            />
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 6 }}>
            {[
              ["R", "red", 0],
              ["G", "green", 180],
              ["B", "blue", 255],
            ].map(([lbl, key, defVal]) => (
              <div key={key}>
                <label style={{ display: "block", color: "#94a3b8", fontSize: 10, marginBottom: 2 }}>{lbl} (0-255)</label>
                <input
                  type="number"
                  min={0}
                  max={255}
                  className="insp-input"
                  value={params[key] ?? defVal}
                  onChange={(e) => setParam({ [key]: Math.max(0, Math.min(255, Number(e.target.value) || 0)) })}
                />
              </div>
            ))}
          </div>
        </div>
      );
    }

    // 4. OLED & LCD Displays
    if (modelId === "display.oled_ssd1306") {
      return (
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
          <div>
            <label style={{ display: "block", color: "#94a3b8", marginBottom: 4 }}>I2C Address</label>
            <select
              className="insp-input"
              value={params.i2c_address ?? 60}
              onChange={(e) => setParam({ i2c_address: Number(e.target.value) })}
            >
              <option value={60}>0x3C (60)</option>
              <option value={61}>0x3D (61)</option>
            </select>
          </div>
          <div>
            <label style={{ display: "block", color: "#94a3b8", marginBottom: 4 }}>Brightness (%)</label>
            <EditableNumberInput
              min={0}
              max={100}
              value={params.brightness ?? 100}
              onCommit={(v) => setParam({ brightness: v })}
            />
          </div>
        </div>
      );
    }

    // 5. Potentiometer
    if (modelId === "passive.potentiometer") {
      const posPct = Math.round(Number(params.position ?? 0.5) * 100);
      return (
        <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
          <div>
            <label style={{ display: "block", color: "#94a3b8", marginBottom: 4 }}>Total Resistance (Ω)</label>
            <input
              type="text"
              className="insp-input"
              value={selectedComponent.value !== undefined ? selectedComponent.value : formatEngineering(params.resistance ?? 10000)}
              onChange={(e) => {
                const parsed = parseEngineeringValue(e.target.value);
                setParam(parsed && parsed > 0 ? { resistance: parsed } : {}, { value: e.target.value });
              }}
              placeholder="10k, 50k, 100k..."
            />
          </div>
          <div className="card-box">
            <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 4 }}>
              <span style={{ color: "#94a3b8" }}>Wiper Position</span>
              <span style={{ fontFamily: "monospace", color: "#38bdf8", fontWeight: 700 }}>{posPct}%</span>
            </div>
            <input
              type="range"
              min={0}
              max={100}
              value={posPct}
              onChange={(e) => setParam({ position: Number(e.target.value) / 100 })}
              style={{ width: "100%" }}
            />
          </div>
        </div>
      );
    }

    // 6. Resistors
    if (modelId === "passive.resistor") {
      return (
        <div>
          <label style={{ display: "block", color: "#94a3b8", marginBottom: 4 }}>Resistance (Ω)</label>
          <input
            type="text"
            className="insp-input"
            value={selectedComponent.value !== undefined ? selectedComponent.value : formatEngineering(params.resistance ?? 1000)}
            onChange={(e) => {
              const parsed = parseEngineeringValue(e.target.value);
              setParam(parsed && parsed > 0 ? { resistance: parsed } : {}, { value: e.target.value });
            }}
            placeholder="220, 1k, 4.7k, 10k..."
          />
        </div>
      );
    }

    // 7. Capacitors
    if (modelId.includes("capacitor")) {
      const defCap = modelId === "passive.electrolytic_capacitor" ? 1e-5 : 1e-7;
      return (
        <div>
          <label style={{ display: "block", color: "#94a3b8", marginBottom: 4 }}>Capacitance (F)</label>
          <input
            type="text"
            className="insp-input"
            value={selectedComponent.value !== undefined ? selectedComponent.value : formatEngineering(params.capacitance ?? defCap, "F")}
            onChange={(e) => {
              const parsed = parseEngineeringValue(e.target.value);
              setParam(parsed && parsed > 0 ? { capacitance: parsed } : {}, { value: e.target.value });
            }}
            placeholder="100nF, 10uF, 100uF..."
          />
        </div>
      );
    }

    // 8. Inductors
    if (modelId === "passive.inductor") {
      return (
        <div>
          <label style={{ display: "block", color: "#94a3b8", marginBottom: 4 }}>Inductance (H)</label>
          <input
            type="text"
            className="insp-input"
            value={selectedComponent.value !== undefined ? selectedComponent.value : formatEngineering(params.inductance ?? 0.01, "H")}
            onChange={(e) => {
              const parsed = parseEngineeringValue(e.target.value);
              setParam(parsed && parsed > 0 ? { inductance: parsed } : {}, { value: e.target.value });
            }}
            placeholder="10mH, 100uH, 1H..."
          />
        </div>
      );
    }

    // 9. Power & Signal Sources
    if (
      modelId === "source.dc_supply" ||
      modelId === "source.voltage_ideal" ||
      modelId === "source.battery_9v" ||
      modelId === "source.dc_battery_9v"
    ) {
      const defV = modelId.includes("9v") ? 9.0 : 5.0;
      return (
        <div>
          <label style={{ display: "block", color: "#94a3b8", marginBottom: 4 }}>Output Voltage (V)</label>
          <EditableNumberInput
            value={params.voltage ?? defV}
            onCommit={(v, raw) => setParam({ voltage: v }, { value: `${raw}V` })}
          />
        </div>
      );
    }

    if (modelId === "source.current_ideal") {
      return (
        <div>
          <label style={{ display: "block", color: "#94a3b8", marginBottom: 4 }}>Current (A)</label>
          <input
            type="text"
            className="insp-input"
            value={selectedComponent.value !== undefined ? selectedComponent.value : formatEngineering(params.current ?? 0.02, "A")}
            onChange={(e) => {
              const parsed = parseEngineeringValue(e.target.value);
              setParam(parsed !== null ? { current: parsed } : {}, { value: e.target.value });
            }}
            placeholder="20mA, 0.5A, 1A..."
          />
        </div>
      );
    }

    if (modelId === "source.clock") {
      return (
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
          <div>
            <label style={{ display: "block", color: "#94a3b8", marginBottom: 4 }}>Frequency (Hz)</label>
            <EditableNumberInput
              min={1}
              value={params.frequency ?? 1000}
              onCommit={(v) => setParam({ frequency: v })}
            />
          </div>
          <div>
            <label style={{ display: "block", color: "#94a3b8", marginBottom: 4 }}>Duty Cycle (%)</label>
            <EditableNumberInput
              min={1}
              max={99}
              value={Math.round(Number(params.duty_cycle ?? 0.5) * 100)}
              onCommit={(v) => setParam({ duty_cycle: v / 100 })}
            />
          </div>
        </div>
      );
    }

    if (modelId === "source.solar_panel") {
      const irr = Number(params.irradiance_wm2 ?? 800);
      return (
        <div className="card-box">
          <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 4 }}>
            <span style={{ color: "#94a3b8" }}>Solar Irradiance</span>
            <span style={{ fontFamily: "monospace", color: "#facc15", fontWeight: 700 }}>{irr} W/m²</span>
          </div>
          <input
            type="range"
            min={0}
            max={1200}
            step={25}
            value={irr}
            onChange={(e) => setParam({ irradiance_wm2: Number(e.target.value) })}
            style={{ width: "100%" }}
          />
        </div>
      );
    }

    // 10. Switches, Buttons, Keypad, Encoder
    if (modelId === "switch.push_button_no" || modelId === "switch.pushbutton") {
      const isPressed = Boolean(initState.pressed ?? params.pressed);
      return (
        <button
          type="button"
          className={`insp-btn ${isPressed ? "accent" : ""}`}
          style={{ width: "100%", height: 32 }}
          onClick={() =>
            onUpdateComponent(selectedComponent.id, {
              parameters: { ...params, pressed: modelId === "switch.push_button_no" ? (isPressed ? 0 : 1) : !isPressed },
              initialState: { ...initState, pressed: !isPressed },
            })
          }
        >
          {isPressed ? "Button State: PRESSED (Closed)" : "Button State: RELEASED (Open) — Click to Press"}
        </button>
      );
    }

    if (modelId === "switch.spst") {
      const isClosed = Boolean(initState.closed ?? params.closed);
      return (
        <button
          type="button"
          className={`insp-btn ${isClosed ? "accent" : ""}`}
          style={{ width: "100%", height: 32 }}
          onClick={() =>
            onUpdateComponent(selectedComponent.id, {
              parameters: { ...params, closed: isClosed ? 0 : 1 },
              initialState: { ...initState, closed: !isClosed },
            })
          }
        >
          {isClosed ? "Switch State: CLOSED (ON)" : "Switch State: OPEN (OFF) — Click to Close"}
        </button>
      );
    }

    if (modelId === "switch.slide" || modelId === "switch.spdt") {
      const pos = Number(params.position ?? 0);
      return (
        <div>
          <label style={{ display: "block", color: "#94a3b8", marginBottom: 4 }}>Switch Throw Position</label>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 6 }}>
            <button
              type="button"
              className={`insp-btn ${pos === 0 ? "accent" : ""}`}
              onClick={() => setParam({ position: 0 })}
            >
              Position A (COM ↔ A)
            </button>
            <button
              type="button"
              className={`insp-btn ${pos === 1 ? "accent" : ""}`}
              onClick={() => setParam({ position: 1 })}
            >
              Position B (COM ↔ B)
            </button>
          </div>
        </div>
      );
    }

    if (modelId === "switch.dip_4") {
      return (
        <div>
          <label style={{ display: "block", color: "#94a3b8", marginBottom: 4 }}>DIP Switch Channels</label>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 6 }}>
            {["sw1", "sw2", "sw3", "sw4"].map((k, idx) => {
              const on = Boolean(params[k]);
              return (
                <button
                  key={k}
                  type="button"
                  className={`insp-btn ${on ? "accent" : ""}`}
                  onClick={() => setParam({ [k]: on ? 0 : 1 })}
                >
                  SW{idx + 1}: {on ? "ON" : "OFF"}
                </button>
              );
            })}
          </div>
        </div>
      );
    }

    if (modelId === "switch.keypad_4x4") {
      const rAct = Number(params.active_row ?? 0);
      const cAct = Number(params.active_col ?? 0);
      return (
        <div>
          <div style={{ display: "flex", justifyContent: "space-between", color: "#94a3b8", marginBottom: 4 }}>
            <span>4×4 Keypad Matrix</span>
            <button
              type="button"
              className="insp-btn"
              style={{ height: 20, fontSize: 10, padding: "0 6px" }}
              onClick={() => setParam({ active_row: 0, active_col: 0 })}
            >
              Release All
            </button>
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 4 }}>
            {KEYPAD_KEYS.map(([lbl, r, c]) => {
              const active = rAct === r && cAct === c;
              return (
                <button
                  key={lbl}
                  type="button"
                  className={`insp-btn ${active ? "accent" : ""}`}
                  onClick={() => setParam({ active_row: active ? 0 : r, active_col: active ? 0 : c })}
                >
                  {lbl}
                </button>
              );
            })}
          </div>
        </div>
      );
    }

    if (modelId === "switch.rotary_encoder") {
      const step = Number(params.step_position ?? 0);
      const btn = Boolean(params.button_pressed);
      return (
        <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
            <span style={{ color: "#94a3b8" }}>Encoder Step: <b style={{ color: "#f8fafc" }}>{step}</b></span>
            <div style={{ display: "flex", gap: 4 }}>
              <button type="button" className="insp-btn" onClick={() => setParam({ step_position: step - 1 })}>-1 CCW</button>
              <button type="button" className="insp-btn" onClick={() => setParam({ step_position: step + 1 })}>+1 CW</button>
            </div>
          </div>
          <button
            type="button"
            className={`insp-btn ${btn ? "accent" : ""}`}
            onClick={() => setParam({ button_pressed: btn ? 0 : 1 })}
          >
            {btn ? "Shaft Pushbutton: PRESSED" : "Shaft Pushbutton: RELEASED"}
          </button>
        </div>
      );
    }

    // 11. Sensors (Interactive Environment Sliders)
    if (modelId === "sensor.ultrasonic_hcsr04" || modelId === "sensor.distance") {
      const dist = Number(params.distance_cm ?? 25);
      return (
        <div className="card-box">
          <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 4 }}>
            <span style={{ color: "#94a3b8" }}>Target Distance</span>
            <span style={{ fontFamily: "monospace", color: "#38bdf8", fontWeight: 700 }}>{dist} cm</span>
          </div>
          <input
            type="range"
            min={2}
            max={400}
            value={dist}
            onChange={(e) => setParam({ distance_cm: Number(e.target.value) })}
            style={{ width: "100%" }}
          />
        </div>
      );
    }

    if (modelId === "sensor.ldr" || modelId === "sensor.photoresistor" || modelId === "sensor.light") {
      const lux = Number(params.illumination ?? params.lux ?? 500);
      return (
        <div className="card-box">
          <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 4 }}>
            <span style={{ color: "#94a3b8" }}>Ambient Light</span>
            <span style={{ fontFamily: "monospace", color: "#facc15", fontWeight: 700 }}>{lux} lux</span>
          </div>
          <input
            type="range"
            min={1}
            max={1000}
            value={lux}
            onChange={(e) => {
              const v = Number(e.target.value);
              setParam({ illumination: v, lux: v });
            }}
            style={{ width: "100%" }}
          />
        </div>
      );
    }

    if (modelId === "sensor.ntc_thermistor" || modelId === "sensor.thermistor" || modelId === "sensor.temperature") {
      const temp = Number(params.temperature ?? params.temperature_c ?? 25);
      return (
        <div className="card-box">
          <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 4 }}>
            <span style={{ color: "#94a3b8" }}>Temperature</span>
            <span style={{ fontFamily: "monospace", color: "#fb923c", fontWeight: 700 }}>{temp} °C</span>
          </div>
          <input
            type="range"
            min={-20}
            max={120}
            value={temp}
            onChange={(e) => {
              const v = Number(e.target.value);
              setParam({ temperature: v, temperature_c: v });
            }}
            style={{ width: "100%" }}
          />
        </div>
      );
    }

    if (modelId === "sensor.dht22") {
      const temp = Number(params.temperature_c ?? 24.5);
      const hum = Number(params.humidity_pct ?? 55);
      return (
        <div className="card-box" style={{ display: "flex", flexDirection: "column", gap: 6 }}>
          <div>
            <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 2 }}>
              <span style={{ color: "#94a3b8" }}>Temperature</span>
              <span style={{ fontFamily: "monospace", color: "#fb923c" }}>{temp} °C</span>
            </div>
            <input type="range" min={-20} max={80} step={0.5} value={temp} onChange={(e) => setParam({ temperature_c: Number(e.target.value) })} style={{ width: "100%" }} />
          </div>
          <div>
            <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 2 }}>
              <span style={{ color: "#94a3b8" }}>Humidity</span>
              <span style={{ fontFamily: "monospace", color: "#38bdf8" }}>{hum}%</span>
            </div>
            <input type="range" min={0} max={100} value={hum} onChange={(e) => setParam({ humidity_pct: Number(e.target.value) })} style={{ width: "100%" }} />
          </div>
        </div>
      );
    }

    if (modelId === "sensor.pir_hcsr501") {
      const motion = Boolean(params.motion_detected ?? 1);
      return (
        <button
          type="button"
          className={`insp-btn ${motion ? "accent" : ""}`}
          style={{ width: "100%" }}
          onClick={() => setParam({ motion_detected: motion ? 0 : 1 })}
        >
          {motion ? "PIR Status: MOTION DETECTED (HIGH)" : "PIR Status: NO MOTION (LOW)"}
        </button>
      );
    }

    if (modelId === "sensor.soil_moisture") {
      const pct = Math.round(Number(params.moisture ?? 0.4) * 100);
      return (
        <div className="card-box">
          <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 4 }}>
            <span style={{ color: "#94a3b8" }}>Soil Moisture</span>
            <span style={{ fontFamily: "monospace", color: "#38bdf8" }}>{pct}%</span>
          </div>
          <input type="range" min={0} max={100} value={pct} onChange={(e) => setParam({ moisture: Number(e.target.value) / 100 })} style={{ width: "100%" }} />
        </div>
      );
    }

    if (modelId === "sensor.gas_mq2") {
      const ppm = Number(params.ppm ?? 100);
      return (
        <div className="card-box">
          <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 4 }}>
            <span style={{ color: "#94a3b8" }}>Gas Level</span>
            <span style={{ fontFamily: "monospace", color: "#facc15" }}>{ppm} ppm</span>
          </div>
          <input type="range" min={0} max={1000} step={10} value={ppm} onChange={(e) => setParam({ ppm: Number(e.target.value) })} style={{ width: "100%" }} />
        </div>
      );
    }

    if (modelId === "sensor.flex") {
      const ang = Number(params.bend_angle ?? 0);
      return (
        <div className="card-box">
          <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 4 }}>
            <span style={{ color: "#94a3b8" }}>Bend Angle</span>
            <span style={{ fontFamily: "monospace", color: "#38bdf8" }}>{ang}°</span>
          </div>
          <input type="range" min={0} max={180} value={ang} onChange={(e) => setParam({ bend_angle: Number(e.target.value) })} style={{ width: "100%" }} />
        </div>
      );
    }

    if (modelId === "sensor.force_fsr") {
      const force = Number(params.force_n ?? 0);
      return (
        <div className="card-box">
          <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 4 }}>
            <span style={{ color: "#94a3b8" }}>Applied Force</span>
            <span style={{ fontFamily: "monospace", color: "#38bdf8" }}>{force} N</span>
          </div>
          <input type="range" min={0} max={50} step={0.5} value={force} onChange={(e) => setParam({ force_n: Number(e.target.value) })} style={{ width: "100%" }} />
        </div>
      );
    }

    if (modelId === "sensor.analog") {
      const pct = Math.round(Number(params.value ?? 0.5) * 100);
      return (
        <div className="card-box">
          <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 4 }}>
            <span style={{ color: "#94a3b8" }}>Analog Output Level</span>
            <span style={{ fontFamily: "monospace", color: "#38bdf8" }}>{pct}%</span>
          </div>
          <input type="range" min={0} max={100} value={pct} onChange={(e) => setParam({ value: Number(e.target.value) / 100 })} style={{ width: "100%" }} />
        </div>
      );
    }

    if (modelId === "sensor.mpu6050") {
      return (
        <div className="card-box" style={{ display: "flex", flexDirection: "column", gap: 6 }}>
          {[
            ["Accel X (g)", "accel_x_g", 0, -2, 2, 0.1],
            ["Accel Y (g)", "accel_y_g", 0, -2, 2, 0.1],
            ["Accel Z (g)", "accel_z_g", 1, -2, 2, 0.1],
            ["Gyro Z (°/s)", "gyro_z_dps", 0, -250, 250, 5],
          ].map(([lbl, key, defV, minV, maxV, stp]) => (
            <div key={key}>
              <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11 }}>
                <span style={{ color: "#94a3b8" }}>{lbl}</span>
                <span style={{ fontFamily: "monospace", color: "#f8fafc" }}>{params[key] ?? defV}</span>
              </div>
              <input
                type="range"
                min={minV}
                max={maxV}
                step={stp}
                value={params[key] ?? defV}
                onChange={(e) => setParam({ [key]: Number(e.target.value) })}
                style={{ width: "100%" }}
              />
            </div>
          ))}
        </div>
      );
    }

    // 12. Motors & Actuators
    if (modelId === "actuator.dc_motor") {
      const mRpm = Number(params.manual_rpm ?? 0);
      const liveRpm = liveState?.rpm !== undefined ? Number(liveState.rpm) : null;
      return (
        <div className="card-box" style={{ display: "flex", flexDirection: "column", gap: 8 }}>
          {liveRpm !== null && (
            <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11, color: "#38bdf8", fontFamily: "monospace" }}>
              <span>Live Shaft: {Math.round(liveRpm)} RPM</span>
              <span>Back-EMF: {liveState.back_emf ?? 0}V</span>
            </div>
          )}
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
            <div>
              <label style={{ display: "block", color: "#94a3b8", marginBottom: 4 }}>Armature R (Ω)</label>
              <EditableNumberInput
                min={0.5}
                value={params.resistance ?? 12}
                onCommit={(v) => setParam({ resistance: v })}
              />
            </div>
            <div>
              <label style={{ display: "block", color: "#94a3b8", marginBottom: 4 }}>Inductance (H)</label>
              <EditableNumberInput
                min={0.0001}
                value={params.inductance ?? 0.002}
                onCommit={(v) => setParam({ inductance: v })}
              />
            </div>
          </div>
          <div>
            <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 4 }}>
              <span style={{ color: "#94a3b8" }}>Manual Drive Test</span>
              <span style={{ fontFamily: "monospace", color: "#38bdf8" }}>{mRpm} RPM</span>
            </div>
            <input
              type="range"
              min={-300}
              max={300}
              step={10}
              value={mRpm}
              onChange={(e) => setParam({ manual_rpm: Number(e.target.value) })}
              style={{ width: "100%" }}
            />
            <div style={{ display: "flex", gap: 6, marginTop: 4 }}>
              <button type="button" className="btn-secondary" style={{ flex: 1, fontSize: 11 }} onClick={() => setParam({ manual_rpm: -180 })}>↺ CCW</button>
              <button type="button" className="btn-secondary" style={{ flex: 1, fontSize: 11 }} onClick={() => setParam({ manual_rpm: 0 })}>■ Stop</button>
              <button type="button" className="btn-secondary" style={{ flex: 1, fontSize: 11 }} onClick={() => setParam({ manual_rpm: 180 })}>↻ CW</button>
            </div>
            {params.manual_rpm !== undefined && (
              <button
                type="button"
                className="btn-secondary"
                style={{ width: "100%", marginTop: 6, fontSize: 11 }}
                onClick={() => setParam({ manual_rpm: undefined })}
              >
                Return to L298N / Circuit Drive
              </button>
            )}
          </div>
        </div>
      );
    }

    if (modelId === "actuator.servo" || modelId === "actuator.servo_motor") {
      const liveAng = liveState?.angle !== undefined ? Number(liveState.angle) : null;
      const ang = Number(params.manual_angle ?? liveAng ?? params.initial_angle ?? params.angle ?? 90);
      const isManual = params.manual_angle !== undefined;
      return (
        <div className="card-box" style={{ display: "flex", flexDirection: "column", gap: 8 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <span style={{ color: "#94a3b8" }}>{isManual ? "Manual Position" : "Servo Angle"}</span>
            <span style={{ fontFamily: "monospace", color: "#38bdf8", fontWeight: 700 }}>
              {Math.round(ang)}° {liveState?.pulse_us ? `(${liveState.pulse_us}µs)` : ""}
            </span>
          </div>
          <input
            type="range"
            min={0}
            max={180}
            value={ang}
            onChange={(e) => {
              const v = Number(e.target.value);
              setParam({ initial_angle: v, angle: v, manual_angle: v });
            }}
            style={{ width: "100%" }}
          />
          <div style={{ display: "flex", gap: 4 }}>
            {[0, 45, 90, 135, 180].map((preset) => (
              <button
                key={preset}
                type="button"
                className="btn-secondary"
                style={{ flex: 1, padding: "3px 0", fontSize: 11 }}
                onClick={() => setParam({ initial_angle: preset, angle: preset, manual_angle: preset })}
              >
                {preset}°
              </button>
            ))}
          </div>
          {isManual && (
            <button
              type="button"
              className="btn-secondary"
              style={{ fontSize: 11 }}
              onClick={() => setParam({ manual_angle: undefined })}
            >
              Return to PWM Signal Control
            </button>
          )}
        </div>
      );
    }

    // 13. Transistors, Regulators, Timers, Logic Gates
    if (modelId === "semiconductor.bjt_npn" || modelId === "semiconductor.bjt_pnp") {
      return (
        <div>
          <label style={{ display: "block", color: "#94a3b8", marginBottom: 4 }}>Current Gain (β / hFE)</label>
          <EditableNumberInput
            min={1}
            max={1000}
            value={params.forward_beta ?? 100}
            onCommit={(v) => setParam({ forward_beta: v })}
          />
        </div>
      );
    }

    if (modelId === "semiconductor.mosfet_n" || modelId === "semiconductor.mosfet_p") {
      const defVto = modelId === "semiconductor.mosfet_p" ? -2.0 : 2.0;
      return (
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
          <div>
            <label style={{ display: "block", color: "#94a3b8", marginBottom: 4 }}>Threshold Vto (V)</label>
            <EditableNumberInput
              value={params.vto ?? defVto}
              onCommit={(v) => setParam({ vto: v })}
            />
          </div>
          <div>
            <label style={{ display: "block", color: "#94a3b8", marginBottom: 4 }}>Gain Kp (A/V²)</label>
            <EditableNumberInput
              min={0.0001}
              value={params.kp ?? 0.001}
              onCommit={(v) => setParam({ kp: v })}
            />
          </div>
        </div>
      );
    }

    if (modelId === "ic.lm7805" || modelId === "ic.lm317" || modelId === "ic.ams1117_3v3") {
      const defOut = modelId === "ic.lm7805" ? 5.0 : 3.3;
      return (
        <div>
          <label style={{ display: "block", color: "#94a3b8", marginBottom: 4 }}>Regulated Output Target (V)</label>
          <EditableNumberInput
            value={params.vout_target ?? defOut}
            onCommit={(v) => setParam({ vout_target: v })}
          />
        </div>
      );
    }

    if (modelId === "ic.ne555" || modelId === "ic.ne556") {
      return (
        <div>
          <label style={{ display: "block", color: "#94a3b8", marginBottom: 4 }}>Oscillator Frequency (Hz)</label>
          <EditableNumberInput
            min={0.1}
            value={params.frequency_hz ?? 10}
            onCommit={(v) => setParam({ frequency_hz: v })}
          />
        </div>
      );
    }

    if (modelId === "digital.logic_gate") {
      return (
        <div>
          <label style={{ display: "block", color: "#94a3b8", marginBottom: 4 }}>Logic Gate Function</label>
          <select
            className="insp-input"
            value={params.gate_type ?? "AND"}
            onChange={(e) => setParam({ gate_type: e.target.value })}
          >
            {["AND", "OR", "NAND", "NOR", "XOR", "XNOR", "NOT"].map((g) => (
              <option key={g} value={g}>{g}</option>
            ))}
          </select>
        </div>
      );
    }

    if (modelId === "instrument.voltmeter" || modelId === "instrument.ammeter") {
      const reading = isSimRunning
        ? formatComponentStateSummary(selectedLiveState)
        : "Start simulation to measure";
      return (
        <div className="card-box" style={{ textAlign: "center", borderColor: "#0284c7" }}>
          <div style={{ fontSize: 10, color: "#94a3b8", textTransform: "uppercase", marginBottom: 2 }}>
            {modelId === "instrument.voltmeter" ? "Digital Voltmeter" : "Digital Ammeter"}
          </div>
          <div style={{ fontFamily: "monospace", fontSize: 16, fontWeight: 800, color: "#38bdf8" }}>
            {reading}
          </div>
        </div>
      );
    }

    // 14. 7-Segment Display
    if (modelId === "display.seven_segment") {
      const isAnode = Boolean(params.common_anode);
      const segs = selectedLiveState?.segments || {};
      return (
        <div className="card-box" style={{ display: "flex", flexDirection: "column", gap: 6 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <span style={{ color: "#94a3b8" }}>Common Pin Mode</span>
            <select
              className="insp-input"
              style={{ width: 150 }}
              value={isAnode ? "anode" : "cathode"}
              onChange={(e) => setParam({ common_anode: e.target.value === "anode" ? 1 : 0 })}
            >
              <option value="cathode">Common Cathode</option>
              <option value="anode">Common Anode</option>
            </select>
          </div>
          <div style={{ display: "flex", gap: 4, flexWrap: "wrap" }}>
            {["a", "b", "c", "d", "e", "f", "g", "dp"].map((k) => {
              const lit = Boolean(segs[k]);
              return (
                <span
                  key={k}
                  style={{
                    padding: "2px 6px",
                    borderRadius: 4,
                    fontFamily: "monospace",
                    fontSize: 10,
                    background: lit ? "#7f1d1d" : "#0f172a",
                    color: lit ? "#fca5a5" : "#64748b",
                    border: `1px solid ${lit ? "#ef4444" : "#1e293b"}`,
                  }}
                >
                  {k.toUpperCase()}
                </span>
              );
            })}
          </div>
        </div>
      );
    }

    // 15. Character LCD 16x2
    if (modelId === "display.lcd_16x2" || modelId === "display.lcd_character") {
      const lcdLines = selectedLiveState?.lines || ["", ""];
      return (
        <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
            <div>
              <label style={{ display: "block", color: "#94a3b8", marginBottom: 4 }}>I2C Address</label>
              <select
                className="insp-input"
                value={params.i2c_address ?? 39}
                onChange={(e) => setParam({ i2c_address: Number(e.target.value) })}
              >
                <option value={39}>0x27 (39)</option>
                <option value={63}>0x3F (63)</option>
              </select>
            </div>
            <div>
              <label style={{ display: "block", color: "#94a3b8", marginBottom: 4 }}>Contrast (%)</label>
              <EditableNumberInput
                min={0}
                max={100}
                value={params.contrast ?? 75}
                onCommit={(v) => setParam({ contrast: v })}
              />
            </div>
          </div>
          <div style={{ padding: "6px 8px", borderRadius: 4, background: "#064e3b", border: "1px solid #059669", fontFamily: "monospace", fontSize: 11, color: "#a7f3d0" }}>
            <div>{(lcdLines[0] || "                ").slice(0, 16)}</div>
            <div>{(lcdLines[1] || "                ").slice(0, 16)}</div>
          </div>
        </div>
      );
    }

    // 16. Piezo Buzzer
    if (modelId === "audio.buzzer" || modelId === "actuator.buzzer") {
      const isOverride = Boolean(params.override_freq || params.manual_buzz);
      const displayFreq = isOverride
        ? Number(params.frequency_hz ?? 2000)
        : Number(liveState?.frequency_hz || params.frequency_hz || 1500);
      const volPct = Math.round((Number(params.volume ?? 0.05) / 0.25) * 100);
      const muted = Boolean(params.mute_mcu);
      const buzzing = Boolean(params.manual_buzz || (isSimRunning && !muted && liveState?.active));
      return (
        <div className="card-box" style={{ display: "flex", flexDirection: "column", gap: 8 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "6px 8px", borderRadius: 6, background: "#020617", border: `1px solid ${buzzing ? "#facc15" : "#1e293b"}` }}>
            <div>
              <div style={{ fontSize: 10, color: "#94a3b8", textTransform: "uppercase" }}>
                {buzzing ? (isOverride ? "Manual / Panel Tone" : "Live MCU Frequency") : (muted ? "MCU Audio Muted" : "Standby")}
              </div>
              <div style={{ fontFamily: "monospace", fontSize: 16, fontWeight: 800, color: buzzing ? "#facc15" : "#64748b" }}>
                {Math.round(displayFreq)} Hz
              </div>
            </div>
            <button
              type="button"
              className="btn-secondary"
              style={{ fontSize: 11, padding: "4px 8px", borderColor: muted ? "#ef4444" : undefined, color: muted ? "#fca5a5" : undefined }}
              onClick={() => setParam({ mute_mcu: !muted })}
            >
              {muted ? "🔇 Unmute" : "🔊 Mute"}
            </button>
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
            <div>
              <label style={{ display: "block", color: "#94a3b8", marginBottom: 4 }}>Impedance (Ω)</label>
              <EditableNumberInput
                min={4}
                value={params.resistance ?? 180}
                onCommit={(v) => setParam({ resistance: v })}
              />
            </div>
            <div>
              <label style={{ display: "block", color: "#94a3b8", marginBottom: 4 }}>Tone Freq (Hz)</label>
              <EditableNumberInput
                min={50}
                max={12000}
                value={Math.round(displayFreq)}
                onCommit={(v) => setParam({ frequency_hz: v, override_freq: true })}
              />
            </div>
          </div>
          <div>
            <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11, marginBottom: 2 }}>
              <span style={{ color: "#94a3b8" }}>Pitch Slider</span>
              <span style={{ fontFamily: "monospace", color: "#facc15" }}>{Math.round(displayFreq)} Hz</span>
            </div>
            <input
              type="range"
              min={100}
              max={6000}
              step={25}
              value={Math.min(6000, Math.max(100, displayFreq))}
              onChange={(e) => setParam({ frequency_hz: Number(e.target.value), override_freq: true })}
              style={{ width: "100%" }}
            />
          </div>
          <div>
            <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11, marginBottom: 2 }}>
              <span style={{ color: "#94a3b8" }}>Buzzer Volume</span>
              <span style={{ fontFamily: "monospace", color: "#38bdf8" }}>{volPct}%</span>
            </div>
            <input
              type="range"
              min={0}
              max={100}
              step={5}
              value={volPct}
              onChange={(e) => setParam({ volume: (Number(e.target.value) / 100) * 0.25 })}
              style={{ width: "100%" }}
            />
          </div>
          <button
            type="button"
            className="btn-secondary"
            style={{
              background: params.manual_buzz ? "#854d0e" : undefined,
              borderColor: params.manual_buzz ? "#facc15" : undefined,
              color: params.manual_buzz ? "#fef08a" : undefined,
              fontWeight: 700,
            }}
            onClick={() => setParam({ manual_buzz: !params.manual_buzz })}
          >
            {params.manual_buzz ? "⏹ Stop Manual Test Tone" : "▶ Play Manual Test Tone"}
          </button>
          {params.override_freq && (
            <button
              type="button"
              className="btn-secondary"
              style={{ fontSize: 11 }}
              onClick={() => setParam({ override_freq: false })}
            >
              Sync Pitch to MCU tone() Signal
            </button>
          )}
        </div>
      );
    }

    // 17. Relay Module
    if (modelId === "actuator.relay_5v" || modelId === "switch.relay_5v") {
      const activeHigh = modelId === "switch.relay_5v" ? !params.active_low : Number(params.active_high ?? 1) === 1;
      const isEnergized = params.manual_energized !== undefined ? Boolean(params.manual_energized) : Boolean(liveState?.energized);
      return (
        <div className="card-box" style={{ display: "flex", flexDirection: "column", gap: 8 }}>
          <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11, fontFamily: "monospace" }}>
            <span style={{ color: "#94a3b8" }}>Contact State:</span>
            <span style={{ color: isEnergized ? "#4ade80" : "#fbbf24", fontWeight: 700 }}>
              {isEnergized ? "ENERGIZED (COM → NO)" : "IDLE (COM → NC)"}
            </span>
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
            <div>
              <label style={{ display: "block", color: "#94a3b8", marginBottom: 4 }}>Coil Resistance (Ω)</label>
              <EditableNumberInput
                min={10}
                value={params.coil_resistance ?? 70}
                onCommit={(v) => setParam({ coil_resistance: v })}
              />
            </div>
            <div>
              <label style={{ display: "block", color: "#94a3b8", marginBottom: 4 }}>Trigger Logic</label>
              <select
                className="insp-input"
                value={activeHigh ? "high" : "low"}
                onChange={(e) => {
                  const isH = e.target.value === "high";
                  setParam({ active_high: isH ? 1 : 0, active_low: !isH });
                }}
              >
                <option value="high">Active HIGH</option>
                <option value="low">Active LOW</option>
              </select>
            </div>
          </div>
          <div style={{ display: "flex", gap: 6 }}>
            <button
              type="button"
              className="btn-secondary"
              style={{ flex: 1, fontSize: 11, borderColor: isEnergized ? "#22c55e" : undefined }}
              onClick={() => setParam({ manual_energized: !isEnergized })}
            >
              {isEnergized ? "Release Coil (NC)" : "Energize Coil (NO)"}
            </button>
            {params.manual_energized !== undefined && (
              <button
                type="button"
                className="btn-secondary"
                style={{ fontSize: 11 }}
                onClick={() => setParam({ manual_energized: undefined })}
              >
                Auto (IN)
              </button>
            )}
          </div>
        </div>
      );
    }

    // 18. Stepper Motor & Solenoid
    if (modelId === "actuator.stepper" || modelId === "actuator.stepper_motor" || modelId === "actuator.solenoid") {
      const isStepper = modelId !== "actuator.solenoid";
      const rKey = isStepper ? "coil_resistance" : "resistance";
      const lKey = isStepper ? "coil_inductance" : "inductance";
      const hasManual = params.manual_step !== undefined;
      const stepPos = hasManual ? Number(params.manual_step) : Number(liveState?.steps ?? params.step_position ?? 0);
      const stepAng = Number(params.step_angle ?? 1.8);
      const deg = Math.round((((stepPos * stepAng) % 360) + 360) % 360);
      return (
        <div className="card-box" style={{ display: "flex", flexDirection: "column", gap: 8 }}>
          {isStepper && (
            <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11, fontFamily: "monospace", color: "#38bdf8" }}>
              <span>Position: {stepPos} steps ({deg}°)</span>
              <span>{hasManual ? "Manual" : (liveState?.rpm ? `${liveState.rpm} RPM` : "Idle")}</span>
            </div>
          )}
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
            <div>
              <label style={{ display: "block", color: "#94a3b8", marginBottom: 4 }}>Coil R (Ω)</label>
              <EditableNumberInput
                min={0.5}
                value={params[rKey] ?? 10.0}
                onCommit={(v) => setParam({ [rKey]: v })}
              />
            </div>
            <div>
              <label style={{ display: "block", color: "#94a3b8", marginBottom: 4 }}>Coil L (H)</label>
              <EditableNumberInput
                min={0.0001}
                value={params[lKey] ?? 0.005}
                onCommit={(v) => setParam({ [lKey]: v })}
              />
            </div>
          </div>
          {isStepper && (
            <>
              <div>
                <label style={{ display: "block", color: "#94a3b8", marginBottom: 4 }}>Step Angle</label>
                <select
                  className="insp-input"
                  value={stepAng}
                  onChange={(e) => setParam({ step_angle: Number(e.target.value) })}
                >
                  <option value={1.8}>1.8° (200 steps/rev)</option>
                  <option value={0.9}>0.9° (400 steps/rev)</option>
                  <option value={7.5}>7.5° (48 steps/rev)</option>
                  <option value={15}>15.0° (24 steps/rev)</option>
                </select>
              </div>
              <div style={{ display: "flex", gap: 4 }}>
                <button type="button" className="btn-secondary" style={{ flex: 1, fontSize: 11 }} onClick={() => setParam({ manual_step: stepPos - 10, step_position: stepPos - 10 })}>-10</button>
                <button type="button" className="btn-secondary" style={{ flex: 1, fontSize: 11 }} onClick={() => setParam({ manual_step: stepPos - 1, step_position: stepPos - 1 })}>-1</button>
                <button type="button" className="btn-secondary" style={{ flex: 1, fontSize: 11 }} onClick={() => setParam({ manual_step: 0, step_position: 0 })}>0°</button>
                <button type="button" className="btn-secondary" style={{ flex: 1, fontSize: 11 }} onClick={() => setParam({ manual_step: stepPos + 1, step_position: stepPos + 1 })}>+1</button>
                <button type="button" className="btn-secondary" style={{ flex: 1, fontSize: 11 }} onClick={() => setParam({ manual_step: stepPos + 10, step_position: stepPos + 10 })}>+10</button>
              </div>
              {hasManual && (
                <button
                  type="button"
                  className="btn-secondary"
                  style={{ fontSize: 11 }}
                  onClick={() => setParam({ manual_step: undefined })}
                >
                  Resume MCU Step Sequence
                </button>
              )}
            </>
          )}
        </div>
      );
    }

    // 19. Motor Drivers (L298N / A4988)
    if (modelId === "driver.l298n" || modelId === "driver.l298n_module") {
      return (
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
          <div>
            <label style={{ display: "block", color: "#94a3b8", marginBottom: 4 }}>Vce Drop (V)</label>
            <EditableNumberInput
              min={0}
              max={5}
              value={params.saturation_drop ?? 1.4}
              onCommit={(v) => setParam({ saturation_drop: v })}
            />
          </div>
          <div>
            <label style={{ display: "block", color: "#94a3b8", marginBottom: 4 }}>On-Resistance (Ω)</label>
            <EditableNumberInput
              min={0.05}
              value={params.on_resistance ?? 0.6}
              onCommit={(v) => setParam({ on_resistance: v })}
            />
          </div>
        </div>
      );
    }

    if (modelId === "ic.a4988") {
      return (
        <div>
          <label style={{ display: "block", color: "#94a3b8", marginBottom: 4 }}>Microstep Resolution</label>
          <select
            className="insp-input"
            value={params.microstep ?? 16}
            onChange={(e) => setParam({ microstep: Number(e.target.value) })}
          >
            {[1, 2, 4, 8, 16].map((ms) => (
              <option key={ms} value={ms}>{ms === 1 ? "Full Step (1)" : `1/${ms} Step`}</option>
            ))}
          </select>
        </div>
      );
    }

    // 20. ADC & DAC Converters
    if (modelId === "ic.adc" || modelId === "interface.adc") {
      return (
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
          <div>
            <label style={{ display: "block", color: "#94a3b8", marginBottom: 4 }}>Resolution (bits)</label>
            <select
              className="insp-input"
              value={params.bits ?? 12}
              onChange={(e) => setParam({ bits: Number(e.target.value) })}
            >
              {[8, 10, 12, 16].map((b) => <option key={b} value={b}>{b}-bit</option>)}
            </select>
          </div>
          <div>
            <label style={{ display: "block", color: "#94a3b8", marginBottom: 4 }}>Vref (V)</label>
            <EditableNumberInput min={0.5} value={params.vref ?? 5.0} onCommit={(v) => setParam({ vref: v })} />
          </div>
        </div>
      );
    }

    if (modelId === "ic.dac" || modelId === "interface.dac") {
      const bits = Number(params.bits ?? 12);
      const maxCode = (1 << bits) - 1;
      const code = Math.min(maxCode, Math.max(0, Number(params.code ?? 2048)));
      return (
        <div className="card-box">
          <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 4 }}>
            <span style={{ color: "#94a3b8" }}>DAC Input Code ({bits}-bit)</span>
            <span style={{ fontFamily: "monospace", color: "#38bdf8" }}>{code} / {maxCode}</span>
          </div>
          <input
            type="range"
            min={0}
            max={maxCode}
            value={code}
            onChange={(e) => setParam({ code: Number(e.target.value) })}
            style={{ width: "100%" }}
          />
        </div>
      );
    }

    // 21. Op-Amps
    if (["ic.opamp", "ic.lm741", "ic.lm358", "ic.tl072", "semiconductor.opamp_ideal"].includes(modelId)) {
      return (
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
          <div>
            <label style={{ display: "block", color: "#94a3b8", marginBottom: 4 }}>Open-Loop Gain</label>
            <EditableNumberInput min={10} value={params.open_loop_gain ?? 200000} onCommit={(v) => setParam({ open_loop_gain: v })} />
          </div>
          <div>
            <label style={{ display: "block", color: "#94a3b8", marginBottom: 4 }}>Offset Vos (V)</label>
            <EditableNumberInput value={params.input_offset_voltage ?? 0.001} onCommit={(v) => setParam({ input_offset_voltage: v })} />
          </div>
        </div>
      );
    }

    // 22. IR Receiver & Optical Encoder & UART
    if (modelId === "sensor.ir_receiver") {
      const sig = Number(params.ir_signal ?? 0);
      const codes = [["PWR", 162], ["VOL+", 98], ["VOL-", 168], ["1", 48], ["2", 24], ["3", 122]];
      return (
        <div className="card-box" style={{ display: "flex", flexDirection: "column", gap: 6 }}>
          <div style={{ display: "flex", justifyContent: "space-between", color: "#94a3b8" }}>
            <span>IR Remote NEC Code</span>
            <span style={{ fontFamily: "monospace", color: "#38bdf8" }}>0x{Number(params.nec_code ?? 162).toString(16).toUpperCase()}</span>
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 4 }}>
            {codes.map(([lbl, code]) => (
              <button
                key={lbl}
                type="button"
                className={`insp-btn ${Number(params.nec_code) === code && sig ? "accent" : ""}`}
                onClick={() => setParam({ nec_code: code, ir_signal: sig ? 0 : 1 })}
              >
                {lbl}
              </button>
            ))}
          </div>
        </div>
      );
    }

    if (modelId === "sensor.encoder") {
      const rpm = Number(params.rpm ?? 60);
      return (
        <div className="card-box">
          <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 4 }}>
            <span style={{ color: "#94a3b8" }}>Shaft Speed</span>
            <span style={{ fontFamily: "monospace", color: "#38bdf8" }}>{rpm} RPM</span>
          </div>
          <input type="range" min={0} max={600} value={rpm} onChange={(e) => setParam({ rpm: Number(e.target.value) })} style={{ width: "100%" }} />
        </div>
      );
    }

    if (modelId === "communication.uart") {
      return (
        <div>
          <label style={{ display: "block", color: "#94a3b8", marginBottom: 4 }}>Baud Rate</label>
          <select className="insp-input" value={params.baud_rate ?? 9600} onChange={(e) => setParam({ baud_rate: Number(e.target.value) })}>
            {[9600, 19200, 38400, 57600, 115200].map((b) => <option key={b} value={b}>{b} bps</option>)}
          </select>
        </div>
      );
    }

    // 23. Diodes
    if (modelId === "display.tft_st7735") {
      const backlight = Number(params.backlight ?? 1) === 1;
      const pattern = Number(params.test_pattern ?? 1) === 1;
      return (
        <div className="space-y-3">
          <div className="rounded-lg border border-slate-700/80 bg-slate-900/70 p-2.5 space-y-2">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-300">ST7735 1.8" TFT</div>
            <button
              type="button"
              onClick={() => onUpdateComponent(selectedComponent.id, { parameters: { ...params, backlight: backlight ? 0 : 1 } })}
              className={`w-full rounded-md py-1.5 text-xs font-semibold border transition ${backlight ? "bg-sky-500/20 border-sky-400 text-sky-300" : "bg-slate-800 border-slate-600 text-slate-200 hover:bg-slate-700"}`}
            >
              Backlight: {backlight ? "ON" : "OFF"}
            </button>
            <button
              type="button"
              onClick={() => onUpdateComponent(selectedComponent.id, { parameters: { ...params, test_pattern: pattern ? 0 : 1 } })}
              className={`w-full rounded-md py-1.5 text-xs font-semibold border transition ${pattern ? "bg-emerald-500/20 border-emerald-400 text-emerald-300" : "bg-slate-800 border-slate-600 text-slate-200 hover:bg-slate-700"}`}
            >
              Color Bars: {pattern ? "SHOWN" : "HIDDEN"}
            </button>
          </div>
        </div>
      );
    }

    if (modelId === "actuator.bldc_motor") {
      const kv = Number(params.kv ?? 1000);
      const previewRpm = Number(params.preview_rpm ?? 0);
      return (
        <div className="space-y-3">
          <div className="rounded-lg border border-slate-700/80 bg-slate-900/70 p-2.5 space-y-2">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-300">BLDC Brushless Motor</div>
            <div>
              <div className="text-[11px] text-slate-400 mb-1">KV Rating (RPM/V)</div>
              <input
                type="number"
                min="100"
                max="5000"
                step="50"
                value={kv}
                onChange={(e) => onUpdateComponent(selectedComponent.id, { parameters: { ...params, kv: Math.max(100, parseFloat(e.target.value) || 1000) } })}
                className="w-full rounded bg-slate-950 border border-slate-700 px-2 py-1 text-xs text-slate-100"
              />
            </div>
            <div>
              <div className="flex justify-between text-[11px] text-slate-400 mb-1">
                <span>Preview Spin (RPM)</span>
                <span className="font-mono text-sky-300">{Math.round(previewRpm)}</span>
              </div>
              <input
                type="range"
                min="-300"
                max="300"
                step="10"
                value={previewRpm}
                onChange={(e) => onUpdateComponent(selectedComponent.id, { parameters: { ...params, preview_rpm: parseFloat(e.target.value) } })}
                className="w-full accent-sky-400"
              />
            </div>
          </div>
        </div>
      );
    }

    if (modelId === "robotics.wheel") {
      const speed = Number(params.speed_rpm ?? 0);
      const dir = Number(params.direction ?? 1) < 0 ? -1 : 1;
      return (
        <div className="space-y-3">
          <div className="rounded-lg border border-slate-700/80 bg-slate-900/70 p-2.5 space-y-2">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-300">Robot Drive Wheel</div>
            <div className="flex justify-between text-[11px] text-slate-400">
              <span>Speed (RPM)</span>
              <span className="font-mono text-emerald-300">{Math.round(speed * dir)}</span>
            </div>
            <input
              type="range"
              min="0"
              max="240"
              step="5"
              value={Math.abs(speed)}
              onChange={(e) => onUpdateComponent(selectedComponent.id, { parameters: { ...params, speed_rpm: parseFloat(e.target.value) } })}
              className="w-full accent-emerald-400"
            />
            <button
              type="button"
              onClick={() => onUpdateComponent(selectedComponent.id, { parameters: { ...params, direction: dir > 0 ? -1 : 1 } })}
              className="w-full rounded-md py-1.5 text-xs font-semibold border border-slate-600 bg-slate-800 text-slate-200 hover:bg-slate-700 transition"
            >
              Direction: {dir > 0 ? "CW (FORWARD)" : "CCW (REVERSE)"}
            </button>
          </div>
        </div>
      );
    }

    if (modelId === "sensor.vl53l0x") {
      const distMm = Number(params.distance_mm ?? 250);
      return (
        <div className="space-y-3">
          <div className="rounded-lg border border-slate-700/80 bg-slate-900/70 p-2.5 space-y-2">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-300">VL53L0X Laser Distance</div>
            <div className="flex justify-between text-[11px] text-slate-400">
              <span>Target Distance</span>
              <span className="font-mono text-sky-300">{Math.round(distMm)} mm ({(distMm / 10).toFixed(1)} cm)</span>
            </div>
            <input
              type="range"
              min="30"
              max="2000"
              step="5"
              value={distMm}
              onChange={(e) => onUpdateComponent(selectedComponent.id, { parameters: { ...params, distance_mm: parseFloat(e.target.value) } })}
              className="w-full accent-sky-400"
            />
          </div>
        </div>
      );
    }

    if (modelId === "sensor.gy271_compass") {
      const hdg = Number(params.heading_deg ?? 0);
      return (
        <div className="space-y-3">
          <div className="rounded-lg border border-slate-700/80 bg-slate-900/70 p-2.5 space-y-2">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-300">GY-271 3-Axis Compass</div>
            <div className="flex justify-between text-[11px] text-slate-400">
              <span>Heading</span>
              <span className="font-mono text-sky-300">{Math.round(hdg)}°</span>
            </div>
            <input
              type="range"
              min="0"
              max="359"
              step="1"
              value={hdg}
              onChange={(e) => onUpdateComponent(selectedComponent.id, { parameters: { ...params, heading_deg: parseFloat(e.target.value) } })}
              className="w-full accent-sky-400"
            />
          </div>
        </div>
      );
    }

    if (modelId === "source.lipo_3s") {
      return (
        <div className="space-y-3">
          <div className="rounded-lg border border-slate-700/80 bg-slate-900/70 p-2.5 space-y-2">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-300">3S LiPo Battery Pack</div>
            <div>
              <div className="text-[11px] text-slate-400 mb-1">Pack Voltage (V)</div>
              <input
                type="number"
                min="9.0"
                max="12.6"
                step="0.1"
                value={Number(params.voltage ?? 11.1)}
                onChange={(e) => onUpdateComponent(selectedComponent.id, { parameters: { ...params, voltage: parseFloat(e.target.value) || 11.1 } })}
                className="w-full rounded bg-slate-950 border border-slate-700 px-2 py-1 text-xs text-slate-100"
              />
            </div>
            <div>
              <div className="text-[11px] text-slate-400 mb-1">Internal Resistance (Ω)</div>
              <input
                type="number"
                min="0.005"
                max="1.0"
                step="0.005"
                value={Number(params.internal_resistance ?? 0.03)}
                onChange={(e) => onUpdateComponent(selectedComponent.id, { parameters: { ...params, internal_resistance: Math.max(0.005, parseFloat(e.target.value) || 0.03) } })}
                className="w-full rounded bg-slate-950 border border-slate-700 px-2 py-1 text-xs text-slate-100"
              />
            </div>
          </div>
        </div>
      );
    }

    if (modelId === "power.lm2596_buck") {
      const vt = Number(params.vout_target ?? 5.0);
      return (
        <div className="space-y-3">
          <div className="rounded-lg border border-slate-700/80 bg-slate-900/70 p-2.5 space-y-2">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-300">LM2596 Buck Converter</div>
            <div className="flex justify-between text-[11px] text-slate-400">
              <span>Target Output (Vout)</span>
              <span className="font-mono text-emerald-300">{vt.toFixed(2)} V</span>
            </div>
            <input
              type="range"
              min="1.25"
              max="24"
              step="0.05"
              value={Math.min(24, vt)}
              onChange={(e) => onUpdateComponent(selectedComponent.id, { parameters: { ...params, vout_target: parseFloat(e.target.value) } })}
              className="w-full accent-emerald-400"
            />
            <input
              type="number"
              min="1.25"
              max="35"
              step="0.05"
              value={vt}
              onChange={(e) => onUpdateComponent(selectedComponent.id, { parameters: { ...params, vout_target: Math.max(1.25, Math.min(35, parseFloat(e.target.value) || 5.0)) } })}
              className="w-full rounded bg-slate-950 border border-slate-700 px-2 py-1 text-xs text-slate-100"
            />
          </div>
        </div>
      );
    }

    if (modelId === "sensor.pi_camera") {
      const active = Number(params.active ?? 0) === 1;
      return (
        <div className="space-y-3">
          <div className="rounded-lg border border-slate-700/80 bg-slate-900/70 p-2.5 space-y-2">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-300">Pi Camera Module</div>
            <button
              type="button"
              onClick={() => onUpdateComponent(selectedComponent.id, { parameters: { ...params, active: active ? 0 : 1 } })}
              className={`w-full rounded-md py-1.5 text-xs font-semibold border transition ${active ? "bg-rose-500/20 border-rose-400 text-rose-300" : "bg-slate-800 border-slate-600 text-slate-200 hover:bg-slate-700"}`}
            >
              Capture: {active ? "● RECORDING" : "STANDBY"}
            </button>
          </div>
        </div>
      );
    }

    if (modelId === "sensor.ttp223") {
      const touched = Number(params.touched ?? 0) === 1;
      return (
        <div className="space-y-3">
          <div className="rounded-lg border border-slate-700/80 bg-slate-900/70 p-2.5 space-y-2">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-300">TTP223 Touch Sensor</div>
            <button
              type="button"
              onClick={() => onUpdateComponent(selectedComponent.id, { parameters: { ...params, touched: touched ? 0 : 1 }, initialState: { ...(selectedComponent.initialState || {}), touched: !touched } })}
              className={`w-full rounded-md py-1.5 text-xs font-semibold border transition ${touched ? "bg-sky-500/20 border-sky-400 text-sky-300" : "bg-slate-800 border-slate-600 text-slate-200 hover:bg-slate-700"}`}
            >
              Pad State: {touched ? "TOUCHED (HIGH)" : "IDLE (LOW)"}
            </button>
          </div>
        </div>
      );
    }

    if (modelId === "switch.limit") {
      const pressed = Number(params.pressed ?? 0) === 1;
      return (
        <div className="space-y-3">
          <div className="rounded-lg border border-slate-700/80 bg-slate-900/70 p-2.5 space-y-2">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-300">Limit Micro Switch</div>
            <button
              type="button"
              onClick={() => onUpdateComponent(selectedComponent.id, { parameters: { ...params, pressed: pressed ? 0 : 1 }, initialState: { ...(selectedComponent.initialState || {}), pressed: !pressed } })}
              className={`w-full rounded-md py-1.5 text-xs font-semibold border transition ${pressed ? "bg-emerald-500/20 border-emerald-400 text-emerald-300" : "bg-slate-800 border-slate-600 text-slate-200 hover:bg-slate-700"}`}
            >
              Lever: {pressed ? "PRESSED (COM→NO)" : "RELEASED (COM→NC)"}
            </button>
          </div>
        </div>
      );
    }

    if (modelId === "switch.rocker") {
      const closed = Boolean(selectedComponent.initialState?.closed ?? (Number(params.closed ?? params.position ?? 0) > 0.5));
      return (
        <div className="space-y-3">
          <div className="rounded-lg border border-slate-700/80 bg-slate-900/70 p-2.5 space-y-2">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-300">Rocker Switch (SPST)</div>
            <button
              type="button"
              onClick={() => onUpdateComponent(selectedComponent.id, { initialState: { ...(selectedComponent.initialState || {}), closed: !closed }, parameters: { ...params, closed: closed ? 0 : 1, position: closed ? 0 : 1 } })}
              className={`w-full rounded-md py-1.5 text-xs font-semibold border transition ${closed ? "bg-emerald-500/20 border-emerald-400 text-emerald-300" : "bg-slate-800 border-slate-600 text-slate-200 hover:bg-slate-700"}`}
            >
              Switch: {closed ? "ON (CLOSED)" : "OFF (OPEN)"}
            </button>
          </div>
        </div>
      );
    }

    if (modelId === "passive.slide_potentiometer") {
      const rawPos = Number(params.position ?? 0.5);
      const pos = Math.max(0, Math.min(1, rawPos > 1 ? rawPos / 100 : rawPos));
      const rTot = Number(params.resistance ?? 10000);
      return (
        <div className="space-y-3">
          <div className="rounded-lg border border-slate-700/80 bg-slate-900/70 p-2.5 space-y-2.5">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-300">Slide Potentiometer</div>
            <div>
              <div className="flex justify-between text-[11px] text-slate-400 mb-1">
                <span>Slider Position</span>
                <span className="font-mono text-sky-300">{Math.round(pos * 100)}% ({((rTot * pos) / 1000).toFixed(2)}kΩ)</span>
              </div>
              <input
                type="range"
                min="0"
                max="1"
                step="0.01"
                value={pos}
                onChange={(e) => {
                  const v = parseFloat(e.target.value);
                  onUpdateComponent(selectedComponent.id, { parameters: { ...params, position: v }, initialState: { ...(selectedComponent.initialState || {}), position: v } });
                }}
                className="w-full accent-sky-400"
              />
            </div>
            <div>
              <div className="flex justify-between text-[11px] text-slate-400 mb-1">
                <span>Total Resistance (Ω)</span>
              </div>
              <input
                type="number"
                min="100"
                step="100"
                value={rTot}
                onChange={(e) => onUpdateComponent(selectedComponent.id, { parameters: { ...params, resistance: Math.max(100, Number(e.target.value) || 10000) } })}
                className="w-full rounded bg-slate-950 border border-slate-700 px-2 py-1 text-xs text-slate-100"
              />
            </div>
          </div>
        </div>
      );
    }

    if (modelId === "source.battery_18650") {
      return (
        <div className="space-y-3">
          <div className="rounded-lg border border-slate-700/80 bg-slate-900/70 p-2.5 space-y-2.5">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-300">18650 Li-Ion Cell</div>
            <div>
              <div className="text-[11px] text-slate-400 mb-1">Voltage (V)</div>
              <input
                type="number"
                min="2.5"
                max="4.35"
                step="0.05"
                value={Number(params.voltage ?? 3.7)}
                onChange={(e) => onUpdateComponent(selectedComponent.id, { parameters: { ...params, voltage: parseFloat(e.target.value) || 3.7 } })}
                className="w-full rounded bg-slate-950 border border-slate-700 px-2 py-1 text-xs text-slate-100"
              />
            </div>
            <div>
              <div className="text-[11px] text-slate-400 mb-1">Internal Resistance (Ω)</div>
              <input
                type="number"
                min="0.005"
                max="2"
                step="0.01"
                value={Number(params.internal_resistance ?? 0.05)}
                onChange={(e) => onUpdateComponent(selectedComponent.id, { parameters: { ...params, internal_resistance: Math.max(0.005, parseFloat(e.target.value) || 0.05) } })}
                className="w-full rounded bg-slate-950 border border-slate-700 px-2 py-1 text-xs text-slate-100"
              />
            </div>
          </div>
        </div>
      );
    }

    if (modelId === "sensor.joystick") {
    const jx = Math.min(1, Math.max(0, Number(params.x ?? 0.5)));
    const jy = Math.min(1, Math.max(0, Number(params.y ?? 0.5)));
    const swPressed = Number(params.pressed ?? 0) === 1;
    return (
      <div className="space-y-3">
        <div className="rounded-lg border border-slate-700/80 bg-slate-900/70 p-2.5 space-y-2.5">
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-300">2-Axis Analog Joystick</span>
            <button
              type="button"
              onClick={() => onUpdateComponent(selectedComponent.id, { parameters: { ...params, x: 0.5, y: 0.5 } })}
              className="rounded bg-slate-800 px-2 py-0.5 text-[10px] font-medium text-sky-300 hover:bg-slate-700 border border-slate-600/70"
            >
              Center (50%)
            </button>
          </div>
          <div>
            <div className="flex justify-between text-[11px] text-slate-400 mb-1">
              <span>VRx (Horizontal)</span>
              <span className="font-mono text-sky-300">{Math.round(jx * 100)}% ({(jx * 5).toFixed(2)}V)</span>
            </div>
            <input
              type="range"
              min="0"
              max="1"
              step="0.01"
              value={jx}
              onChange={(e) => onUpdateComponent(selectedComponent.id, { parameters: { ...params, x: parseFloat(e.target.value) } })}
              className="w-full accent-sky-400"
            />
          </div>
          <div>
            <div className="flex justify-between text-[11px] text-slate-400 mb-1">
              <span>VRy (Vertical)</span>
              <span className="font-mono text-sky-300">{Math.round(jy * 100)}% ({(jy * 5).toFixed(2)}V)</span>
            </div>
            <input
              type="range"
              min="0"
              max="1"
              step="0.01"
              value={jy}
              onChange={(e) => onUpdateComponent(selectedComponent.id, { parameters: { ...params, y: parseFloat(e.target.value) } })}
              className="w-full accent-sky-400"
            />
          </div>
          <button
            type="button"
            onClick={() => onUpdateComponent(selectedComponent.id, { parameters: { ...params, pressed: swPressed ? 0 : 1 } })}
            className={`w-full rounded-md py-1.5 text-xs font-semibold border transition ${
              swPressed
                ? "bg-emerald-500/20 border-emerald-400 text-emerald-300"
                : "bg-slate-800 border-slate-600 text-slate-200 hover:bg-slate-700"
            }`}
          >
            Select Switch (SW): {swPressed ? "PRESSED (LOW)" : "RELEASED (OPEN)"}
          </button>
        </div>
      </div>
    );
  }

  if (modelId === "sensor.hall_a3144") {
    const magnetOn = Number(params.magnet ?? 0) === 1;
    return (
      <div className="rounded-lg border border-slate-700/80 bg-slate-900/70 p-2.5 space-y-2">
        <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-300">Hall-Effect Magnetic Sensor</div>
        <button
          type="button"
          onClick={() => onUpdateComponent(selectedComponent.id, { parameters: { ...params, magnet: magnetOn ? 0 : 1 } })}
          className={`w-full rounded-md py-1.5 text-xs font-semibold border transition ${
            magnetOn
              ? "bg-sky-500/20 border-sky-400 text-sky-300"
              : "bg-slate-800 border-slate-600 text-slate-200 hover:bg-slate-700"
          }`}
        >
          {magnetOn ? "Magnet Detected (OUT → LOW)" : "No Magnet (OUT → HIGH)"}
        </button>
      </div>
    );
  }

  if (modelId === "switch.reed_switch") {
    const isClosed = Number(params.closed ?? 0) === 1;
    return (
      <div className="rounded-lg border border-slate-700/80 bg-slate-900/70 p-2.5 space-y-2">
        <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-300">Magnetic Reed Switch</div>
        <button
          type="button"
          onClick={() => onUpdateComponent(selectedComponent.id, { parameters: { ...params, closed: isClosed ? 0 : 1 } })}
          className={`w-full rounded-md py-1.5 text-xs font-semibold border transition ${
            isClosed
              ? "bg-emerald-500/20 border-emerald-400 text-emerald-300"
              : "bg-slate-800 border-slate-600 text-slate-200 hover:bg-slate-700"
          }`}
        >
          Contact State: {isClosed ? "CLOSED (Magnet Near)" : "OPEN (Idle)"}
        </button>
      </div>
    );
  }

  if (modelId === "switch.toggle_spdt") {
    const pos = Number(params.position ?? 0) === 0 ? 0 : 1;
    return (
      <div className="rounded-lg border border-slate-700/80 bg-slate-900/70 p-2.5 space-y-2">
        <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-300">SPDT Toggle Switch</div>
        <div className="grid grid-cols-2 gap-1.5">
          {[0, 1].map((opt) => (
            <button
              key={opt}
              type="button"
              onClick={() => onUpdateComponent(selectedComponent.id, { parameters: { ...params, position: opt } })}
              className={`rounded-md py-1.5 text-xs font-semibold border transition ${
                pos === opt
                  ? "bg-sky-500/20 border-sky-400 text-sky-300"
                  : "bg-slate-800 border-slate-600 text-slate-300 hover:bg-slate-700"
              }`}
            >
              {opt === 0 ? "COM → A" : "COM → B"}
            </button>
          ))}
        </div>
      </div>
    );
  }

  if (modelId === "passive.trimmer_pot") {
    const rTot = Number(params.resistance ?? 10000);
    const pos = Math.min(0.999, Math.max(0.001, Number(params.position ?? 0.5)));
    return (
      <div className="rounded-lg border border-slate-700/80 bg-slate-900/70 p-2.5 space-y-2.5">
        <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-300">Trimmer Potentiometer</div>
        <div>
          <label className="block text-[11px] text-slate-400 mb-1">Total Resistance (Ω)</label>
          <input
            type="number"
            min="10"
            step="100"
            value={rTot}
            onChange={(e) => {
              const v = parseFloat(e.target.value);
              if (v > 0) onUpdateComponent(selectedComponent.id, { parameters: { ...params, resistance: v } });
            }}
            className="w-full rounded bg-slate-950 border border-slate-700 px-2 py-1 text-xs font-mono text-slate-100"
          />
        </div>
        <div>
          <div className="flex justify-between text-[11px] text-slate-400 mb-1">
            <span>Wiper Position</span>
            <span className="font-mono text-sky-300">{Math.round(pos * 100)}%</span>
          </div>
          <input
            type="range"
            min="0.01"
            max="0.99"
            step="0.01"
            value={pos}
            onChange={(e) => onUpdateComponent(selectedComponent.id, { parameters: { ...params, position: parseFloat(e.target.value) } })}
            className="w-full accent-sky-400"
          />
        </div>
      </div>
    );
  }

  if (modelId === "passive.glass_fuse") {
    const rating = Number(params.rating_a ?? 1.0);
    return (
      <div className="rounded-lg border border-slate-700/80 bg-slate-900/70 p-2.5 space-y-2">
        <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-300">Glass Cartridge Fuse</div>
        <div className="flex flex-wrap gap-1">
          {[0.25, 0.5, 1.0, 2.0, 5.0].map((amp) => (
            <button
              key={amp}
              type="button"
              onClick={() => onUpdateComponent(selectedComponent.id, { parameters: { ...params, rating_a: amp } })}
              className={`rounded px-2 py-0.5 text-[11px] font-mono border ${
                Math.abs(rating - amp) < 1e-4
                  ? "bg-amber-500/20 border-amber-400 text-amber-200"
                  : "bg-slate-800 border-slate-600 text-slate-300"
              }`}
            >
              {amp}A
            </button>
          ))}
        </div>
      </div>
    );
  }

  if (modelId === "passive.varistor_mov") {
    const vClamp = Number(params.clamping_voltage ?? 18.0);
    return (
      <div className="rounded-lg border border-slate-700/80 bg-slate-900/70 p-2.5 space-y-2">
        <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-300">Metal Oxide Varistor (MOV)</div>
        <div className="flex flex-wrap gap-1">
          {[14, 18, 24, 30, 40].map((v) => (
            <button
              key={v}
              type="button"
              onClick={() => onUpdateComponent(selectedComponent.id, { parameters: { ...params, clamping_voltage: v } })}
              className={`rounded px-2 py-0.5 text-[11px] font-mono border ${
                Math.abs(vClamp - v) < 0.1
                  ? "bg-sky-500/20 border-sky-400 text-sky-200"
                  : "bg-slate-800 border-slate-600 text-slate-300"
              }`}
            >
              {v}V
            </button>
          ))}
        </div>
      </div>
    );
  }

  if (modelId === "passive.crystal_hc49") {
    const freq = Number(params.frequency_hz ?? 16000000);
    return (
      <div className="rounded-lg border border-slate-700/80 bg-slate-900/70 p-2.5 space-y-2">
        <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-300">Quartz Crystal Oscillator</div>
        <div className="flex flex-wrap gap-1">
          {[4e6, 8e6, 12e6, 16e6, 20e6].map((hz) => (
            <button
              key={hz}
              type="button"
              onClick={() => onUpdateComponent(selectedComponent.id, { parameters: { ...params, frequency_hz: hz } })}
              className={`rounded px-2 py-0.5 text-[11px] font-mono border ${
                Math.abs(freq - hz) < 10
                  ? "bg-sky-500/20 border-sky-400 text-sky-200"
                  : "bg-slate-800 border-slate-600 text-slate-300"
              }`}
            >
              {hz / 1e6}MHz
            </button>
          ))}
        </div>
      </div>
    );
  }

  if (modelId === "semiconductor.diode" || modelId === "semiconductor.zener_diode" || modelId === "semiconductor.schottky_diode") {
      return (
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
          <div>
            <label style={{ display: "block", color: "#94a3b8", marginBottom: 4 }}>Emission Coeff (N)</label>
            <EditableNumberInput min={0.5} max={5} value={params.emission_coefficient ?? 1.0} onCommit={(v) => setParam({ emission_coefficient: v })} />
          </div>
          <div>
            <label style={{ display: "block", color: "#94a3b8", marginBottom: 4 }}>Is (A)</label>
            <EditableNumberInput value={params.saturation_current ?? 1e-14} onCommit={(v) => setParam({ saturation_current: v })} />
          </div>
        </div>
      );
    }

    if (isMcu) {
      return (
        <div>
          <label style={{ display: "block", color: "#94a3b8", marginBottom: 4 }}>Logic I/O Voltage</label>
          <select
            className="insp-input"
            value={params.logic_voltage ?? (modelId.includes("arduino") ? 5.0 : 3.3)}
            onChange={(e) => setParam({ logic_voltage: Number(e.target.value) })}
          >
            <option value={5.0}>5.0 V (TTL)</option>
            <option value={3.3}>3.3 V (CMOS)</option>
          </select>
        </div>
      );
    }

    const paramKeys = Object.keys(params).filter((k) => typeof params[k] === "number" || typeof params[k] === "boolean");
    if (paramKeys.length > 0) {
      return (
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
          {paramKeys.map((k) => (
            <div key={k}>
              <label style={{ display: "block", color: "#94a3b8", marginBottom: 4, fontSize: 10.5 }}>
                {k.replace(/_/g, " ")}
              </label>
              {typeof params[k] === "boolean" ? (
                <button
                  type="button"
                  className={`insp-btn ${params[k] ? "accent" : ""}`}
                  style={{ width: "100%" }}
                  onClick={() => setParam({ [k]: !params[k] })}
                >
                  {params[k] ? "ON" : "OFF"}
                </button>
              ) : (
                <EditableNumberInput
                  value={params[k]}
                  onCommit={(v) => setParam({ [k]: v })}
                />
              )}
            </div>
          ))}
        </div>
      );
    }

    return null;
  };

  return (
    <aside id="mgix-inspector-panel">
      <style>{INSPECTOR_PANEL_CSS}</style>

      {selectedWire ? (
        <>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", borderBottom: "1px solid #1e293b", paddingBottom: 8 }}>
            <span style={{ fontWeight: 700, textTransform: "uppercase", fontSize: 11, color: "#cbd5e1" }}>
              Wire Inspector
            </span>
            <button type="button" className="insp-btn danger" onClick={() => onDeleteWire(selectedWire.id)}>
              Delete
            </button>
          </div>
          <div>
            <div style={{ color: "#94a3b8", marginBottom: 6 }}>Wire Color</div>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 6 }}>
              {WIRE_COLORS.map((c) => (
                <button
                  key={c.hex}
                  type="button"
                  onClick={() => onUpdateWire(selectedWire.id, { color: c.hex })}
                  title={c.name}
                  style={{
                    height: 26,
                    borderRadius: 5,
                    backgroundColor: c.hex,
                    border: selectedWire.color === c.hex ? "2px solid #ffffff" : "1px solid #334155",
                    cursor: "pointer",
                  }}
                />
              ))}
            </div>
          </div>
        </>
      ) : !selectedComponent ? (
        <>
          <div style={{ fontWeight: 700, textTransform: "uppercase", fontSize: 11, color: "#cbd5e1", borderBottom: "1px solid #1e293b", paddingBottom: 8 }}>
            Circuit Inspector & Telemetry
          </div>
          <p style={{ color: "#94a3b8", lineHeight: 1.45, margin: 0, fontSize: 11 }}>
            Click any component on the canvas to configure its parameters, toggle switches/sensors, or inspect live simulation readings.
          </p>
        </>
      ) : (
        <>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", borderBottom: "1px solid #1e293b", paddingBottom: 8, gap: 8 }}>
            <div style={{ minWidth: 0 }}>
              <div style={{ fontWeight: 700, color: "#f8fafc", overflow: "hidden", textOverflow: "ellipsis" }}>
                {spec?.label || selectedComponent.modelId}
              </div>
              <div style={{ fontSize: 11, fontFamily: "monospace", color: "#94a3b8" }}>
                {selectedComponent.modelId}
              </div>
            </div>
            <button type="button" className="insp-btn danger" onClick={() => onDeleteComponent(selectedComponent.id)}>
              Delete
            </button>
          </div>

          {isSimRunning && selectedLiveState && (
            <div className="card-box" style={{ borderColor: "#0284c7" }}>
              <div style={{ fontSize: 10, fontWeight: 700, textTransform: "uppercase", color: "#38bdf8", marginBottom: 3 }}>
                Live Simulated State
              </div>
              <div style={{ fontFamily: "monospace", fontSize: 11.5, color: "#f8fafc" }}>
                {formatComponentStateSummary(selectedLiveState)}
              </div>
            </div>
          )}

          {!isBoard && (
            <div style={{ display: "grid", gridTemplateColumns: "1fr auto", gap: 8, alignItems: "end" }}>
              <div>
                <label style={{ display: "block", color: "#94a3b8", marginBottom: 4 }}>Designator</label>
                <input
                  type="text"
                  className="insp-input"
                  value={selectedComponent.designator || ""}
                  onChange={(e) => onUpdateComponent(selectedComponent.id, { designator: e.target.value })}
                  placeholder="R1, D1, U1..."
                />
              </div>
              <button
                type="button"
                className="insp-btn"
                title="Rotate component 90°"
                onClick={() =>
                  onUpdateComponent(selectedComponent.id, {
                    rotation: ((selectedComponent.rotation || 0) + 90) % 360,
                  })
                }
              >
                Rotate ({selectedComponent.rotation || 0}°)
              </button>
            </div>
          )}

          {renderComponentSpecificControls()}

          {isMcu && (() => {
            const isPico = modelId.includes("raspberry_pi");
            const isEsp = modelId.includes("esp");
            const langLabel = isPico ? "MicroPython" : isEsp ? "C++ / MicroPython" : "C++";
            const testSketch = isPico ? PICO_MICROPYTHON_SKETCH : isEsp ? ESP32_SKETCH : DEMO_SKETCH;
            const placeholderTxt = isPico
              ? "Click 'Load Test Sketch' or write MicroPython (from machine import Pin, I2C...)..."
              : "Click 'Load Test Sketch' or write void setup() / void loop()...";
            return (
              <div>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 4 }}>
                  <label style={{ fontWeight: 700, color: "#cbd5e1" }}>
                    Firmware Sketch ({langLabel})
                  </label>
                  <button
                    type="button"
                    className="insp-btn accent"
                    style={{ height: 22, padding: "0 7px", fontSize: 10 }}
                    onClick={() =>
                      onUpdateComponent(selectedComponent.id, {
                        parameters: { ...params, firmware: testSketch },
                      })
                    }
                  >
                    Load Test Sketch
                  </button>
                </div>
                <textarea
                  className="insp-textarea"
                  value={params.firmware || ""}
                  onChange={(e) =>
                    onUpdateComponent(selectedComponent.id, {
                      parameters: { ...params, firmware: e.target.value },
                    })
                  }
                  placeholder={placeholderTxt}
                />
              </div>
            );
          })()}

          {worldPorts.length > 0 && (
            <div>
              <div style={{ fontWeight: 700, color: "#cbd5e1", marginBottom: 4 }}>
                Pins & Connections ({worldPorts.length})
              </div>
              <div style={{ maxHeight: 150, overflowY: "auto", border: "1px solid #1e293b", borderRadius: 6, backgroundColor: "#020617" }}>
                {worldPorts.map((wp) => {
                  const hole = findNearestBoardHole(wp.x, wp.y, boards, 2.5);
                  const peers = pinConnectionsMap[wp.portName] || [];
                  return (
                    <div
                      key={wp.portName}
                      style={{
                        padding: "4px 8px",
                        display: "flex",
                        justifyContent: "space-between",
                        alignItems: "center",
                        gap: 6,
                        borderBottom: "1px solid #0f172a",
                        fontSize: 11,
                      }}
                    >
                      <span style={{ fontFamily: "monospace", color: "#38bdf8", flexShrink: 0 }}>{wp.label}</span>
                      {hole ? (
                        <span style={{ padding: "1px 5px", borderRadius: 4, backgroundColor: "rgba(16,185,129,0.18)", color: "#6ee7b7", fontFamily: "monospace" }}>
                          {hole.id}
                        </span>
                      ) : peers.length > 0 ? (
                        <span style={{ color: "#a7f3d0", fontFamily: "monospace", fontSize: 10, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                          → {peers.join(", ")}
                        </span>
                      ) : (
                        <span style={{ color: "#64748b", fontSize: 10 }}>
                          Unconnected
                        </span>
                      )}
                    </div>
                  );
                })}
              </div>
            </div>
          )}
        </>
      )}

      {circuitHasMcu && (
        <div className="card-box">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 4 }}>
            <span style={{ fontWeight: 700, color: "#cbd5e1", fontSize: 11 }}>Serial Monitor</span>
            <span style={{ fontSize: 10, fontFamily: "monospace", color: isSimRunning ? "#10b981" : "#64748b" }}>
              {isSimRunning ? "9600 baud · LIVE" : "OFFLINE"}
            </span>
          </div>
          <div
            style={{
              maxHeight: 96,
              overflowY: "auto",
              background: "#000000",
              border: "1px solid #1e293b",
              borderRadius: 4,
              padding: "6px 8px",
              fontFamily: "monospace",
              fontSize: 10.5,
              color: "#4ade80",
              lineHeight: 1.4,
            }}
          >
            {serialLines.length === 0 ? (
              <span style={{ color: "#64748b" }}>
                {isSimRunning
                  ? "No Serial.println() output yet."
                  : "Start simulation to view Serial output."}
              </span>
            ) : (
              serialLines.map((item) => <div key={item.key}>{item.text}</div>)
            )}
          </div>
        </div>
      )}

      <div className="card-box">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 4 }}>
          <span style={{ fontWeight: 700, color: "#cbd5e1", fontSize: 11 }}>
            {isSimRunning || Object.keys(compStates).length > 0 ? "Component Telemetry" : `Circuit Nets (${netCount})`}
          </span>
          {(isSimRunning || Object.keys(compStates).length > 0) && (
            <span style={{ fontSize: 10, fontFamily: "monospace", color: isSimRunning ? "#10b981" : "#f59e0b" }}>
              {isSimRunning ? "LIVE" : "PAUSED"}
            </span>
          )}
        </div>
        {simError && (
          <div style={{ padding: "6px 8px", marginBottom: 6, borderRadius: 4, background: "#450a0a", border: "1px solid #991b1b", color: "#fecaca", fontSize: 10.5 }}>
            {simError}
          </div>
        )}
        {diagnostics.length > 0 && (
          <div style={{ padding: "6px 8px", marginBottom: 6, borderRadius: 4, background: "#422006", border: "1px solid #a16207", color: "#fde68a", fontSize: 10.5 }}>
            {diagnostics.map((d, i) => (
              <div key={i}>{d}</div>
            ))}
          </div>
        )}
        <div style={{ maxHeight: 150, overflowY: "auto", fontSize: 10.5, fontFamily: "monospace" }}>
          {(isSimRunning || Object.keys(compStates).length > 0) && Object.keys(compStates).length > 0 ? (
            Object.entries(compStates).map(([cid, st]) => (
              <div key={cid} style={{ padding: "3px 0", borderBottom: "1px solid #0f172a" }}>
                <span style={{ color: "#38bdf8" }}>{compLabelById[cid] || cid}</span>:{" "}
                <span style={{ color: "#cbd5e1" }}>{formatComponentStateSummary(st)}</span>
              </div>
            ))
          ) : netCount === 0 ? (
            <span style={{ color: "#64748b" }}>Wire components or place on breadboard to form nets.</span>
          ) : (
            Object.entries(connectivityNets)
              .slice(0, 10)
              .map(([netId, nodes]) => {
                const labels = nodes
                  .filter((n) => n.startsWith("pin:"))
                  .map((n) => {
                    const [, cid, pid] = n.split(":");
                    return `${compLabelById[cid] || cid}.${pid.toUpperCase()}`;
                  });
                return (
                  <div key={netId} style={{ padding: "3px 0", borderBottom: "1px solid #0f172a" }}>
                    <span style={{ color: "#38bdf8" }}>{netId.replace("net:", "")}</span>:{" "}
                    <span style={{ color: "#94a3b8" }}>{labels.join(" ↔ ") || `${nodes.length} nodes`}</span>
                  </div>
                );
              })
          )}
        </div>
      </div>
    </aside>
  );
});

export default InspectorPanel;

import { useEffect, useMemo, useRef, useState } from "react";
import { getVisualSpec, TinkercadComponentSprite } from "./tinkercad2d.jsx";

const STAGE_W = 1100;
const STAGE_H = 660;
const TOTAL_SCENARIOS = 5000;

const TEST_DOMAINS = [
  {
    id: "robotics_maze",
    name: "Autonomous Robotics & Maze Navigation",
    short: "Robotics & Maze",
    stageKind: "topdown",
    icon: "🤖",
    templates: [
      "Labyrinth Wall-Escape",
      "Corridor Slalom Course",
      "Warehouse Pallet Grid",
      "U-Trap Dead-End Recovery",
      "Multi-Room Patrol Arena",
      "Narrow Canyon Gauntlet",
      "Dynamic Traffic Crossing",
      "Spiral Fortress Maze",
    ],
    goal: "Navigate to the green target beacon without colliding with walls.",
  },
  {
    id: "line_optical",
    name: "Line Tracking & Optical Guidance",
    short: "Line & Optical",
    stageKind: "topdown",
    icon: "🛤️",
    templates: [
      "High-Speed Oval Circuit",
      "Figure-8 Crossover Track",
      "90-Degree Sharp Hairpin",
      "Dashed Line Gap Bridge",
      "Chicane S-Curve",
      "Intersection Branch Selector",
      "Warehouse AGV Guide Strip",
      "Dual-Loop Endurance Track",
    ],
    goal: "Follow the high-contrast guidance track to the finish zone.",
  },
  {
    id: "drone_flight",
    name: "Flight, Drone & Attitude Stabilization",
    short: "Drone & Flight",
    stageKind: "sideview",
    icon: "🚁",
    templates: [
      "Hover Altitude Hold (3m)",
      "Crosswind Gust Recovery",
      "Self-Balancing Inverted Pendulum",
      "Payload Drop Stabilization",
      "Canyon Wind Shear Tunnel",
      "Precision Landing Pad Descent",
      "Turbulence PID Rejection",
      "Vertical Climb Step Response",
    ],
    goal: "Stabilize altitude & pitch angle within target flight envelope.",
  },
  {
    id: "light_solar",
    name: "Light, Solar & Optoelectronics",
    short: "Light & Solar",
    stageKind: "chamber",
    icon: "☀️",
    templates: [
      "Dusk-to-Dawn Streetlamp Trigger",
      "Dual-Axis Solar Tracker Sweep",
      "Tunnel Entry Headlight Flash",
      "Cloud Shadow Transient",
      "Laser Perimeter Tripwire",
      "Greenhouse Grow-Light Cycle",
      "Strobe Frequency Detector",
      "Eclipse Dimming Curve",
    ],
    goal: "Detect illumination shifts and trigger optical outputs accurately.",
  },
  {
    id: "thermal_climate",
    name: "Thermal & Climate Chambers",
    short: "Thermal & Heat",
    stageKind: "chamber",
    icon: "🔥",
    templates: [
      "HVAC Thermostat Hysteresis",
      "Battery Thermal Runaway Cutoff",
      "Sub-Zero Cold Start Chamber",
      "Server Rack PWM Fan Cooling",
      "Incubator 37.0°C Precision Hold",
      "Reflow Oven Ramp Profile",
      "Solar Heat Soak Stress",
      "Cryo-to-Tropical Thermal Shock",
    ],
    goal: "Regulate or trip thermal protection thresholds before overheating.",
  },
  {
    id: "env_gas_soil",
    name: "Smart Agriculture, Gas & Environment",
    short: "Env, Gas & Soil",
    stageKind: "chamber",
    icon: "🌱",
    templates: [
      "Automated Drip Irrigation Cycle",
      "LPG / Methane Leak Alarm",
      "Smoke & Fire Early Warning",
      "Drought Soil Recovery",
      "Industrial Gas Ventilation",
      "Smart Terrarium Microclimate",
      "Flash Flood Sump Pump Trigger",
      "Air Quality VOC Spike",
    ],
    goal: "Respond to moisture or gas PPM spikes with relay/buzzer/pump action.",
  },
  {
    id: "mechatronics_home",
    name: "Mechatronics, Servos & Smart Access",
    short: "Servos & Access",
    stageKind: "topdown",
    icon: "🦾",
    templates: [
      "Ultrasonic Tollbooth Parking Gate",
      "Automated Conveyor Object Sorter",
      "PIR Intruder Motion Sentry",
      "Smart Keypad Security Vault",
      "Robotic Arm Pick-and-Place",
      "Automatic Sliding Door",
      "Proximity Radar Scanner",
      "Touch-Force Gripper Limiter",
    ],
    goal: "Actuate servo/relay mechanisms reliably upon sensor trigger.",
  },
  {
    id: "power_stress",
    name: "Electrical Stress, Power & Fault Bench",
    short: "Power & Stress",
    stageKind: "chamber",
    icon: "⚡",
    templates: [
      "9V Battery Discharge Sag",
      "Brownout Reset Threshold",
      "High-Load Motor Stall Current",
      "Solar Irradiance Drop Test",
      "Overvoltage Zener Clamp Sweep",
      "PWM Duty Sweep Efficiency",
      "Relay Inductive Kickback Endurance",
      "Multi-Rail Load Regulation",
    ],
    goal: "Maintain stable rail regulation and zero overcurrent faults under stress.",
  },
];

function seededRand(seed) {
  let s = (seed * 9301 + 49297) % 233280;
  return () => {
    s = (s * 9301 + 49297) % 233280;
    return s / 233280;
  };
}

function generateScenarioByNumber(index1Based) {
  const idx = Math.max(1, Math.min(TOTAL_SCENARIOS, Number(index1Based) || 1));
  const domain = TEST_DOMAINS[(idx - 1) % TEST_DOMAINS.length];
  const variantNum = Math.floor((idx - 1) / TEST_DOMAINS.length) + 1;
  const tplName = domain.templates[(variantNum - 1) % domain.templates.length];
  const tier = variantNum <= 150 ? "Standard" : variantNum <= 400 ? "Pro" : "Extreme";
  const rand = seededRand(idx * 137);

  const props = [];
  const walls = [];
  let rigStart = { x: 180, y: STAGE_H / 2, angle: 0 };
  let target = { x: STAGE_W - 140, y: STAGE_H / 2, r: 42 };
  let env = {
    ambientLux: 350,
    ambientTempC: 25,
    windX: 0,
    windY: 0,
    gasPpm: 80,
    moisturePct: 50,
    gravity: 9.81,
  };

  if (domain.id === "robotics_maze" || domain.id === "mechatronics_home") {
    rigStart = { x: 140, y: 150 + Math.round(rand() * 340), angle: 0 };
    target = { x: STAGE_W - 130, y: 140 + Math.round(rand() * 380), r: 44 };
    const wallCount = 4 + Math.floor(rand() * 5);
    for (let i = 0; i < wallCount; i++) {
      const horiz = rand() > 0.45;
      const wx = 260 + Math.round(rand() * 620);
      const wy = 80 + Math.round(rand() * 460);
      walls.push({
        id: `wall_${i}`,
        x: wx,
        y: wy,
        w: horiz ? 130 + Math.round(rand() * 140) : 26,
        h: horiz ? 26 : 120 + Math.round(rand() * 160),
      });
    }
    props.push({
      id: "beacon_1",
      type: "spotlight",
      label: "IR/Light Beacon",
      x: target.x,
      y: target.y,
      radius: 150,
      intensity: 900,
    });
  } else if (domain.id === "line_optical") {
    rigStart = { x: 240, y: 160, angle: 0 };
    target = { x: 240, y: 500, r: 42 };
    const loopW = 560 + Math.round(rand() * 180);
    const loopH = 320 + Math.round(rand() * 80);
    props.push({
      id: "track_1",
      type: "line_track",
      label: "Black Guidance Track",
      x: 220,
      y: 160,
      w: loopW,
      h: loopH,
    });
  } else if (domain.id === "drone_flight") {
    rigStart = { x: STAGE_W / 2, y: STAGE_H - 130, angle: 0 };
    target = { x: STAGE_W / 2, y: 190 + Math.round(rand() * 90), r: 46 };
    env.windX = Number(((rand() - 0.5) * 3.2).toFixed(2));
    props.push({
      id: "wind_1",
      type: "wind",
      label: `Crosswind (${env.windX >= 0 ? "+" : ""}${env.windX} m/s)`,
      x: 340,
      y: 220,
      radius: 240,
      intensity: env.windX,
    });
  } else if (domain.id === "light_solar") {
    env.ambientLux = Math.round(40 + rand() * 120);
    props.push({
      id: "sun_1",
      type: "spotlight",
      label: "Movable Solar Spotlight",
      x: 680,
      y: 310,
      radius: 230,
      intensity: Math.round(750 + rand() * 450),
    });
  } else if (domain.id === "thermal_climate") {
    env.ambientTempC = Math.round(22 + rand() * 14);
    props.push({
      id: "heat_1",
      type: "heater",
      label: "Thermal Chamber Heater (85°C)",
      x: 690,
      y: 320,
      radius: 220,
      intensity: Math.round(65 + rand() * 35),
    });
  } else if (domain.id === "env_gas_soil") {
    env.gasPpm = 90;
    env.moisturePct = 22;
    props.push({
      id: "gas_1",
      type: "gas",
      label: "LPG / Smoke Plume (750 PPM)",
      x: 660,
      y: 260,
      radius: 200,
      intensity: 750,
    });
    props.push({
      id: "soil_1",
      type: "moisture",
      label: "Irrigated Soil Bed (82%)",
      x: 420,
      y: 440,
      radius: 170,
      intensity: 82,
    });
  } else {
    env.ambientTempC = 32;
    env.ambientLux = 650;
    props.push({
      id: "load_1",
      type: "heater",
      label: "High-Load Thermal Stress Zone",
      x: 680,
      y: 330,
      radius: 210,
      intensity: 60,
    });
  }

  return {
    number: idx,
    code: `#${String(idx).padStart(4, "0")}`,
    title: `${tplName} (${tier} #${variantNum})`,
    domainId: domain.id,
    domainName: domain.name,
    domainShort: domain.short,
    stageKind: domain.stageKind,
    icon: domain.icon,
    goal: domain.goal,
    rigStart,
    target,
    walls,
    props,
    env,
  };
}

function raycastDistanceCm(x, y, angleDeg, walls) {
  const rad = (angleDeg * Math.PI) / 180;
  const dx = Math.cos(rad);
  const dy = Math.sin(rad);
  const maxPx = 600;
  const step = 4;
  for (let d = 24; d <= maxPx; d += step) {
    const px = x + dx * d;
    const py = y + dy * d;
    if (px <= 16 || px >= STAGE_W - 16 || py <= 16 || py >= STAGE_H - 16) {
      return Math.max(2, Math.round(d / 2));
    }
    for (const w of walls) {
      if (px >= w.x && px <= w.x + w.w && py >= w.y && py <= w.y + w.h) {
        return Math.max(2, Math.round(d / 2));
      }
    }
  }
  return 300;
}

export default function VirtualTestbench({
  experiment,
  updateExperiment,
  modelMap,
  api,
  onBackToSchematic,
}) {
  const [scenarioNum, setScenarioNum] = useState(1);
  const [domainFilter, setDomainFilter] = useState("all");
  const [scenarioQuery, setScenarioQuery] = useState("");
  const [scenario, setScenario] = useState(() => generateScenarioByNumber(1));

  // Unified Solid Assembly ("One Solid Thing") Pose & Drag State
  const [rigPose, setRigPose] = useState(() => ({ ...generateScenarioByNumber(1).rigStart, vx: 0, vy: 0, pitch: 0 }));
  const [draggingItem, setDraggingItem] = useState(null);

  const [isRunning, setIsRunning] = useState(true);
  const [simTick, setSimTick] = useState(0);
  const [envOverrides, setEnvOverrides] = useState({});
  const [liveSensors, setLiveSensors] = useState({
    distance_cm: 120,
    lux: 400,
    temperature_c: 25,
    gas_ppm: 80,
    moisture_pct: 50,
    wind_mps: 0,
    pitch_deg: 0,
  });
  const [liveTelemetry, setLiveTelemetry] = useState({
    leftMotorV: 0,
    rightMotorV: 0,
    ledOn: false,
    buzzerOn: false,
    serialLog: [],
    missionStatus: "ACTIVE",
  });

  const stageRef = useRef(null);
  const backendBusyRef = useRef(false);

  function loadScenario(num) {
    const sc = generateScenarioByNumber(num);
    setScenarioNum(sc.number);
    setScenario(sc);
    setEnvOverrides({});
    setRigPose({ ...sc.rigStart, vx: 0, vy: 0, pitch: 0 });
    setSimTick(0);
    setLiveTelemetry((prev) => ({ ...prev, missionStatus: "ACTIVE", serialLog: [] }));
  }

  const matchingScenarios = useMemo(() => {
    const q = scenarioQuery.trim().toLowerCase();
    const numMatch = q.match(/^#?(\d{1,4})$/);
    if (numMatch) {
      const n = Math.max(1, Math.min(TOTAL_SCENARIOS, Number(numMatch[1])));
      return [generateScenarioByNumber(n)];
    }
    const list = [];
    for (let i = 1; i <= TOTAL_SCENARIOS && list.length < 60; i++) {
      const dom = TEST_DOMAINS[(i - 1) % TEST_DOMAINS.length];
      if (domainFilter !== "all" && dom.id !== domainFilter) continue;
      if (!q) {
        if (i <= 40 || i % 100 === 1) list.push(generateScenarioByNumber(i));
      } else {
        const sc = generateScenarioByNumber(i);
        if (
          sc.title.toLowerCase().includes(q) ||
          sc.domainName.toLowerCase().includes(q) ||
          sc.code.includes(q)
        ) {
          list.push(sc);
        }
      }
    }
    return list;
  }, [domainFilter, scenarioQuery]);

  const computedField = useMemo(() => {
    const dist = raycastDistanceCm(rigPose.x, rigPose.y, rigPose.angle, scenario.walls);
    let lux = envOverrides.ambientLux ?? scenario.env.ambientLux;
    let temp = envOverrides.ambientTempC ?? scenario.env.ambientTempC;
    let gas = envOverrides.gasPpm ?? scenario.env.gasPpm;
    let moisture = envOverrides.moisturePct ?? scenario.env.moisturePct;
    let wind = envOverrides.windX ?? scenario.env.windX;

    for (const p of scenario.props) {
      const d = Math.hypot(rigPose.x - p.x, rigPose.y - p.y);
      const r = p.radius || 180;
      if (d < r) {
        const factor = 1 - d / r;
        if (p.type === "spotlight") lux += p.intensity * factor;
        if (p.type === "heater") temp += (p.intensity - temp) * factor;
        if (p.type === "gas") gas += p.intensity * factor;
        if (p.type === "moisture") moisture += (p.intensity - moisture) * factor;
        if (p.type === "wind") wind += p.intensity * factor;
      }
    }

    return {
      distance_cm: Math.round(dist),
      lux: Math.round(lux),
      temperature_c: Number(temp.toFixed(1)),
      gas_ppm: Math.round(gas),
      moisture_pct: Math.round(Math.max(0, Math.min(100, moisture))),
      wind_mps: Number(wind.toFixed(2)),
      pitch_deg: Number((rigPose.pitch || 0).toFixed(1)),
    };
  }, [rigPose, scenario, envOverrides]);

  useEffect(() => {
    setLiveSensors(computedField);
  }, [computedField]);

  
  // MGIX_DEFAULT_CIRCUIT_QUERY_HOOK: auto-load sample circuit when ?circuit=<id> is passed in URL
  React.useEffect(() => {
    if (!modelMap || modelMap.size === 0) return;
    const params = new URLSearchParams(window.location.search);
    const circuitSlug = params.get("circuit");
    if (!circuitSlug || window.__mgixLoadedCircuitSlug === circuitSlug) return;
    window.__mgixLoadedCircuitSlug = circuitSlug;

    const getM = (id) => modelMap.get(id);
    const mk = (m, id, pos, pOverride = {}) =>
      m
        ? {
            id,
            model_id: m.id,
            model_version: m.version,
            name: m.name,
            parameters: {
              ...Object.fromEntries(
                (m.parameters || []).filter((p) => p.default !== null).map((p) => [p.id, p.default])
              ),
              ...pOverride,
            },
            ports: (m.ports || []).map((p) => ({
              id: p.id,
              name: p.name,
              domain: p.domain,
              interface: p.interface,
              direction: p.direction,
              properties: p.properties || {},
            })),
            initial_state: {},
            position: pos,
          }
        : null;

    if (circuitSlug === "uno-led-blink") {
      const uno = getM("mcu.arduino_uno");
      const r1 = getM("passive.resistor");
      const led = getM("semiconductor.led");
      if (uno && r1 && led && typeof setComponents === "function" && typeof setWires === "function") {
        setComponents([
          mk(uno, "UNO", { x: 120, y: 170 }),
          mk(r1, "R1", { x: 430, y: 110 }, { resistance: 220 }),
          mk(led, "LED1", { x: 110, y: 75 }),
        ].filter(Boolean));
        setWires([
          { id: "w_blink_1", from: { componentId: "UNO", portName: "d13" }, to: { componentId: "R1", portName: "1" }, color: "#facc15" },
          { id: "w_blink_2", from: { componentId: "R1", portName: "2" }, to: { componentId: "LED1", portName: "anode" }, color: "#22c55e" },
          { id: "w_blink_3", from: { componentId: "LED1", portName: "cathode" }, to: { componentId: "UNO", portName: "gnd" }, color: "#1e293b" },
        ]);
        if (typeof setFirmwareCode === "function") {
          setFirmwareCode(`int ticks = 0;\nbool ledOn = false;\n\nvoid setup() {\n  pinMode(13, OUTPUT);\n}\n\nvoid loop() {\n  ticks = ticks + 1;\n  if (ticks >= 6) {\n    ticks = 0;\n    ledOn = !ledOn;\n    digitalWrite(13, ledOn ? HIGH : LOW);\n  }\n  delay(25);\n}`);
        }
      }
    } else if (circuitSlug === "uno-button-buzzer") {
      const uno = getM("mcu.arduino_uno");
      const btn = getM("input.pushbutton") || getM("switch.pushbutton");
      const bz = getM("actuator.buzzer") || getM("output.buzzer");
      if (uno && btn && bz && typeof setComponents === "function" && typeof setWires === "function") {
        setComponents([
          mk(uno, "UNO", { x: 110, y: 170 }),
          mk(bz, "BZ1", { x: 490, y: 45 }),
          mk(btn, "BTN1", { x: 500, y: 240 }),
        ].filter(Boolean));
        setWires([
          { id: "w_bz_1", from: { componentId: "BTN1", portName: "a" }, to: { componentId: "UNO", portName: "d2" }, color: "#3b82f6" },
          { id: "w_bz_2", from: { componentId: "BTN1", portName: "b" }, to: { componentId: "UNO", portName: "gnd" }, color: "#1e293b" },
          { id: "w_bz_3", from: { componentId: "UNO", portName: "d8" }, to: { componentId: "BZ1", portName: "positive" }, color: "#f97316" },
          { id: "w_bz_4", from: { componentId: "BZ1", portName: "negative" }, to: { componentId: "UNO", portName: "gnd" }, color: "#1e293b" },
        ]);
        if (typeof setFirmwareCode === "function") {
          setFirmwareCode(`int lastBtn = HIGH;\nbool buzzing = true;\n\nvoid setup() {\n  pinMode(2, INPUT);\n  pinMode(8, OUTPUT);\n}\n\nvoid loop() {\n  int btn = digitalRead(2);\n  if (lastBtn == HIGH && btn == LOW) {\n    buzzing = !buzzing;\n  }\n  lastBtn = btn;\n  digitalWrite(8, buzzing ? HIGH : LOW);\n  delay(25);\n}`);
        }
      }
    } else if (circuitSlug === "uno-button-servo") {
      const uno = getM("mcu.arduino_uno");
      const btn = getM("input.pushbutton") || getM("switch.pushbutton");
      const srv = getM("actuator.servo");
      const rpu = getM("passive.resistor");
      if (uno && btn && srv && typeof setComponents === "function" && typeof setWires === "function") {
        setComponents([
          mk(uno, "UNO", { x: 100, y: 120 }),
          mk(btn, "BTN1", { x: 500, y: 145 }),
          mk(rpu, "R_PU", { x: 430, y: 75 }, { resistance: 10000 }),
          mk(srv, "S1", { x: 495, y: 295 }),
        ].filter(Boolean));
        setWires([
          { id: "w_sv_pu1", from: { componentId: "R_PU", portName: "1" }, to: { componentId: "UNO", portName: "5v" }, color: "#ef4444" },
          { id: "w_sv_pu2", from: { componentId: "R_PU", portName: "2" }, to: { componentId: "UNO", portName: "d2" }, color: "#3b82f6" },
          { id: "w_sv_1", from: { componentId: "BTN1", portName: "a" }, to: { componentId: "UNO", portName: "d2" }, color: "#3b82f6" },
          { id: "w_sv_2", from: { componentId: "BTN1", portName: "b" }, to: { componentId: "UNO", portName: "gnd" }, color: "#1e293b" },
          { id: "w_sv_3", from: { componentId: "S1", portName: "vcc" }, to: { componentId: "UNO", portName: "5v" }, color: "#ef4444" },
          { id: "w_sv_4", from: { componentId: "S1", portName: "gnd" }, to: { componentId: "UNO", portName: "gnd" }, color: "#1e293b" },
          { id: "w_sv_5", from: { componentId: "S1", portName: "signal" }, to: { componentId: "UNO", portName: "d9" }, color: "#f97316" },
        ]);
        if (typeof setFirmwareCode === "function") {
          setFirmwareCode(`#include <Servo.h>\nServo gateServo;\nint lastBtn = HIGH;\nbool openPos = false;\n\nvoid setup() {\n  pinMode(2, INPUT);\n  gateServo.attach(9);\n}\n\nvoid loop() {\n  int btn = digitalRead(2);\n  if (lastBtn == HIGH && btn == LOW) {\n    openPos = !openPos;\n  }\n  lastBtn = btn;\n  if (openPos) { gateServo.write(140); } else { gateServo.write(30); }\n  delay(25);\n}`);
        }
      }
    }
  }, [modelMap]);

  function loadDemoAutonomousRig() {
    const getM = (id) => modelMap.get(id);
    const uno = getM("mcu.arduino_uno");
    const us = getM("sensor.ultrasonic_hcsr04");
    const ldr = getM("sensor.ldr");
    const dht = getM("sensor.dht22");
    const mL = getM("actuator.dc_motor");
    const mR = getM("actuator.dc_motor");
    const led = getM("semiconductor.led");
    const gnd = getM("reference.electrical_ground");
    if (!uno || !gnd) return;

    const mk = (m, id, pos, params = {}) => ({
      id,
      model_id: m.id,
      model_version: m.version,
      name: m.name,
      parameters: { ...Object.fromEntries((m.parameters || []).filter((p) => p.default !== null).map((p) => [p.id, p.default])), ...params },
      ports: (m.ports || []).map((p) => ({ id: p.id, name: p.name, domain: p.domain, interface: p.interface, direction: p.direction, properties: p.properties || {} })),
      initial_state: {},
      position: pos,
    });

    const firmware = `void setup() {
  Serial.begin(9600);
  pinMode(7, OUTPUT);
  pinMode(8, INPUT);
  pinMode(5, OUTPUT);
  pinMode(6, OUTPUT);
  pinMode(13, OUTPUT);
}

void loop() {
  digitalWrite(7, HIGH);
  delayMicroseconds(10);
  digitalWrite(7, LOW);
  long dur = pulseIn(8, HIGH, 25000);
  int dist = dur * 0.034 / 2;
  int lightVal = analogRead(A0);
  Serial.println("Dist=" + String(dist) + "cm LuxADC=" + String(lightVal));
  if (dist > 0 && dist < 45) {
    analogWrite(5, 220);
    analogWrite(6, 0);
    digitalWrite(13, HIGH);
  } else {
    analogWrite(5, 190);
    analogWrite(6, 190);
    digitalWrite(13, lightVal < 400 ? HIGH : LOW);
  }
  delay(10);
}`;

    const comps = [
      mk(uno, "MCU_RIG", { x: 240, y: 180 }, { firmware }),
      mk(gnd, "GND_RIG", { x: 240, y: 440 }),
    ];
    const conns = [
      { id: "WR1", endpoints: [{ kind: "port", component_id: "MCU_RIG", port_id: "ground" }, { kind: "port", component_id: "GND_RIG", port_id: "ground" }], domain: "electrical", properties: { color: "#64748b" } },
    ];

    if (us) {
      comps.push(mk(us, "SONAR1", { x: 560, y: 120 }, { distance_cm: 100 }));
      conns.push(
        { id: "WR2", endpoints: [{ kind: "port", component_id: "MCU_RIG", port_id: "5v" }, { kind: "port", component_id: "SONAR1", port_id: "vcc" }], domain: "electrical", properties: { color: "#ef4444" } },
        { id: "WR3", endpoints: [{ kind: "port", component_id: "MCU_RIG", port_id: "ground" }, { kind: "port", component_id: "SONAR1", port_id: "ground" }], domain: "electrical", properties: { color: "#64748b" } },
        { id: "WR4", endpoints: [{ kind: "port", component_id: "MCU_RIG", port_id: "d7" }, { kind: "port", component_id: "SONAR1", port_id: "trig" }], domain: "electrical", properties: { color: "#22c55e" } },
        { id: "WR5", endpoints: [{ kind: "port", component_id: "MCU_RIG", port_id: "d8" }, { kind: "port", component_id: "SONAR1", port_id: "echo" }], domain: "electrical", properties: { color: "#38bdf8" } }
      );
    }
    if (ldr) {
      comps.push(mk(ldr, "LDR1", { x: 560, y: 260 }, { illumination: 400 }));
      conns.push(
        { id: "WR6", endpoints: [{ kind: "port", component_id: "MCU_RIG", port_id: "5v" }, { kind: "port", component_id: "LDR1", port_id: "1" }], domain: "electrical", properties: { color: "#ef4444" } },
        { id: "WR7", endpoints: [{ kind: "port", component_id: "MCU_RIG", port_id: "a0" }, { kind: "port", component_id: "LDR1", port_id: "2" }], domain: "electrical", properties: { color: "#f59e0b" } }
      );
    }
    if (dht) {
      comps.push(mk(dht, "TEMP1", { x: 560, y: 370 }, { temperature_c: 25 }));
    }
    if (mL && mR) {
      comps.push(mk(mL, "MOTOR_L", { x: 780, y: 150 }));
      comps.push(mk(mR, "MOTOR_R", { x: 780, y: 290 }));
      conns.push(
        { id: "WR8", endpoints: [{ kind: "port", component_id: "MCU_RIG", port_id: "d5" }, { kind: "port", component_id: "MOTOR_L", port_id: "positive" }], domain: "electrical", properties: { color: "#22c55e" } },
        { id: "WR9", endpoints: [{ kind: "port", component_id: "MOTOR_L", port_id: "negative" }, { kind: "port", component_id: "GND_RIG", port_id: "ground" }], domain: "electrical", properties: { color: "#64748b" } },
        { id: "WR10", endpoints: [{ kind: "port", component_id: "MCU_RIG", port_id: "d6" }, { kind: "port", component_id: "MOTOR_R", port_id: "positive" }], domain: "electrical", properties: { color: "#22c55e" } },
        { id: "WR11", endpoints: [{ kind: "port", component_id: "MOTOR_R", port_id: "negative" }, { kind: "port", component_id: "GND_RIG", port_id: "ground" }], domain: "electrical", properties: { color: "#64748b" } }
      );
    }
    if (led) {
      comps.push(mk(led, "LED_STATUS", { x: 780, y: 420 }));
      conns.push(
        { id: "WR12", endpoints: [{ kind: "port", component_id: "MCU_RIG", port_id: "d13" }, { kind: "port", component_id: "LED_STATUS", port_id: "anode" }], domain: "electrical", properties: { color: "#a855f7" } },
        { id: "WR13", endpoints: [{ kind: "port", component_id: "LED_STATUS", port_id: "cathode" }, { kind: "port", component_id: "GND_RIG", port_id: "ground" }], domain: "electrical", properties: { color: "#64748b" } }
      );
    }

    updateExperiment({
      ...experiment,
      name: "Autonomous Multi-Sensor Rig",
      components: comps,
      connections: conns,
    });
  }

  useEffect(() => {
    if (!isRunning) return undefined;
    const interval = setInterval(async () => {
      setSimTick((t) => t + 1);

      const injectedComps = (experiment.components || []).map((c) => {
        const mid = c.model_id || "";
        const nextParams = { ...(c.parameters || {}) };
        if (mid.includes("ultrasonic") || mid === "sensor.distance") {
          nextParams.distance_cm = computedField.distance_cm;
        }
        if (mid.includes("ldr") || mid === "sensor.light" || mid.includes("solar")) {
          nextParams.illumination = computedField.lux;
          nextParams.lux = computedField.lux;
          nextParams.irradiance_wm2 = Math.min(1200, computedField.lux);
        }
        if (mid.includes("dht22") || mid.includes("thermistor") || mid === "sensor.temperature") {
          nextParams.temperature_c = computedField.temperature_c;
        }
        if (mid.includes("gas")) {
          nextParams.gas_ppm = computedField.gas_ppm;
        }
        if (mid.includes("soil")) {
          nextParams.moisture_pct = computedField.moisture_pct;
        }
        if (mid.includes("mpu6050")) {
          nextParams.accel_x_g = Number((Math.sin((computedField.pitch_deg * Math.PI) / 180)).toFixed(3));
        }
        return { ...c, parameters: nextParams };
      });

      let leftV = 0;
      let rightV = 0;
      let ledActive = false;
      let buzzerActive = false;
      let serialLines = [];

      if (injectedComps.length > 0 && !backendBusyRef.current) {
        backendBusyRef.current = true;
        try {
          const resp = await api("/api/simulate", {
            method: "POST",
            body: JSON.stringify({
              experiment: { ...experiment, components: injectedComps },
              analysis_type: "dc_operating_point",
              analysis_settings: {},
            }),
          });
          const resObj = resp?.result || {};
          const meas = resObj.measurements || [];
          const mcuTel = resObj.metadata?.mcu_telemetry || {};
          const compStates = resObj.metadata?.component_states || {};

          const motors = injectedComps.filter((c) => c.model_id === "actuator.dc_motor");
          if (motors[0]) {
            const m0 = meas.find((m) => m.name === `component_voltage:${motors[0].id}`);
            leftV = m0 ? Number(m0.value) : 0;
          }
          if (motors[1]) {
            const m1 = meas.find((m) => m.name === `component_voltage:${motors[1].id}`);
            rightV = m1 ? Number(m1.value) : leftV;
          } else if (motors.length === 1) {
            rightV = leftV;
          }

          for (const st of Object.values(compStates)) {
            if (st?.kind === "led" && st?.on) ledActive = true;
            if (st?.kind === "buzzer" && st?.active) buzzerActive = true;
          }
          for (const tel of Object.values(mcuTel)) {
            if (Array.isArray(tel?.serial_lines)) {
              serialLines = tel.serial_lines.slice(-4).map((l) => l.text);
            }
          }

          setLiveTelemetry((prev) => ({
            ...prev,
            leftMotorV: Number(leftV.toFixed(2)),
            rightMotorV: Number(rightV.toFixed(2)),
            ledOn: ledActive,
            buzzerOn: buzzerActive,
            serialLog: serialLines.length ? serialLines : prev.serialLog,
          }));
        } catch (_) {
        } finally {
          backendBusyRef.current = false;
        }
      }

      if (!draggingItem || draggingItem.kind !== "rig") {
        setRigPose((prev) => {
          let { x, y, angle } = prev;
          if (scenario.stageKind === "sideview") {
            const thrust = (Math.abs(leftV) + Math.abs(rightV)) * 0.5;
            const lift = thrust > 0.2 ? (thrust - 2.4) * 2.2 : 0;
            const ny = Math.max(55, Math.min(STAGE_H - 70, y - lift));
            const nx = Math.max(70, Math.min(STAGE_W - 70, x + computedField.wind_mps * 0.6));
            const npitch = Math.max(-25, Math.min(25, computedField.wind_mps * 4.5));
            return { ...prev, x: nx, y: ny, pitch: npitch };
          }

          const vForward = ((leftV + rightV) * 0.5) * 1.15;
          const turnRate = (leftV - rightV) * 2.4;
          if (Math.abs(vForward) > 0.05 || Math.abs(turnRate) > 0.05) {
            const nextAngle = (angle + turnRate + 360) % 360;
            const rad = (nextAngle * Math.PI) / 180;
            const candX = Math.max(55, Math.min(STAGE_W - 55, x + Math.cos(rad) * vForward));
            const candY = Math.max(55, Math.min(STAGE_H - 55, y + Math.sin(rad) * vForward));

            const hitWall = scenario.walls.some(
              (w) => candX + 26 >= w.x && candX - 26 <= w.x + w.w && candY + 26 >= w.y && candY - 26 <= w.y + w.h
            );
            if (!hitWall) {
              x = candX;
              y = candY;
            }
            angle = nextAngle;
          }

          const distGoal = Math.hypot(x - scenario.target.x, y - scenario.target.y);
          if (distGoal <= scenario.target.r + 22) {
            setLiveTelemetry((t) => (t.missionStatus === "PASSED" ? t : { ...t, missionStatus: "PASSED" }));
          }
          return { ...prev, x, y, angle };
        });
      }
    }, 220);

    return () => clearInterval(interval);
  }, [isRunning, experiment, computedField, scenario, draggingItem]);

  function stageCoords(e) {
    const svg = stageRef.current;
    if (!svg) return { x: 0, y: 0 };
    const rect = svg.getBoundingClientRect();
    return {
      x: ((e.clientX - rect.left) / rect.width) * STAGE_W,
      y: ((e.clientY - rect.top) / rect.height) * STAGE_H,
    };
  }

  function handleStagePointerMove(e) {
    if (!draggingItem) return;
    const pt = stageCoords(e);
    if (draggingItem.kind === "rig") {
      setRigPose((prev) => ({
        ...prev,
        x: Math.max(55, Math.min(STAGE_W - 55, pt.x - draggingItem.offsetX)),
        y: Math.max(55, Math.min(STAGE_H - 55, pt.y - draggingItem.offsetY)),
      }));
    } else if (draggingItem.kind === "prop") {
      setScenario((sc) => ({
        ...sc,
        props: sc.props.map((p) =>
          p.id === draggingItem.id
            ? { ...p, x: Math.max(40, Math.min(STAGE_W - 40, pt.x - draggingItem.offsetX)), y: Math.max(40, Math.min(STAGE_H - 40, pt.y - draggingItem.offsetY)) }
            : p
        ),
      }));
    } else if (draggingItem.kind === "wall") {
      setScenario((sc) => ({
        ...sc,
        walls: sc.walls.map((w) =>
          w.id === draggingItem.id
            ? { ...w, x: Math.max(20, Math.min(STAGE_W - w.w - 20, pt.x - draggingItem.offsetX)), y: Math.max(20, Math.min(STAGE_H - w.h - 20, pt.y - draggingItem.offsetY)) }
            : w
        ),
      }));
    } else if (draggingItem.kind === "target") {
      setScenario((sc) => ({
        ...sc,
        target: {
          ...sc.target,
          x: Math.max(45, Math.min(STAGE_W - 45, pt.x - draggingItem.offsetX)),
          y: Math.max(45, Math.min(STAGE_H - 45, pt.y - draggingItem.offsetY)),
        },
      }));
    }
  }

  function addSandboxProp(type) {
    const id = `${type}_${Date.now().toString().slice(-5)}`;
    if (type === "wall") {
      setScenario((sc) => ({
        ...sc,
        walls: [...sc.walls, { id, x: STAGE_W / 2 - 70, y: STAGE_H / 2 - 14, w: 140, h: 28 }],
      }));
      return;
    }
    const labels = {
      spotlight: "Custom Spotlight (+900 lux)",
      heater: "Custom Heat Source (90°C)",
      wind: "Crosswind Fan (+2.5 m/s)",
      gas: "Gas / Smoke Cloud (800 PPM)",
      moisture: "Wet Zone (85% Moisture)",
    };
    const intensities = { spotlight: 900, heater: 90, wind: 2.5, gas: 800, moisture: 85 };
    setScenario((sc) => ({
      ...sc,
      props: [
        ...sc.props,
        {
          id,
          type,
          label: labels[type] || type,
          x: Math.round(STAGE_W * 0.62),
          y: Math.round(STAGE_H * 0.48),
          radius: 190,
          intensity: intensities[type] || 100,
        },
      ],
    }));
  }

  function exportCustomScenario() {
    const blob = new Blob([JSON.stringify(scenario, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `mgixlab-testbench-${scenario.number}.json`;
    a.click();
    URL.revokeObjectURL(url);
  }

  const rigComponents = experiment.components || [];
  const sonarBeamPx = Math.min(540, Math.max(24, liveSensors.distance_cm * 2));

  return (
    <div className="tb-fullscreen">
      {/* MGIX_PORTAL_RETURN_BANNER */}
      {typeof window !== "undefined" && new URLSearchParams(window.location.search).get("portal") && (
        <div
          style={{
            position: "fixed",
            bottom: "14px",
            right: "14px",
            zIndex: 9999,
            display: "inline-flex",
            alignItems: "center",
            gap: "10px",
            padding: "7px 13px",
            borderRadius: "999px",
            background: "rgba(15, 23, 42, 0.92)",
            border: "1px solid rgba(56, 189, 248, 0.45)",
            color: "#e2e8f0",
            fontSize: "12px",
            fontFamily: "Inter, sans-serif",
            boxShadow: "0 10px 28px rgba(0, 0, 0, 0.45)",
          }}
        >
          {new URLSearchParams(window.location.search).get("engineer") && (
            <span style={{ color: "#38bdf8", fontWeight: 700 }}>
              ● {new URLSearchParams(window.location.search).get("engineer")}
            </span>
          )}
          <a
            href={new URLSearchParams(window.location.search).get("portal")}
            style={{
              color: "#f8fafc",
              textDecoration: "none",
              fontWeight: 600,
              padding: "3px 8px",
              borderRadius: "999px",
              background: "rgba(56, 189, 248, 0.18)",
            }}
          >
            ← Portal
          </a>
        </div>
      )}

      <div className="tb-topbar">
        <div className="tb-title-cluster">
          <span className="tb-badge">VIRTUAL HARDWARE-IN-THE-LOOP LAB</span>
          <strong>
            {scenario.icon} {scenario.code} — {scenario.title}
          </strong>
        </div>

        <div className="tb-controls-cluster">
          <button
            type="button"
            className={`studio-btn ${isRunning ? "toggle active" : "run-cta"}`}
            onClick={() => setIsRunning((r) => !r)}
          >
            {isRunning ? "⏸ Pause Physics" : "▶ Resume Physics"}
          </button>

          <button type="button" className="studio-btn ghost" onClick={() => loadScenario(scenarioNum)}>
            ↺ Reset Rig
          </button>

          <button
            type="button"
            className="studio-btn ghost"
            onClick={() => loadScenario(Math.floor(Math.random() * TOTAL_SCENARIOS) + 1)}
          >
            🎲 Random (1–5000)
          </button>

          <button type="button" className="studio-btn ghost" onClick={loadDemoAutonomousRig}>
            ⚡ Load Testable Rig
          </button>

          <button type="button" className="studio-btn ghost" onClick={exportCustomScenario}>
            💾 Export Bench JSON
          </button>
        </div>
      </div>

      <div className="tb-body">
        <aside className="tb-sidebar-left">
          <div className="tb-panel-head">
            <span>TEST ENVIRONMENTS ({TOTAL_SCENARIOS.toLocaleString()})</span>
            <small>Select or type #0001–#5000</small>
          </div>

          <div className="tb-search-wrap">
            <input
              value={scenarioQuery}
              onChange={(e) => setScenarioQuery(e.target.value)}
              placeholder="Search maze, drone, heat, #2450..."
            />
          </div>

          <div className="tb-domain-pills">
            <button type="button" className={domainFilter === "all" ? "active" : ""} onClick={() => setDomainFilter("all")}>
              All (5,000)
            </button>
            {TEST_DOMAINS.map((d) => (
              <button
                key={d.id}
                type="button"
                className={domainFilter === d.id ? "active" : ""}
                onClick={() => setDomainFilter(d.id)}
              >
                {d.icon} {d.short}
              </button>
            ))}
          </div>

          <div className="tb-scenario-list">
            {matchingScenarios.map((sc) => (
              <button
                key={sc.number}
                type="button"
                className={`tb-sc-item ${sc.number === scenarioNum ? "active" : ""}`}
                onClick={() => loadScenario(sc.number)}
              >
                <div className="tb-sc-top">
                  <span className="tb-sc-code">{sc.code}</span>
                  <small>{sc.domainShort}</small>
                </div>
                <strong>{sc.title}</strong>
              </button>
            ))}
          </div>
        </aside>

        <main className="tb-stage-wrap">
          <div className="tb-mission-bar">
            <div>
              <b>MISSION:</b> {scenario.goal}
            </div>
            <div className="tb-prop-palette">
              <span>+ Add to World:</span>
              <button type="button" onClick={() => addSandboxProp("wall")}>🧱 Wall</button>
              <button type="button" onClick={() => addSandboxProp("spotlight")}>🔦 Spotlight</button>
              <button type="button" onClick={() => addSandboxProp("heater")}>🔥 Heat Zone</button>
              <button type="button" onClick={() => addSandboxProp("wind")}>💨 Wind</button>
              <button type="button" onClick={() => addSandboxProp("gas")}>☁️ Gas</button>
              <button type="button" onClick={() => addSandboxProp("moisture")}>💧 Moisture</button>
            </div>
          </div>

          <svg
            ref={stageRef}
            viewBox={`0 0 ${STAGE_W} ${STAGE_H}`}
            className="tb-stage-svg"
            onPointerMove={handleStagePointerMove}
            onPointerUp={() => setDraggingItem(null)}
            onPointerLeave={() => setDraggingItem(null)}
          >
            <defs>
              <pattern id="tb-grid" width="40" height="40" patternUnits="userSpaceOnUse">
                <path d="M 40 0 L 0 0 0 40" fill="none" stroke="#18263a" strokeWidth="1" />
              </pattern>
              <radialGradient id="grad-spotlight">
                <stop offset="0%" stopColor="#facc15" stopOpacity="0.45" />
                <stop offset="100%" stopColor="#facc15" stopOpacity="0.0" />
              </radialGradient>
              <radialGradient id="grad-heater">
                <stop offset="0%" stopColor="#ef4444" stopOpacity="0.42" />
                <stop offset="100%" stopColor="#ef4444" stopOpacity="0.0" />
              </radialGradient>
              <radialGradient id="grad-wind">
                <stop offset="0%" stopColor="#38bdf8" stopOpacity="0.35" />
                <stop offset="100%" stopColor="#38bdf8" stopOpacity="0.0" />
              </radialGradient>
              <radialGradient id="grad-gas">
                <stop offset="0%" stopColor="#a855f7" stopOpacity="0.4" />
                <stop offset="100%" stopColor="#a855f7" stopOpacity="0.0" />
              </radialGradient>
              <radialGradient id="grad-moisture">
                <stop offset="0%" stopColor="#10b981" stopOpacity="0.4" />
                <stop offset="100%" stopColor="#10b981" stopOpacity="0.0" />
              </radialGradient>
            </defs>

            <rect width={STAGE_W} height={STAGE_H} fill="#08101c" />
            <rect width={STAGE_W} height={STAGE_H} fill="url(#tb-grid)" />
            <rect x="12" y="12" width={STAGE_W - 24} height={STAGE_H - 24} rx="14" fill="none" stroke="#273b56" strokeWidth="3" />

            {scenario.stageKind === "sideview" && (
              <g>
                <rect x="14" y={STAGE_H - 60} width={STAGE_W - 28} height="46" fill="#132238" />
                <line x1="14" y1={STAGE_H - 60} x2={STAGE_W - 14} y2={STAGE_H - 60} stroke="#38bdf8" strokeWidth="2" strokeDasharray="8 6" />
                <text x="30" y={STAGE_H - 32} fill="#7dd3fc" fontSize="11" fontFamily="monospace">GROUND LAUNCH PAD (0.0 m)</text>
              </g>
            )}

            {scenario.props.map((p) => {
              if (p.type === "line_track") {
                return (
                  <g key={p.id}>
                    <rect x={p.x} y={p.y} width={p.w} height={p.h} rx="90" fill="none" stroke="#f8fafc" strokeWidth="22" opacity="0.9" />
                    <rect x={p.x} y={p.y} width={p.w} height={p.h} rx="90" fill="none" stroke="#0f172a" strokeWidth="12" strokeDasharray="24 10" />
                  </g>
                );
              }
              const gradMap = {
                spotlight: "url(#grad-spotlight)",
                heater: "url(#grad-heater)",
                wind: "url(#grad-wind)",
                gas: "url(#grad-gas)",
                moisture: "url(#grad-moisture)",
              };
              const strokeMap = {
                spotlight: "#facc15",
                heater: "#ef4444",
                wind: "#38bdf8",
                gas: "#a855f7",
                moisture: "#10b981",
              };
              return (
                <g
                  key={p.id}
                  style={{ cursor: "grab" }}
                  onPointerDown={(e) => {
                    e.stopPropagation();
                    const pt = stageCoords(e);
                    setDraggingItem({ kind: "prop", id: p.id, offsetX: pt.x - p.x, offsetY: pt.y - p.y });
                  }}
                >
                  <circle cx={p.x} cy={p.y} r={p.radius || 180} fill={gradMap[p.type] || "url(#grad-spotlight)"} />
                  <circle cx={p.x} cy={p.y} r="24" fill="#0f172a" stroke={strokeMap[p.type] || "#facc15"} strokeWidth="2" />
                  <text x={p.x} y={p.y + 4} textAnchor="middle" fill="#f8fafc" fontSize="13">
                    {p.type === "spotlight" ? "☀️" : p.type === "heater" ? "🔥" : p.type === "wind" ? "💨" : p.type === "gas" ? "☁️" : "💧"}
                  </text>
                  <text x={p.x} y={p.y + 40} textAnchor="middle" fill="#cbd5e1" fontSize="11" fontWeight="600">
                    {p.label}
                  </text>
                </g>
              );
            })}

            {scenario.walls.map((w) => (
              <g
                key={w.id}
                style={{ cursor: "grab" }}
                onPointerDown={(e) => {
                  e.stopPropagation();
                  const pt = stageCoords(e);
                  setDraggingItem({ kind: "wall", id: w.id, offsetX: pt.x - w.x, offsetY: pt.y - w.y });
                }}
              >
                <rect x={w.x} y={w.y} width={w.w} height={w.h} rx="6" fill="#1e293b" stroke="#64748b" strokeWidth="2" />
              </g>
            ))}

            <g
              style={{ cursor: "grab" }}
              onPointerDown={(e) => {
                e.stopPropagation();
                const pt = stageCoords(e);
                setDraggingItem({ kind: "target", offsetX: pt.x - scenario.target.x, offsetY: pt.y - scenario.target.y });
              }}
            >
              <circle cx={scenario.target.x} cy={scenario.target.y} r={scenario.target.r} fill="rgba(34, 197, 94, 0.14)" stroke="#22c55e" strokeWidth="2.5" strokeDasharray="6 4" />
              <circle cx={scenario.target.x} cy={scenario.target.y} r="10" fill="#22c55e" />
              <text x={scenario.target.x} y={scenario.target.y - scenario.target.r - 8} textAnchor="middle" fill="#4ade80" fontSize="11" fontWeight="700">
                TARGET GOAL
              </text>
            </g>

            {/* UNIFIED SOLID ASSEMBLY ("ONE SOLID THING") */}
            <g
              transform={`translate(${rigPose.x} ${rigPose.y}) rotate(${scenario.stageKind === "sideview" ? rigPose.pitch : rigPose.angle})`}
              style={{ cursor: draggingItem?.kind === "rig" ? "grabbing" : "grab" }}
              onPointerDown={(e) => {
                e.stopPropagation();
                const pt = stageCoords(e);
                setDraggingItem({ kind: "rig", offsetX: pt.x - rigPose.x, offsetY: pt.y - rigPose.y });
              }}
            >
              <polygon
                points={`48,0 ${48 + sonarBeamPx},-36 ${48 + sonarBeamPx},36`}
                fill="rgba(56, 189, 248, 0.12)"
                stroke="rgba(56, 189, 248, 0.45)"
                strokeWidth="1.2"
                strokeDasharray="4 4"
              />
              <text x={56 + Math.min(180, sonarBeamPx * 0.45)} y="-6" fill="#7dd3fc" fontSize="10" fontFamily="monospace">
                {liveSensors.distance_cm} cm
              </text>

              <rect
                x="-58"
                y="-44"
                width="116"
                height="88"
                rx="16"
                fill="#0f172a"
                stroke={liveTelemetry.missionStatus === "PASSED" ? "#22c55e" : "#38bdf8"}
                strokeWidth="3"
              />
              <rect x="-42" y="-52" width="38" height="8" rx="3" fill={Math.abs(liveTelemetry.leftMotorV) > 0.2 ? "#22c55e" : "#475569"} />
              <rect x="-42" y="44" width="38" height="8" rx="3" fill={Math.abs(liveTelemetry.rightMotorV) > 0.2 ? "#22c55e" : "#475569"} />
              <polygon points="58,-12 72,0 58,12" fill="#38bdf8" />

              {rigComponents.length === 0 ? (
                <text x="0" y="4" textAnchor="middle" fill="#94a3b8" fontSize="10" fontWeight="700">
                  EMPTY RIG
                </text>
              ) : (
                <g transform="translate(-44 -30)">
                  {rigComponents.slice(0, 6).map((c, idx) => {
                    const col = idx % 3;
                    const row = Math.floor(idx / 3);
                    const spec = getVisualSpec(c.model_id);
                    return (
                      <g key={c.id} transform={`translate(${col * 30} ${row * 30})`}>
                        {spec ? (
                          <g transform="scale(0.18)">
                            <TinkercadComponentSprite component={c} active={false} isSimulating={true} />
                          </g>
                        ) : (
                          <rect x="2" y="2" width="24" height="24" rx="4" fill="#1e293b" stroke="#60a5fa" strokeWidth="1" />
                        )}
                      </g>
                    );
                  })}
                </g>
              )}

              {liveTelemetry.ledOn && <circle cx="38" cy="-28" r="7" fill="#22c55e" stroke="#bbf7d0" strokeWidth="2" />}
              {liveTelemetry.buzzerOn && <circle cx="38" cy="28" r="8" fill="none" stroke="#f59e0b" strokeWidth="2" strokeDasharray="3 2" />}
            </g>

            <g transform={`translate(${rigPose.x} ${rigPose.y - 62})`} pointerEvents="none">
              <rect x="-86" y="-14" width="172" height="20" rx="6" fill="rgba(9, 16, 26, 0.88)" stroke="#38bdf8" strokeWidth="1" />
              <text x="0" y="0" textAnchor="middle" fill="#e0f2fe" fontSize="10" fontWeight="700">
                UNIFIED RIG ({rigComponents.length} parts · Drag as 1)
              </text>
            </g>
          </svg>
        </main>

        <aside className="tb-sidebar-right">
          <div className="tb-panel-head">
            <span>LIVE WORLD & RIG TELEMETRY</span>
            <small>{liveTelemetry.missionStatus === "PASSED" ? "✅ GOAL REACHED" : `Tick #${simTick}`}</small>
          </div>

          <div className="tb-right-scroll">
            <div className="tb-card">
              <h4>Unified Assembly Status</h4>
              <p className="tb-hint">
                All <b>{rigComponents.length}</b> components from your schematic are welded into <b>1 solid rig</b>. Drag the rig or environmental zones directly on the arena!
              </p>
              {rigComponents.length === 0 && (
                <button type="button" className="studio-btn run-cta" style={{ width: "100%", marginTop: "8px" }} onClick={loadDemoAutonomousRig}>
                  ⚡ Load Demo Robot / Sensor Rig
                </button>
              )}
            </div>

            <div className="tb-card">
              <h4>Live Sensor Inputs (World → Circuit)</h4>
              <div className="tb-kpi-grid">
                <div className="tb-kpi"><small>Ultrasonic Dist</small><strong>{liveSensors.distance_cm} cm</strong></div>
                <div className="tb-kpi"><small>Ambient Light</small><strong>{liveSensors.lux} lux</strong></div>
                <div className="tb-kpi"><small>Temperature</small><strong>{liveSensors.temperature_c} °C</strong></div>
                <div className="tb-kpi"><small>Gas / Smoke</small><strong>{liveSensors.gas_ppm} PPM</strong></div>
                <div className="tb-kpi"><small>Soil Moisture</small><strong>{liveSensors.moisture_pct} %</strong></div>
                <div className="tb-kpi"><small>Wind / Tilt</small><strong>{liveSensors.wind_mps} m/s</strong></div>
              </div>
            </div>

            <div className="tb-card">
              <h4>Manual Environment Overrides</h4>
              <label className="tb-slider-row">
                <span>Sun / Ambient Light ({liveSensors.lux} lux)</span>
                <input type="range" min="0" max="1200" value={liveSensors.lux} onChange={(e) => setEnvOverrides((o) => ({ ...o, ambientLux: Number(e.target.value) }))} />
              </label>
              <label className="tb-slider-row">
                <span>Chamber Temp ({liveSensors.temperature_c} °C)</span>
                <input type="range" min="-10" max="110" value={liveSensors.temperature_c} onChange={(e) => setEnvOverrides((o) => ({ ...o, ambientTempC: Number(e.target.value) }))} />
              </label>
              <label className="tb-slider-row">
                <span>Gas / Smoke ({liveSensors.gas_ppm} PPM)</span>
                <input type="range" min="0" max="1000" value={liveSensors.gas_ppm} onChange={(e) => setEnvOverrides((o) => ({ ...o, gasPpm: Number(e.target.value) }))} />
              </label>
              <label className="tb-slider-row">
                <span>Crosswind ({liveSensors.wind_mps} m/s)</span>
                <input type="range" min="-5" max="5" step="0.2" value={liveSensors.wind_mps} onChange={(e) => setEnvOverrides((o) => ({ ...o, windX: Number(e.target.value) }))} />
              </label>
            </div>

            <div className="tb-card">
              <h4>Actuator Outputs (Circuit → World)</h4>
              <div className="tb-kpi-grid">
                <div className="tb-kpi"><small>Left Drive</small><strong>{liveTelemetry.leftMotorV} V</strong></div>
                <div className="tb-kpi"><small>Right Drive</small><strong>{liveTelemetry.rightMotorV} V</strong></div>
                <div className="tb-kpi"><small>Status LED</small><strong>{liveTelemetry.ledOn ? "ON" : "OFF"}</strong></div>
                <div className="tb-kpi"><small>Buzzer</small><strong>{liveTelemetry.buzzerOn ? "ACTIVE" : "SILENT"}</strong></div>
              </div>
              {liveTelemetry.serialLog.length > 0 && (
                <pre className="tb-serial">{liveTelemetry.serialLog.join("\n")}</pre>
              )}
            </div>

            <button type="button" className="studio-btn ghost" style={{ width: "100%" }} onClick={onBackToSchematic}>
              ← Back to Schematic Wiring
            </button>
          </div>
        </aside>
      </div>
    </div>
  );
}

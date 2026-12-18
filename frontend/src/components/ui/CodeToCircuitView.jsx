import React, { useMemo, useState } from "react";
import { getCalibratedSpec } from "../../utils/portCalibration.js";

const ALIAS_TO_MODEL = {
  // Microcontrollers
  arduinomega: "mcu.arduino_mega",
  arduinomega2560: "mcu.arduino_mega",
  mega: "mcu.arduino_mega",
  mega2560: "mcu.arduino_mega",
  arduinouno: "mcu.arduino_uno",
  uno: "mcu.arduino_uno",
  esp32: "mcu.esp32_nodemcu",
  esp32s3: "mcu.esp32_s3",
  esp8266: "mcu.esp8266",
  pico: "mcu.raspberry_pi_pico",
  raspberrypipico: "mcu.raspberry_pi_pico",

  // ICs & Logic
  lm741: "ic.lm741",
  opamp: "ic.opamp",
  ne555: "ic.timer_555",
  timer555: "ic.timer_555",
  "555": "ic.timer_555",
  dflipflop: "ic.d_flipflop",
  "74hc74": "ic.d_flipflop",
  flipflop: "ic.d_flipflop",
  "74hc595": "ic.74hc595",
  shiftregister: "ic.74hc595",
  "74hc00": "ic.74hc00",
  nandgate: "ic.74hc00",
  andgate: "ic.74hc08",
  "74hc08": "ic.74hc08",
  orgate: "ic.74hc32",
  "74hc32": "ic.74hc32",
  norgate: "ic.74hc02",
  "74hc02": "ic.74hc02",
  xorgate: "ic.74hc86",
  "74hc86": "ic.74hc86",
  notgate: "ic.74hc04",
  inverter: "ic.74hc04",
  "74hc04": "ic.74hc04",
  l298n: "driver.l298n",
  motordriver: "driver.l298n",
  dac: "ic.dac",
  mcp4725: "ic.dac",
  adc: "ic.adc",
  ads1115: "ic.adc",
  ram: "ic.ram",

  // Actuators & Displays
  servo: "actuator.servo",
  sg90: "actuator.servo",
  microservo: "actuator.servo",
  dcmotor: "actuator.dc_motor",
  motor: "actuator.dc_motor",
  stepper: "actuator.stepper",
  solenoid: "actuator.solenoid",
  buzzer: "actuator.buzzer",
  piezobuzzer: "actuator.buzzer",
  relay: "switch.relay_5v",
  relay5v: "switch.relay_5v",
  oled: "display.oled_ssd1306",
  ssd1306: "display.oled_ssd1306",
  lcd: "display.lcd_16x2",
  lcd16x2: "display.lcd_16x2",

  // Passives, Sources, Inputs, Sensors
  resistor: "passive.resistor",
  capacitor: "passive.electrolytic_capacitor",
  ecap: "passive.electrolytic_capacitor",
  ceramiccap: "passive.capacitor",
  potentiometer: "passive.potentiometer",
  pot: "passive.potentiometer",
  inductor: "passive.inductor",
  led: "semiconductor.led",
  pushbutton: "switch.pushbutton",
  button: "switch.pushbutton",
  btn: "switch.pushbutton",
  keypad: "input.keypad_4x4",
  dcsupply: "source.dc_supply",
  supply: "source.dc_supply",
  battery9v: "source.dc_battery_9v",
  battery: "source.dc_battery_9v",
  clock: "source.clock",
  ultrasonic: "sensor.distance",
  photoresistor: "sensor.photoresistor",
  ldr: "sensor.photoresistor",
  temp: "sensor.temperature",
  gas: "sensor.gas_mq2",
  rgbled: "display.rgb_led",
  neopixel: "display.neopixel_ring_12",
  neopixelring: "display.neopixel_ring_12",
  cd4017: "ic.cd4017",
  decadecounter: "ic.cd4017",
  "74hc138": "ic.74hc138",
  l293d: "ic.l293d",
  a4988: "ic.a4988",
  stepperdriver: "ic.a4988",
  lm358: "ic.lm358",
  lm393: "ic.lm393",
  comparator: "ic.lm393",
  dht22: "sensor.dht22",
  mpu6050: "sensor.mpu6050",
  imu: "sensor.mpu6050",
  hcsr04: "sensor.ultrasonic_hcsr04",
  mq2: "sensor.gas_mq2",
  pir: "sensor.pir_hcsr501",
  hcsr501: "sensor.pir_hcsr501",
  thermistor: "sensor.thermistor",
  slideswitch: "switch.slide",
  switch: "switch.slide",
  npn: "semiconductor.bjt_npn",
  bjt: "semiconductor.bjt_npn",
  voltmeter: "instrument.voltmeter",
  ceramiccap: "passive.capacitor",
  encoder: "sensor.encoder",
  ammeter: "instrument.ammeter",
  zener: "semiconductor.zener_diode",
  zenerdiode: "semiconductor.zener_diode",
  schottky: "semiconductor.schottky_diode",
  bridgerectifier: "semiconductor.bridge_rectifier",
  lm7805: "ic.lm7805",
  lm317: "ic.lm317",
  fuse: "passive.glass_fuse",
  varistor: "passive.varistor_mov",
  crystal: "passive.crystal_hc49",
  tantalum: "passive.tantalum_capacitor",
  trimpot: "passive.trimmer_pot",
  reedswitch: "switch.reed_switch",
  pc817: "ic.pc817",
  optocoupler: "ic.pc817",
  tip120: "semiconductor.tip120",
  triac: "semiconductor.triac_bt136",
  bt136: "semiconductor.triac_bt136",
  tm1637: "display.tm1637",
  max7219: "display.max7219_matrix",
  ds3231: "ic.ds3231",
  rtc: "ic.ds3231",
  microsd: "interface.microsd_module",
  hx711: "sensor.hx711",
  bmp280: "sensor.bmp280",
  joystick: "sensor.joystick",
  a3144: "sensor.hall_a3144",
  hallsensor: "sensor.hall_a3144",
  leonardo: "mcu.arduino_leonardo",
  arduinoleonardo: "mcu.arduino_leonardo",
  due: "mcu.arduino_due",
  arduinodue: "mcu.arduino_due",
  nanoevery: "mcu.arduino_nano_every",
  arduinonanoevery: "mcu.arduino_nano_every",
  promini: "mcu.arduino_pro_mini",
  arduinopromini: "mcu.arduino_pro_mini",
  unor4wifi: "mcu.arduino_uno_r4_wifi",
  arduinounor4wifi: "mcu.arduino_uno_r4_wifi",
  nano33iot: "mcu.arduino_nano_33_iot",
  arduinonano33iot: "mcu.arduino_nano_33_iot",
  ttp223: "sensor.ttp223",
  touchsensor: "sensor.ttp223",
  limitswitch: "switch.limit",
  microswitch: "switch.limit",
  rockerswitch: "switch.rocker",
  rocker: "switch.rocker",
  slidepot: "passive.slide_potentiometer",
  slidepotentiometer: "passive.slide_potentiometer",
  "18650": "source.battery_18650",
  battery18650: "source.battery_18650",
  liion: "source.battery_18650",
  tb6612fng: "driver.tb6612fng",
  tb6612: "driver.tb6612fng",
  vl53l0x: "sensor.vl53l0x",
  tofsensor: "sensor.vl53l0x",
  gy271: "sensor.gy271_compass",
  hmc5883l: "sensor.gy271_compass",
  qmc5883l: "sensor.gy271_compass",
  compass: "sensor.gy271_compass",
  lipo3s: "source.lipo_3s",
  lipo: "source.lipo_3s",
  lm2596: "power.lm2596_buck",
  buckconverter: "power.lm2596_buck",
  picamera: "sensor.pi_camera",
  picam: "sensor.pi_camera",
  esp32c3: "mcu.esp32_c3_supermini",
  esp32c3supermini: "mcu.esp32_c3_supermini",
  c3supermini: "mcu.esp32_c3_supermini",
  st7735: "display.tft_st7735",
  tftst7735: "display.tft_st7735",
  tft: "display.tft_st7735",
  bldc: "actuator.bldc_motor",
  bldcmotor: "actuator.bldc_motor",
  brushlessmotor: "actuator.bldc_motor",
  wheel: "robotics.wheel",
  robotwheel: "robotics.wheel",
};

const UNIVERSAL_PIN_SYNONYMS = {
  vcc: ["vcc", "5v", "v_pos", "vdd", "power_vcc", "supply_vcc", "positive", "pos", "plus", "vplus", "14"],
  vplus: ["v_pos", "vcc", "5v", "vdd", "positive", "pos"],
  vdd: ["vcc", "vdd", "5v", "v_pos", "positive"],
  "5v": ["5v", "vcc", "vdd", "logic_vcc"],
  logicvcc: ["5v", "vcc", "vdd", "logic_vcc"],
  motorvcc: ["vms", "12v", "vcc2", "motor_vcc", "vin"],
  vms: ["vms", "12v", "vin", "vcc2"],
  gnd: ["gnd", "ground", "gnd1", "gnd2", "v_neg", "vss", "negative", "neg", "minus", "vminus", "7"],
  vminus: ["v_neg", "gnd", "ground", "negative", "neg"],
  vss: ["gnd", "vss", "ground", "negative"],

  // Op-Amp Pins
  noninverting: ["in_pos", "non_inverting", "in_plus", "plus", "in1_pos", "ina_pos", "3"],
  inpos: ["in_pos", "non_inverting", "in_plus", "in1_pos", "ina_pos"],
  inverting: ["in_neg", "inverting", "in_minus", "minus", "in1_neg", "ina_neg", "2"],
  inneg: ["in_neg", "inverting", "in_minus", "in1_neg", "ina_neg"],
  out: ["out", "output", "y", "out1", "1y", "signal"],
  output: ["out", "output", "y", "out1", "1y", "signal"],

  // 555 Timer Pins
  discharge: ["disch", "discharge", "pin7", "7"],
  disch: ["disch", "discharge", "pin7", "7"],
  threshold: ["thresh", "threshold", "pin6", "6"],
  thresh: ["thresh", "threshold", "pin6", "6"],
  trigger: ["trig", "trigger", "pin2", "2"],
  trig: ["trig", "trigger", "pin2", "2"],
  reset: ["reset", "rst", "pin4", "4"],
  control: ["ctrl", "control", "cv", "pin5", "5"],
  ctrl: ["ctrl", "control", "cv", "pin5", "5"],

  // D Flip-Flop Pins
  "1clk": ["1clk", "clk1", "clk", "clock"],
  "1d": ["1d", "d1", "d", "data"],
  "1q": ["1q", "q1", "q"],
  "1qbar": ["1q_bar", "1qbar", "q1_bar", "qbar", "q_bar"],
  "1pre": ["1pre", "pre1", "pre", "preset"],
  "1clr": ["1clr", "clr1", "clr", "clear"],
  "2clk": ["2clk", "clk2"],
  "2d": ["2d", "d2"],
  "2q": ["2q", "q2"],
  "2qbar": ["2q_bar", "2qbar", "q2_bar"],
  "2pre": ["2pre", "pre2"],
  "2clr": ["2clr", "clr2"],

  // Quad Logic Gates (74HC00 / 74HC08 / etc.)
  a: ["1a", "a1", "a", "in_a", "input_a", "in1", "1"],
  b: ["1b", "b1", "b", "in_b", "input_b", "in2", "2"],
  y: ["1y", "y1", "y", "out_y", "output_y", "out", "out1", "output", "3"],
  "1a": ["1a", "a1", "in1a", "ina1", "a"],
  "1b": ["1b", "b1", "in1b", "inb1", "b"],
  "1y": ["1y", "y1", "out1", "y"],
  "2a": ["2a", "a2", "in2a", "ina2"],
  "2b": ["2b", "b2", "in2b", "inb2"],
  "2y": ["2y", "y2", "out2"],
  "3a": ["3a", "a3", "in3a", "ina3"],
  "3b": ["3b", "b3", "in3b", "inb3"],
  "3y": ["3y", "y3", "out3"],
  "4a": ["4a", "a4", "in4a", "ina4"],
  "4b": ["4b", "b4", "in4b", "inb4"],
  "4y": ["4y", "y4", "out4"],

  // Relay, Switches & Actuators
  in: ["in", "signal", "ctrl", "control", "input", "in1"],
  signal: ["signal", "pwm", "ctrl", "in", "control"],
  com: ["com", "common", "c"],
  no: ["no", "normally_open"],
  nc: ["nc", "normally_closed"],
  positive: ["positive", "pos", "plus", "anode", "a", "1", "p1"],
  negative: ["negative", "neg", "minus", "cathode", "k", "b", "2", "p2"],
  "1": ["1", "p1", "pin1", "terminal1", "a", "positive", "anode"],
  "2": ["2", "p2", "pin2", "terminal2", "b", "negative", "cathode"],

  // LCD 16x2
  e: ["en", "e", "enable"],
  en: ["en", "e", "enable"],
  ledplus: ["led_a", "led_plus", "anode", "backlight_pos", "a"],
  ledminus: ["led_k", "led_minus", "cathode", "backlight_neg", "k"],
  leda: ["led_a", "led_plus", "anode"],
  ledk: ["led_k", "led_minus", "cathode"],
};

const COLOR_NAME_MAP = {
  red: "#ef4444",
  black: "#1e293b",
  gnd: "#1e293b",
  blue: "#3b82f6",
  green: "#22c55e",
  yellow: "#eab308",
  orange: "#f97316",
  purple: "#a855f7",
  white: "#f8fafc",
  cyan: "#06b6d4",
};

const PRESETS = [
  {
    name: "1. Complete Multi-Chip Mixed-Signal Circuit (ALL Pins Connected)",
    code: `// 1. Microcontrollers, Supplies & Passives
MEGA   = ArduinoMega
V9     = DCSupply(voltage=9)
R_LOAD = Resistor(resistance=1000)
R_DAC  = Resistor(resistance=4700)
C_DAC  = Capacitor(capacitance=0.00000047)
R_555A = Resistor(resistance=10000)
R_555B = Resistor(resistance=10000)
C_555  = Capacitor(capacitance=0.000001)
C_CTRL = Capacitor(capacitance=0.0000001)

// 2. Active ICs, Relay, Motors, Display & Controls
OP1    = LM741
T555   = NE555
FF1    = DFlipFlop
U_NAND = 74HC00
RLY1   = Relay5V
DRV1   = L298N
M1     = DCMotor
S1     = Servo
BZ1    = Buzzer
BTN1   = Pushbutton
LCD1   = LCD16x2

// 3. Power Rails & Reference Load
V9.positive -> OP1.v_pos [red]
V9.negative -> MEGA.GND [black]
R_LOAD.1 -> MEGA.5V [red]
R_LOAD.2 -> MEGA.GND [black]

// 4. PWM DAC (D8) -> RC Filter -> LM741 Unity-Gain Buffer -> Mega A0
MEGA.D8 -> R_DAC.1 [yellow]
R_DAC.2 -> OP1.in_pos [yellow]
C_DAC.positive -> OP1.in_pos [yellow]
C_DAC.negative -> MEGA.GND [black]
OP1.v_neg -> MEGA.GND [black]
OP1.in_neg -> OP1.out [cyan]
OP1.out -> MEGA.A0 [green]

// 5. NE555 Astable Oscillator (All 8 Pins Connected)
T555.vcc -> MEGA.5V [red]
T555.reset -> MEGA.5V [red]
T555.gnd -> MEGA.GND [black]
R_555A.1 -> MEGA.5V [red]
R_555A.2 -> T555.disch [orange]
R_555B.1 -> T555.disch [orange]
R_555B.2 -> T555.thresh [orange]
T555.trig -> T555.thresh [orange]
C_555.positive -> T555.thresh [orange]
C_555.negative -> MEGA.GND [black]
C_CTRL.positive -> T555.ctrl [purple]
C_CTRL.negative -> MEGA.GND [black]
T555.thresh -> MEGA.A1 [purple]
T555.out -> MEGA.D3 [blue]
T555.out -> FF1.1clk [blue]

// 6. 74HC74 Dual D Flip-Flop (All 14 Pins Connected: ÷2 & ÷4 Divider)
FF1.vcc -> MEGA.5V [red]
FF1.gnd -> MEGA.GND [black]
FF1.1pre -> MEGA.5V [red]
FF1.1clr -> MEGA.5V [red]
FF1.1d -> FF1.1q_bar [cyan]
FF1.1q -> MEGA.D22 [green]
FF1.2pre -> MEGA.5V [red]
FF1.2clr -> MEGA.5V [red]
FF1.2clk -> FF1.1q [blue]
FF1.2d -> FF1.2q_bar [cyan]
FF1.2q -> MEGA.D23 [green]

// 7. 74HC00 Quad NAND Wired as 2-Stage Hardware AND Gate (All Inputs Tied)
U_NAND.vcc -> MEGA.5V [red]
U_NAND.gnd -> MEGA.GND [black]
U_NAND.1a -> MEGA.D30 [yellow]
U_NAND.1b -> MEGA.D24 [green]
U_NAND.1y -> U_NAND.2a [cyan]
U_NAND.1y -> U_NAND.2b [cyan]
U_NAND.2y -> RLY1.in [orange]
U_NAND.3a -> MEGA.GND [black]
U_NAND.3b -> MEGA.GND [black]
U_NAND.4a -> MEGA.GND [black]
U_NAND.4b -> MEGA.GND [black]

// 8. 5V Relay + Piezo Buzzer
RLY1.vcc -> MEGA.5V [red]
RLY1.gnd -> MEGA.GND [black]
RLY1.com -> MEGA.5V [red]
RLY1.no -> BZ1.positive [orange]
BZ1.negative -> MEGA.GND [black]

// 9. Pushbutton & SG90 Servo (Single non-looping contact pair)
BTN1.a -> MEGA.D2 [blue]
BTN1.b -> MEGA.GND [black]

S1.vcc -> MEGA.5V [red]
S1.gnd -> MEGA.GND [black]
S1.signal -> MEGA.D9 [orange]

// 10. L298N Dual H-Bridge + DC Motor (Channel A Active, Channel B Grounded)
DRV1.5v -> MEGA.5V [red]
DRV1.vms -> V9.positive [red]
DRV1.gnd -> MEGA.GND [black]
DRV1.ena -> MEGA.D10 [yellow]
DRV1.in1 -> MEGA.D31 [blue]
DRV1.in2 -> MEGA.D32 [purple]
DRV1.enb -> MEGA.GND [black]
DRV1.in3 -> MEGA.GND [black]
DRV1.in4 -> MEGA.GND [black]
DRV1.out1 -> M1.positive [orange]
DRV1.out2 -> M1.negative [cyan]

// 11. LCD 16x2 (All 16 Pins Connected in 4-Bit Mode)
LCD1.vcc -> MEGA.5V [red]
LCD1.led_a -> MEGA.5V [red]
LCD1.gnd -> MEGA.GND [black]
LCD1.vo -> MEGA.GND [black]
LCD1.rw -> MEGA.GND [black]
LCD1.led_k -> MEGA.GND [black]
LCD1.d0 -> MEGA.GND [black]
LCD1.d1 -> MEGA.GND [black]
LCD1.d2 -> MEGA.GND [black]
LCD1.d3 -> MEGA.GND [black]
LCD1.rs -> MEGA.D40 [green]
LCD1.en -> MEGA.D41 [yellow]
LCD1.d4 -> MEGA.D42 [blue]
LCD1.d5 -> MEGA.D43 [purple]
LCD1.d6 -> MEGA.D44 [cyan]
LCD1.d7 -> MEGA.D45 [orange]

sketch {
#include <Servo.h>
#include <LiquidCrystal.h>

LiquidCrystal lcd;
Servo sg90;

unsigned long edges = 0;
int lastClk = LOW;
int lastBtn = HIGH;
bool armed = true;
int duty = 0;
int dir = 25;
int ang = 0;
int angDir = 5;

void setup() {
  Serial.begin(9600);
  pinMode(2, INPUT_PULLUP);
  pinMode(3, INPUT);
  pinMode(22, INPUT);
  pinMode(23, INPUT);
  pinMode(8, OUTPUT);
  pinMode(10, OUTPUT);
  pinMode(24, OUTPUT);
  pinMode(30, OUTPUT);
  pinMode(31, OUTPUT);
  pinMode(32, OUTPUT);
  sg90.attach(9);
  lcd.begin(16, 2);
}

void loop() {
  // Edge-detected Pushbutton on D2 toggles ARM / MUTE cleanly without chatter
  int btn = digitalRead(2);
  if (lastBtn == HIGH && btn == LOW) {
    armed = !armed;
  }
  lastBtn = btn;

  // D30 feeds 74HC00 AND gate input 1A; HIGH arms Relay + Buzzer, LOW mutes it
  if (armed) {
    digitalWrite(30, HIGH);
    digitalWrite(24, HIGH);
  } else {
    digitalWrite(30, LOW);
    digitalWrite(24, LOW);
  }

  // Count NE555 clock edges on D3
  int clk = digitalRead(3);
  if (lastClk == LOW && clk == HIGH) {
    edges = edges + 1;
  }
  lastClk = clk;

  // Smooth continuous SG90 Servo sweep (0 -> 180 -> 0 deg)
  ang = ang + angDir;
  if (ang >= 180) {
    ang = 180;
    angDir = -5;
  } else if (ang <= 0) {
    ang = 0;
    angDir = 5;
  }
  sg90.write(ang);

  // Ramp PWM DAC (D8) -> RC Filter -> LM741 Buffer -> Mega A0
  duty = duty + dir;
  if (duty >= 255) {
    duty = 255;
    dir = -25;
  } else if (duty <= 0) {
    duty = 0;
    dir = 25;
  }
  analogWrite(8, duty);

  int raw = analogRead(A0);
  float v = (raw * 5.0) / 1023.0;

  // Drive L298N H-Bridge + DC Motor based on LM741 buffered voltage
  if (v > 2.6) {
    digitalWrite(31, HIGH);
    digitalWrite(32, LOW);
    analogWrite(10, 210);
  } else if (v < 2.4) {
    digitalWrite(31, LOW);
    digitalWrite(32, HIGH);
    analogWrite(10, 210);
  } else {
    analogWrite(10, 0);
  }

  int mv = (raw * 500) / 1023;
  int vWhole = mv / 100;
  int vFrac = mv % 100;

  lcd.setCursor(0, 0);
  lcd.print("V:");
  lcd.print(vWhole);
  lcd.print(".");
  if (vFrac < 10) {
    lcd.print("0");
  }
  lcd.print(vFrac);
  lcd.print(" A:");
  lcd.print(ang);
  lcd.print("   ");
  lcd.setCursor(0, 1);
  lcd.print("555:");
  lcd.print(edges);
  if (armed) {
    lcd.print(" ARM  ");
  } else {
    lcd.print(" MUTE ");
  }

  Serial.print("V=");
  Serial.print(vWhole);
  Serial.print(".");
  if (vFrac < 10) {
    Serial.print("0");
  }
  Serial.print(vFrac);
  Serial.print("V ANG=");
  Serial.print(ang);
  Serial.print(" 555=");
  Serial.print(edges);
  if (armed) {
    Serial.println(" [ARMED]");
  } else {
    Serial.println(" [MUTED]");
  }

  delay(25);
}
}`,
  },
  {
    name: "2. SG90 Servo Sweep (Quick Test)",
    code: `UNO = ArduinoUno
S1 = Servo

S1.vcc -> UNO.5V [red]
S1.gnd -> UNO.GND [black]
S1.signal -> UNO.D9 [orange]

sketch {
#include <Servo.h>
Servo myServo;

void setup() {
  myServo.attach(9);
}

void loop() {
  for (int a = 0; a <= 180; a += 15) {
    myServo.write(a);
    delay(40);
  }
  for (int a = 180; a >= 0; a -= 15) {
    myServo.write(a);
    delay(40);
  }
}
}`,
  },
  {
    name: "3. NE555 + Buzzer Astable Oscillator",
    code: `VCC = DCSupply(voltage=5)
U1  = NE555
R1  = Resistor(resistance=10000)
R2  = Resistor(resistance=47000)
C1  = Capacitor(capacitance=0.00001)
C2  = Capacitor(capacitance=0.0000001)
BZ1 = Buzzer

U1.vcc -> VCC.positive [red]
U1.reset -> VCC.positive [red]
U1.gnd -> VCC.negative [black]
R1.1 -> VCC.positive [red]
R1.2 -> U1.disch [orange]
R2.1 -> U1.disch [orange]
R2.2 -> U1.thresh [orange]
U1.trig -> U1.thresh [orange]
C1.positive -> U1.thresh [orange]
C1.negative -> VCC.negative [black]
C2.positive -> U1.ctrl [purple]
C2.negative -> VCC.negative [black]
U1.out -> BZ1.positive [blue]
BZ1.negative -> VCC.negative [black]`,
  },
];

function normKey(str) {
  return String(str || "")
    .toLowerCase()
    .replace(/[^a-z0-9]/g, "");
}

function getAllComponentPorts(modelId, getComponentSpec) {
  const portMap = new Map();
  const baseSpec = getComponentSpec ? getComponentSpec(modelId) : null;
  const calSpec = typeof getCalibratedSpec === "function" ? getCalibratedSpec(modelId) : null;

  for (const spec of [baseSpec, calSpec]) {
    if (!spec) continue;
    if (spec.ports && typeof spec.ports === "object") {
      if (Array.isArray(spec.ports)) {
        spec.ports.forEach((p) => {
          const id = p.id || p.name;
          if (id && !portMap.has(id)) portMap.set(id, p);
        });
      } else {
        Object.entries(spec.ports).forEach(([pid, p]) => {
          if (pid && !portMap.has(pid)) portMap.set(pid, p || { id: pid, label: pid });
        });
      }
    }
    if (Array.isArray(spec.pins)) {
      spec.pins.forEach((p) => {
        const id = p.id || p.portId || p.name;
        if (id && !portMap.has(id)) portMap.set(id, p);
      });
    }
  }
  return Array.from(portMap.entries());
}

function parseParamValue(raw) {
  const s = raw.trim();
  if (/^(true|false)$/i.test(s)) return s.toLowerCase() === "true";
  const unitMatch = s.match(/^([+-]?\d*\.?\d+(?:e[+-]?\d+)?)\s*(k|kohm|m|mohm|u|uf|n|nf|p|pf|v|hz)?$/i);
  if (unitMatch) {
    let val = parseFloat(unitMatch[1]);
    const u = (unitMatch[2] || "").toLowerCase();
    if (u === "k" || u === "kohm") val *= 1e3;
    else if (u === "mohm") val *= 1e6;
    else if (u === "m") val *= 1e-3;
    else if (u === "u" || u === "uf") val *= 1e-6;
    else if (u === "n" || u === "nf") val *= 1e-9;
    else if (u === "p" || u === "pf") val *= 1e-12;
    return val;
  }
  return s.replace(/^["']|["']$/g, "");
}

function resolveModelId(rawType, modules) {
  const key = normKey(rawType);
  if (!key) return null;

  if (ALIAS_TO_MODEL[key]) {
    const mapped = ALIAS_TO_MODEL[key];
    if (modules.some((m) => m.id === mapped)) return mapped;
  }

  for (const mod of modules) {
    if (normKey(mod.id) === key || normKey(mod.label) === key) return mod.id;
    const suffix = (mod.id || "").split(".").pop();
    if (normKey(suffix) === key) return mod.id;
  }

  const tokens = rawType
    .replace(/([a-z])([A-Z])/g, "$1 $2")
    .split(/[^a-zA-Z0-9]+/)
    .map((t) => t.toLowerCase())
    .filter((t) => t.length >= 2 && t !== "gate" && t !== "chip" && t !== "ic");
  if (tokens.length > 0) {
    const tokenMatch = modules.find((mod) => {
      const hay = `${normKey(mod.id)} ${normKey(mod.label)}`;
      if (tokens.includes("and") && !tokens.includes("nand") && hay.includes("nand")) return false;
      if (tokens.includes("or") && !tokens.includes("nor") && !tokens.includes("xor") && (hay.includes("nor") || hay.includes("xor"))) return false;
      return tokens.every((t) => hay.includes(t));
    });
    if (tokenMatch) return tokenMatch.id;
  }

  for (const mod of modules) {
    const hay = `${normKey(mod.id)} ${normKey(mod.label)}`;
    if (key.includes("and") && !key.includes("nand") && hay.includes("nand")) continue;
    if (normKey(mod.id).includes(key) || normKey(mod.label).includes(key)) return mod.id;
  }
  return null;
}

function resolvePortId(modelId, rawPin, getComponentSpec) {
  const entries = getAllComponentPorts(modelId, getComponentSpec);
  if (entries.length === 0) return null;

  const target = normKey(rawPin);

  // 1. Direct exact match against port ID or label
  for (const [pid, p] of entries) {
    if (normKey(pid) === target || normKey(p?.label) === target || normKey(p?.name) === target) {
      return pid;
    }
  }

  // 2. Universal synonym expansion
  const synList = UNIVERSAL_PIN_SYNONYMS[target] || [target];
  for (const syn of synList) {
    const normSyn = normKey(syn);
    for (const [pid, p] of entries) {
      if (normKey(pid) === normSyn || normKey(p?.label) === normSyn || normKey(p?.name) === normSyn) {
        return pid;
      }
    }
  }

  // 3. MCU digital pin shorthand ("9" -> "D9")
  if (/^\d+$/.test(target)) {
    const dPin = `d${target}`;
    for (const [pid] of entries) {
      if (normKey(pid) === dPin) return pid;
    }
  }

  // 4. Token-overlap / substring match (only >= 2 chars)
  if (target.length >= 2) {
    for (const [pid, p] of entries) {
      const nPid = normKey(pid);
      const nLbl = normKey(p?.label || p?.name || "");
      if (nPid.includes(target) || (nLbl && nLbl.includes(target))) return pid;
    }
  }

  return null;
}

function extractSketchBlocks(text) {
  const blocks = [];
  const headerRe = /\bsketch(?:\s*\(([^)]*)\))?\s*\{/gi;
  let searchFrom = 0;

  while (searchFrom < text.length) {
    headerRe.lastIndex = searchFrom;
    const m = headerRe.exec(text);
    if (!m) break;

    const startIdx = m.index;
    const openBraceIdx = m.index + m[0].length - 1;
    const rawTargets = (m[1] || "")
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);

    let depth = 0;
    let i = openBraceIdx;
    let inStr = null;
    let inLineComment = false;
    let inBlockComment = false;
    let endIdx = -1;

    while (i < text.length) {
      const ch = text[i];
      const next = text[i + 1] || "";

      if (inLineComment) {
        if (ch === "\n") inLineComment = false;
        i += 1;
        continue;
      }
      if (inBlockComment) {
        if (ch === "*" && next === "/") {
          inBlockComment = false;
          i += 2;
          continue;
        }
        i += 1;
        continue;
      }
      if (inStr) {
        if (ch === "\\") {
          i += 2;
          continue;
        }
        if (ch === inStr) inStr = null;
        i += 1;
        continue;
      }

      if (ch === "/" && next === "/") {
        inLineComment = true;
        i += 2;
        continue;
      }
      if (ch === "/" && next === "*") {
        inBlockComment = true;
        i += 2;
        continue;
      }
      if (ch === '"' || ch === "'") {
        inStr = ch;
        i += 1;
        continue;
      }

      if (ch === "{") depth += 1;
      else if (ch === "}") {
        depth -= 1;
        if (depth === 0) {
          endIdx = i + 1;
          break;
        }
      }
      i += 1;
    }

    if (endIdx === -1) {
      blocks.push({
        startIdx,
        endIdx: text.length,
        targets: rawTargets,
        code: text.slice(openBraceIdx + 1).trim(),
        unclosed: true,
      });
      break;
    }

    blocks.push({
      startIdx,
      endIdx,
      targets: rawTargets,
      code: text.slice(openBraceIdx + 1, endIdx - 1).trim(),
      unclosed: false,
    });
    searchFrom = endIdx;
  }

  let body = "";
  let cursor = 0;
  for (const b of blocks) {
    body += text.slice(cursor, b.startIdx);
    cursor = b.endIdx;
  }
  body += text.slice(cursor);

  return { body, blocks };
}

function parseDslCircuit(text, modules, getComponentSpec, getDefaultComponentParameters, wireColors) {
  const errors = [];
  const decls = [];
  const wireStmts = [];
  const { body, blocks: sketchBlocks } = extractSketchBlocks(text);
  let defaultMcuCode = null;
  const mcuCodeByAlias = new Map();
  const targetedSketchEntries = [];

  for (const blk of sketchBlocks) {
    if (blk.unclosed) {
      const lbl = blk.targets.length > 0 ? `sketch(${blk.targets.join(", ")})` : "sketch";
      errors.push(`Unclosed brace "{" in ${lbl} block.`);
    }
    if (blk.targets.length === 0) {
      defaultMcuCode = blk.code;
    } else {
      for (const targetAlias of blk.targets) {
        mcuCodeByAlias.set(targetAlias, blk.code);
        mcuCodeByAlias.set(targetAlias.toUpperCase(), blk.code);
        targetedSketchEntries.push({ alias: targetAlias, code: blk.code });
      }
    }
  }

  const lines = body.split(/\r?\n/);
  lines.forEach((rawLine, idx) => {
    const lineNo = idx + 1;
    const clean = rawLine.replace(/\/\/.*$/, "").trim();
    if (!clean || clean.startsWith("#")) return;

    const wireMatch = clean.match(
      /^([A-Za-z_][A-Za-z0-9_]*)\.([A-Za-z0-9_+\-()/ ]+?)\s*(?:->|--|==|=>)\s*([A-Za-z_][A-Za-z0-9_]*)\.([A-Za-z0-9_+\-()/ ]+?)(?:\s*\[([A-Za-z0-9#_-]+)\])?\s*;?$/
    );
    if (wireMatch) {
      wireStmts.push({
        lineNo,
        fromAlias: wireMatch[1].trim(),
        fromPin: wireMatch[2].trim(),
        toAlias: wireMatch[3].trim(),
        toPin: wireMatch[4].trim(),
        colorTag: (wireMatch[5] || "").trim().toLowerCase(),
      });
      return;
    }

    const declMatch = clean.match(
      /^([A-Za-z_][A-Za-z0-9_]*)\s*(?:=|:)\s*([A-Za-z0-9_.-]+)(?:\(([^)]*)\))?\s*;?$/
    );
    if (declMatch) {
      const alias = declMatch[1].trim();
      const rawType = declMatch[2].trim();
      const paramStr = (declMatch[3] || "").trim();
      const modelId = resolveModelId(rawType, modules);
      if (!modelId) {
        errors.push(`Line ${lineNo}: Unknown component type "${rawType}" for ${alias}. Use the Component Catalog on the right.`);
        return;
      }
      const paramOverrides = {};
      if (paramStr) {
        for (const part of paramStr.split(",")) {
          const kv = part.split("=");
          if (kv.length === 2) {
            paramOverrides[kv[0].trim()] = parseParamValue(kv[1]);
          } else if (kv[0].trim()) {
            const val = parseParamValue(kv[0]);
            if (modelId === "passive.resistor" || modelId === "passive.potentiometer") paramOverrides.resistance = val;
            else if (modelId.includes("capacitor")) paramOverrides.capacitance = val;
            else if (modelId.startsWith("source.")) paramOverrides.voltage = val;
          }
        }
      }
      decls.push({ lineNo, alias, rawType, modelId, paramOverrides });
      return;
    }

    errors.push(`Line ${lineNo}: Could not parse "${clean}". Use "ALIAS = Component" or "A.pin -> B.pin".`);
  });

  const ts = Date.now();
  const aliasMap = new Map();
  const aliasByCompId = new Map();
  let mcuCount = 0;
  let leftColCount = 0;
  let icCount = 0;
  let rightColCount = 0;

  const builtComponents = decls.map((d, i) => {
    const id = `c2c_${ts}_${i}_${d.alias}`;
    const baseParams = getDefaultComponentParameters(d.modelId);
    const params = { ...baseParams, ...d.paramOverrides };
    if (d.modelId.startsWith("mcu.")) {
      const specificCode = mcuCodeByAlias.get(d.alias) ?? mcuCodeByAlias.get(d.alias.toUpperCase());
      const resolvedCode = specificCode !== undefined ? specificCode : defaultMcuCode;
      if (resolvedCode) {
        params.firmware = resolvedCode;
      }
    }

    let x = 220;
    let y = 140;
    if (d.modelId.startsWith("mcu.")) {
      x = 410 + mcuCount * 480;
      y = 435;
      mcuCount += 1;
    } else if (d.modelId.startsWith("source.") || d.modelId.startsWith("passive.") || d.modelId.startsWith("switch.")) {
      x = 45 + (leftColCount % 2) * 150;
      y = 55 + Math.floor(leftColCount / 2) * 100;
      leftColCount += 1;
    } else if (d.modelId.startsWith("ic.") || d.modelId.startsWith("digital.") || d.modelId.startsWith("driver.")) {
      x = 395 + (icCount % 3) * 215;
      y = 50 + Math.floor(icCount / 3) * 165;
      icCount += 1;
    } else {
      x = 1060 + (rightColCount % 2) * 225;
      y = 65 + Math.floor(rightColCount / 2) * 185;
      rightColCount += 1;
    }

    const availPorts = getAllComponentPorts(d.modelId, getComponentSpec).map(([pid]) => pid);
    const compObj = {
      id,
      designator: d.alias,
      modelId: d.modelId,
      x,
      y,
      rotation: 0,
      parameters: params,
      _availPorts: availPorts,
    };
    aliasMap.set(d.alias, compObj);
    aliasByCompId.set(id, d.alias);
    return compObj;
  });

  const defaultPalette = (wireColors || []).map((c) => c.hex);
  const builtWires = [  {
    name: "4. Smart Environment & Dual-Display Telemetry Hub (22 Parts)",
    code: `// Controllers, Sensors, Dual Displays & Alarm Actuators
MEGA   = ArduinoMega
DHT    = DHT22
GAS    = MQ2
SONAR  = HCSR04
IMU    = MPU6050
OLED   = OLED
LCD1   = LCD16x2
RING   = NeoPixel
RLY1   = Relay5V
BZ1    = Buzzer
BTN1   = Pushbutton
POT1   = Potentiometer(resistance=10000)
R_GAS  = Resistor(resistance=4700)
R_LED  = Resistor(resistance=330)
LED1   = LED

// Sensor Power & Signals
DHT.vcc -> MEGA.5V [red]
DHT.gnd -> MEGA.GND [black]
DHT.data -> MEGA.D4 [green]

GAS.vcc -> MEGA.5V [red]
GAS.gnd -> MEGA.GND [black]
GAS.ao -> MEGA.A0 [orange]
R_GAS.1 -> GAS.ao [orange]
R_GAS.2 -> MEGA.GND [black]

SONAR.vcc -> MEGA.5V [red]
SONAR.gnd -> MEGA.GND [black]
SONAR.trig -> MEGA.D6 [yellow]
SONAR.echo -> MEGA.D7 [blue]

// I2C Bus: MPU6050 IMU + SSD1306 OLED
IMU.vcc -> MEGA.5V [red]
IMU.gnd -> MEGA.GND [black]
IMU.sda -> MEGA.SDA [cyan]
IMU.scl -> MEGA.SCL [purple]

OLED.vcc -> MEGA.5V [red]
OLED.gnd -> MEGA.GND [black]
OLED.sda -> MEGA.SDA [cyan]
OLED.scl -> MEGA.SCL [purple]

// 16x2 LCD Parallel Bus
LCD1.vcc -> MEGA.5V [red]
LCD1.led_a -> MEGA.5V [red]
LCD1.gnd -> MEGA.GND [black]
LCD1.vo -> MEGA.GND [black]
LCD1.rw -> MEGA.GND [black]
LCD1.led_k -> MEGA.GND [black]
LCD1.rs -> MEGA.D40 [green]
LCD1.en -> MEGA.D41 [yellow]
LCD1.d4 -> MEGA.D42 [blue]
LCD1.d5 -> MEGA.D43 [purple]
LCD1.d6 -> MEGA.D44 [cyan]
LCD1.d7 -> MEGA.D45 [orange]

// NeoPixel Ring, Potentiometer, Pushbutton, Relay & Status LED
RING.vcc -> MEGA.5V [red]
RING.gnd -> MEGA.GND [black]
RING.din -> MEGA.D5 [orange]

POT1.1 -> MEGA.5V [red]
POT1.3 -> MEGA.GND [black]
POT1.wiper -> MEGA.A1 [yellow]

BTN1.a -> MEGA.D2 [blue]
BTN1.b -> MEGA.GND [black]

RLY1.vcc -> MEGA.5V [red]
RLY1.gnd -> MEGA.GND [black]
RLY1.in -> MEGA.D24 [yellow]
RLY1.com -> MEGA.5V [red]
RLY1.no -> BZ1.positive [orange]
BZ1.negative -> MEGA.GND [black]

MEGA.D13 -> R_LED.1 [green]
R_LED.2 -> LED1.anode [green]
LED1.cathode -> MEGA.GND [black]

sketch {
#include <Wire.h>
#include <LiquidCrystal.h>
#include <Adafruit_SSD1306.h>
#include <Adafruit_NeoPixel.h>

LiquidCrystal lcd;
Adafruit_SSD1306 display(128, 64, &Wire, -1);
Adafruit_NeoPixel ring(12, 5, NEO_GRB + NEO_KHZ800);

int lastBtn = HIGH;
bool alarmArmed = true;
int cycle = 0;

void setup() {
  Serial.begin(9600);
  pinMode(2, INPUT_PULLUP);
  pinMode(4, INPUT);
  pinMode(6, OUTPUT);
  pinMode(7, INPUT);
  pinMode(13, OUTPUT);
  pinMode(24, OUTPUT);
  lcd.begin(16, 2);
  display.begin(SSD1306_SWITCHCAPVCC, 0x3C);
  ring.begin();
}

void loop() {
  int btn = digitalRead(2);
  if (lastBtn == HIGH && btn == LOW) {
    alarmArmed = !alarmArmed;
  }
  lastBtn = btn;

  int gasRaw = analogRead(A0);
  int threshRaw = analogRead(A1);
  bool alert = (gasRaw > threshRaw) || ((cycle % 20) > 14);

  digitalWrite(13, alert ? HIGH : LOW);
  digitalWrite(24, (alert && alarmArmed) ? HIGH : LOW);

  for (int i = 0; i < 12; i++) {
    if (alert) {
      ring.setPixelColor(i, 255, 40, 0);
    } else {
      ring.setPixelColor(i, 0, (i == (cycle % 12)) ? 220 : 25, 160);
    }
  }
  ring.show();

  lcd.setCursor(0, 0);
  lcd.print("GAS:");
  lcd.print(gasRaw);
  lcd.print(" TH:");
  lcd.print(threshRaw);
  lcd.print("  ");
  lcd.setCursor(0, 1);
  lcd.print(alert ? "STATUS: ALERT!  " : "STATUS: NORMAL  ");

  display.clearDisplay();
  display.setCursor(0, 0);
  display.println("ENV TELEMETRY HUB");
  display.print("GAS ADC: ");
  display.println(gasRaw);
  display.print("LIMIT  : ");
  display.println(threshRaw);
  display.println(alarmArmed ? "ALARM  : ARMED" : "ALARM  : MUTED");
  display.display();

  Serial.print("GAS=");
  Serial.print(gasRaw);
  Serial.print(" TH=");
  Serial.println(threshRaw);
  cycle = cycle + 1;
  delay(40);
}
}`,
  },
  {
    name: "5. Multi-IC Digital Logic: CD4017 + 74HC595 + Gates (22 Parts)",
    code: `// NE555 Clock -> CD4017 Decade Counter + 74HC595 Shift Register + Logic Gates
UNO    = ArduinoUno
T555   = NE555
CNT1   = CD4017
SR1    = 74HC595
U_AND  = 74HC08
U_OR   = 74HC32
U_INV  = 74HC04
SW1    = SlideSwitch
R1     = Resistor(resistance=10000)
R2     = Resistor(resistance=22000)
C1     = Capacitor(capacitance=0.000001)
RL1    = Resistor(resistance=330)
RL2    = Resistor(resistance=330)
RL3    = Resistor(resistance=330)
RL4    = Resistor(resistance=330)
LED1   = LED
LED2   = LED
LED3   = LED
LED4   = LED

// NE555 Clock Source
T555.vcc -> UNO.5V [red]
T555.reset -> UNO.5V [red]
T555.gnd -> UNO.GND [black]
R1.1 -> UNO.5V [red]
R1.2 -> T555.disch [orange]
R2.1 -> T555.disch [orange]
R2.2 -> T555.thresh [orange]
T555.trig -> T555.thresh [orange]
C1.positive -> T555.thresh [orange]
C1.negative -> UNO.GND [black]

// CD4017 Decade Counter
CNT1.vcc -> UNO.5V [red]
CNT1.gnd -> UNO.GND [black]
CNT1.en -> UNO.GND [black]
CNT1.rst -> UNO.D4 [yellow]
CNT1.clk -> T555.out [blue]
CNT1.q0 -> UNO.A0 [green]
CNT1.q1 -> UNO.A1 [cyan]
CNT1.q2 -> UNO.A2 [purple]

// 74HC595 8-Bit Shift Register
SR1.vcc -> UNO.5V [red]
SR1.gnd -> UNO.GND [black]
SR1.oe -> UNO.GND [black]
SR1.srclr -> UNO.5V [red]
SR1.ser -> UNO.D8 [yellow]
SR1.srclk -> UNO.D9 [blue]
SR1.rclk -> UNO.D10 [purple]

// Combinational Logic Gate Network (74HC08 AND, 74HC32 OR, 74HC04 NOT)
U_AND.vcc -> UNO.5V [red]
U_AND.gnd -> UNO.GND [black]
U_OR.vcc -> UNO.5V [red]
U_OR.gnd -> UNO.GND [black]
U_INV.vcc -> UNO.5V [red]
U_INV.gnd -> UNO.GND [black]

SW1.common -> UNO.5V [red]
SW1.a -> U_AND.a1 [yellow]
SW1.b -> UNO.GND [black]
CNT1.q0 -> U_AND.b1 [green]
U_AND.y1 -> U_OR.a1 [cyan]
SR1.qa -> U_OR.b1 [orange]
U_OR.y1 -> U_INV.a1 [purple]

// Output Status LEDs
U_AND.y1 -> RL1.1 [cyan]
RL1.2 -> LED1.anode [cyan]
LED1.cathode -> UNO.GND [black]

U_OR.y1 -> RL2.1 [orange]
RL2.2 -> LED2.anode [orange]
LED2.cathode -> UNO.GND [black]

U_INV.y1 -> RL3.1 [purple]
RL3.2 -> LED3.anode [purple]
LED3.cathode -> UNO.GND [black]

SR1.qb -> RL4.1 [green]
RL4.2 -> LED4.anode [green]
LED4.cathode -> UNO.GND [black]

sketch {
int pattern = 1;

void setup() {
  Serial.begin(9600);
  pinMode(4, OUTPUT);
  pinMode(8, OUTPUT);
  pinMode(9, OUTPUT);
  pinMode(10, OUTPUT);
  digitalWrite(4, LOW);
}

void loop() {
  digitalWrite(10, LOW);
  for (int bit = 7; bit >= 0; bit--) {
    digitalWrite(9, LOW);
    digitalWrite(8, ((pattern >> bit) & 1) ? HIGH : LOW);
    digitalWrite(9, HIGH);
  }
  digitalWrite(10, HIGH);

  pattern = pattern << 1;
  if (pattern > 128) {
    pattern = 1;
  }

  int q0 = analogRead(A0);
  int q1 = analogRead(A1);
  Serial.print("595_PAT=");
  Serial.print(pattern);
  Serial.print(" CD4017_Q0=");
  Serial.print(q0);
  Serial.print(" Q1=");
  Serial.println(q1);
  delay(35);
}
}`,
  },
  {
    name: "6. Dual-Motor Robotics Drive & Comparator Fault Latch (20 Parts)",
    code: `// Mega 2560 + L293D Dual DC Motors + A4988 Stepper + 2x Servos + LM358/LM393 Fault Protection
MEGA   = ArduinoMega
V12    = DCSupply(voltage=12)
DRV    = L293D
M_LEFT = DCMotor
M_RGHT = DCMotor
STEPDRV = A4988
STEP1  = Stepper
SRV_PAN = Servo
SRV_TLT = Servo
OP1    = LM358
CMP1   = LM393
NAND1  = 74HC00
RGB1   = RGBLED
POT1   = Potentiometer(resistance=10000)
R_RGB  = Resistor(resistance=330)

// Power Distribution
DRV.vcc1 -> MEGA.5V [red]
DRV.vcc2 -> V12.positive [red]
DRV.gnd1 -> MEGA.GND [black]
DRV.gnd2 -> MEGA.GND [black]
DRV.gnd3 -> MEGA.GND [black]
DRV.gnd4 -> MEGA.GND [black]
V12.negative -> MEGA.GND [black]

// L293D Dual DC Motor Control
DRV.en1 -> MEGA.D5 [yellow]
DRV.in1 -> MEGA.D22 [blue]
DRV.in2 -> MEGA.D23 [purple]
DRV.out1 -> M_LEFT.positive [orange]
DRV.out2 -> M_LEFT.negative [cyan]

DRV.en2 -> MEGA.D6 [yellow]
DRV.in3 -> MEGA.D24 [blue]
DRV.in4 -> MEGA.D25 [purple]
DRV.out3 -> M_RGHT.positive [orange]
DRV.out4 -> M_RGHT.negative [cyan]

// A4988 Bipolar Stepper Driver
STEPDRV.vdd -> MEGA.5V [red]
STEPDRV.gnd_log -> MEGA.GND [black]
STEPDRV.vmot -> V12.positive [red]
STEPDRV.gnd_mot -> MEGA.GND [black]
STEPDRV.rst -> MEGA.5V [red]
STEPDRV.slp -> MEGA.5V [red]
STEPDRV.en -> MEGA.GND [black]
STEPDRV.step -> MEGA.D30 [yellow]
STEPDRV.dir -> MEGA.D31 [green]
STEPDRV.1a -> STEP1.a1 [orange]
STEPDRV.1b -> STEP1.a2 [blue]
STEPDRV.2a -> STEP1.b1 [purple]
STEPDRV.2b -> STEP1.b2 [cyan]

// Dual Pan/Tilt Servos
SRV_PAN.vcc -> MEGA.5V [red]
SRV_PAN.gnd -> MEGA.GND [black]
SRV_PAN.signal -> MEGA.D9 [orange]

SRV_TLT.vcc -> MEGA.5V [red]
SRV_TLT.gnd -> MEGA.GND [black]
SRV_TLT.signal -> MEGA.D10 [yellow]

// LM358 Buffer -> LM393 Comparator -> 74HC00 Gate
OP1.vcc -> MEGA.5V [red]
OP1.gnd -> MEGA.GND [black]
CMP1.vcc -> MEGA.5V [red]
CMP1.gnd -> MEGA.GND [black]
NAND1.vcc -> MEGA.5V [red]
NAND1.gnd -> MEGA.GND [black]

POT1.1 -> MEGA.5V [red]
POT1.3 -> MEGA.GND [black]
POT1.wiper -> OP1.in1_pos [yellow]
OP1.in1_neg -> OP1.out1 [cyan]
OP1.out1 -> CMP1.in1_pos [green]
CMP1.in1_neg -> MEGA.A0 [purple]
CMP1.out1 -> NAND1.a1 [orange]
NAND1.b1 -> MEGA.5V [red]
NAND1.y1 -> MEGA.D2 [red]

RGB1.cathode -> R_RGB.1 [black]
R_RGB.2 -> MEGA.GND [black]
RGB1.red -> MEGA.D34 [red]
RGB1.green -> MEGA.D35 [green]
RGB1.blue -> MEGA.D36 [blue]

sketch {
#include <Servo.h>

Servo panServo;
Servo tiltServo;
int panAng = 20;
int panDir = 6;
int stepToggle = LOW;

void setup() {
  Serial.begin(9600);
  pinMode(5, OUTPUT);
  pinMode(6, OUTPUT);
  pinMode(22, OUTPUT);
  pinMode(23, OUTPUT);
  pinMode(24, OUTPUT);
  pinMode(25, OUTPUT);
  pinMode(30, OUTPUT);
  pinMode(31, OUTPUT);
  pinMode(34, OUTPUT);
  pinMode(35, OUTPUT);
  pinMode(36, OUTPUT);
  panServo.attach(9);
  tiltServo.attach(10);
}

void loop() {
  // Drive Left & Right DC Motors
  digitalWrite(22, HIGH);
  digitalWrite(23, LOW);
  analogWrite(5, 220);

  digitalWrite(24, LOW);
  digitalWrite(25, HIGH);
  analogWrite(6, 200);

  // Pulse A4988 Stepper
  stepToggle = (stepToggle == LOW) ? HIGH : LOW;
  digitalWrite(31, HIGH);
  digitalWrite(30, stepToggle);

  // Sweep Pan & Tilt Servos
  panAng = panAng + panDir;
  if (panAng >= 170) {
    panAng = 170;
    panDir = -6;
  } else if (panAng <= 10) {
    panAng = 10;
    panDir = 6;
  }
  panServo.write(panAng);
  tiltServo.write(180 - panAng);

  digitalWrite(35, HIGH);
  digitalWrite(36, (panAng > 90) ? HIGH : LOW);

  Serial.print("PAN=");
  Serial.print(panAng);
  Serial.print(" TILT=");
  Serial.println(180 - panAng);
  delay(25);
}
}`,
  },
  {
    name: "7. Precision Analog Active Filter, Comparator & BJT Relay (18 Parts)",
    code: `// NE555 Square Generator -> 2-Stage RC Filter -> LM358 OpAmp -> LM393 Comparator -> NPN BJT Relay
UNO    = ArduinoUno
V9     = DCSupply(voltage=9)
T555   = NE555
OP1    = LM358
CMP1   = LM393
Q1     = NPN
RLY1   = Relay5V
BZ1    = Buzzer
VM1    = Voltmeter
R_555A = Resistor(resistance=10000)
R_555B = Resistor(resistance=10000)
C_555  = Capacitor(capacitance=0.000001)
RF1    = Resistor(resistance=4700)
CF1    = Capacitor(capacitance=0.000001)
RF2    = Resistor(resistance=4700)
CF2    = Capacitor(capacitance=0.000001)
RB     = Resistor(resistance=1000)
POT_TH = Potentiometer(resistance=10000)

// 555 Oscillator
T555.vcc -> UNO.5V [red]
T555.reset -> UNO.5V [red]
T555.gnd -> UNO.GND [black]
R_555A.1 -> UNO.5V [red]
R_555A.2 -> T555.disch [orange]
R_555B.1 -> T555.disch [orange]
R_555B.2 -> T555.thresh [orange]
T555.trig -> T555.thresh [orange]
C_555.positive -> T555.thresh [orange]
C_555.negative -> UNO.GND [black]

// 2-Stage RC Low-Pass Filter
T555.out -> RF1.1 [yellow]
RF1.2 -> CF1.positive [yellow]
CF1.negative -> UNO.GND [black]
CF1.positive -> RF2.1 [green]
RF2.2 -> CF2.positive [green]
CF2.negative -> UNO.GND [black]

// LM358 Unity-Gain Buffer + Voltmeter + ADC A0
OP1.vcc -> V9.positive [red]
V9.negative -> UNO.GND [black]
OP1.gnd -> UNO.GND [black]
CF2.positive -> OP1.in1_pos [green]
OP1.in1_neg -> OP1.out1 [cyan]
OP1.out1 -> UNO.A0 [cyan]
OP1.out1 -> VM1.positive [cyan]
VM1.negative -> UNO.GND [black]

// LM393 Threshold Comparator -> NPN BJT -> 5V Relay + Buzzer
CMP1.vcc -> UNO.5V [red]
CMP1.gnd -> UNO.GND [black]
POT_TH.1 -> UNO.5V [red]
POT_TH.3 -> UNO.GND [black]
POT_TH.wiper -> CMP1.in1_neg [purple]
OP1.out1 -> CMP1.in1_pos [cyan]
CMP1.out1 -> RB.1 [orange]
RB.2 -> Q1.base [orange]
Q1.emitter -> UNO.GND [black]

RLY1.vcc -> UNO.5V [red]
RLY1.gnd -> Q1.collector [blue]
RLY1.in -> UNO.D7 [yellow]
RLY1.com -> UNO.5V [red]
RLY1.no -> BZ1.positive [orange]
BZ1.negative -> UNO.GND [black]

sketch {
void setup() {
  Serial.begin(9600);
  pinMode(7, OUTPUT);
  digitalWrite(7, HIGH);
}

void loop() {
  int filtered = analogRead(A0);
  float volts = (filtered * 5.0) / 1023.0;
  Serial.print("FILTERED_V=");
  Serial.println(volts);
  delay(30);
}
}`,
  },
];

  wireStmts.forEach((w, idx) => {
    const srcComp = aliasMap.get(w.fromAlias);
    const dstComp = aliasMap.get(w.toAlias);
    if (!srcComp) {
      errors.push(`Line ${w.lineNo}: Unknown component alias "${w.fromAlias}".`);
      return;
    }
    if (!dstComp) {
      errors.push(`Line ${w.lineNo}: Unknown component alias "${w.toAlias}".`);
      return;
    }

    const srcPort = resolvePortId(srcComp.modelId, w.fromPin, getComponentSpec);
    const dstPort = resolvePortId(dstComp.modelId, w.toPin, getComponentSpec);

    if (!srcPort) {
      errors.push(`Line ${w.lineNo}: Unknown pin "${w.fromPin}" on ${w.fromAlias} (${srcComp.modelId}). Available: [${srcComp._availPorts.join(", ")}]`);
      return;
    }
    if (!dstPort) {
      errors.push(`Line ${w.lineNo}: Unknown pin "${w.toPin}" on ${w.toAlias} (${dstComp.modelId}). Available: [${dstComp._availPorts.join(", ")}]`);
      return;
    }

    const color =
      COLOR_NAME_MAP[w.colorTag] ||
      (w.colorTag.startsWith("#") ? w.colorTag : null) ||
      defaultPalette[idx % Math.max(defaultPalette.length, 1)] ||
      "#38bdf8";

    builtWires.push({
      id: `w2c_${ts}_${idx}`,
      from: { componentId: srcComp.id, portName: srcPort, port: srcPort },
      to: { componentId: dstComp.id, portName: dstPort, port: dstPort },
      color,
    });
  });

  for (const entry of targetedSketchEntries) {
    const targetComp =
      aliasMap.get(entry.alias) ||
      Array.from(aliasMap.values()).find((c) => c.designator.toUpperCase() === entry.alias.toUpperCase());
    if (!targetComp) {
      errors.push(`Unknown MCU alias "${entry.alias}" in sketch(${entry.alias}) { ... }.`);
    } else if (!targetComp.modelId.startsWith("mcu.")) {
      errors.push(`Component "${entry.alias}" (${targetComp.modelId}) is not a microcontroller and cannot run sketch(${entry.alias}).`);
    }
  }

  const cleanComponents = builtComponents.map(({ _availPorts, ...rest }) => rest);
  const mcuWithFirmwareCount = cleanComponents.filter(
    (c) => c.modelId.startsWith("mcu.") && Boolean(c.parameters?.firmware)
  ).length;
  const fallbackFirstMcuCode =
    defaultMcuCode || (targetedSketchEntries.length > 0 ? targetedSketchEntries[0].code : null);

  return {
    builtComponents: cleanComponents,
    debugComponents: builtComponents,
    aliasByCompId,
    builtWires,
    mcuCode: fallbackFirstMcuCode,
    mcuSketches: Object.fromEntries(mcuCodeByAlias),
    sketchCount: mcuWithFirmwareCount,
    errors,
  };
}

const CTC_DSL_STORAGE_KEY = "mgixlab_ctc_dsl_v1";
let _ctcDslCache = null;

function loadSavedCtcDsl() {
  if (typeof _ctcDslCache === "string") return _ctcDslCache;
  try {
    const saved = window.localStorage.getItem(CTC_DSL_STORAGE_KEY);
    if (typeof saved === "string") {
      _ctcDslCache = saved;
      return saved;
    }
  } catch (_) {}
  return PRESETS[0].code;
}

function saveCtcDsl(next) {
  _ctcDslCache = next;
  try {
    window.localStorage.setItem(CTC_DSL_STORAGE_KEY, next);
  } catch (_) {}
}

export default function CodeToCircuitView({
  componentModules,
  getComponentSpec,
  getDefaultComponentParameters,
  wireColors,
  onApplyCircuit,
  onCancel,
}) {
  const [dslText, setDslTextRaw] = useState(() => loadSavedCtcDsl());
  const setDslText = (valOrFn) => {
    setDslTextRaw((prev) => {
      const next = typeof valOrFn === "function" ? valOrFn(prev) : valOrFn;
      saveCtcDsl(next);
      return next;
    });
  };
  const [enterBuildsDirect, setEnterBuildsDirect] = useState(true);
  const [catalogFilter, setCatalogFilter] = useState("");

  const parsed = useMemo(
    () =>
      parseDslCircuit(
        dslText,
        componentModules,
        getComponentSpec,
        getDefaultComponentParameters,
        wireColors
      ),
    [dslText, componentModules, getComponentSpec, getDefaultComponentParameters, wireColors]
  );

  const filteredCatalog = useMemo(() => {
    const q = catalogFilter.trim().toLowerCase();
    return (componentModules || [])
      .filter((m) => !m.id.startsWith("physical."))
      .filter((m) => {
        if (!q) return true;
        return (
          (m.id || "").toLowerCase().includes(q) ||
          (m.label || "").toLowerCase().includes(q) ||
          (m.category || "").toLowerCase().includes(q)
        );
      })
      .slice(0, 30);
  }, [componentModules, catalogFilter]);

  const handleInsertComponent = (mod) => {
    const prefix = (mod.id.split(".").pop() || "U")
      .replace(/[^a-zA-Z0-9]/g, "_")
      .toUpperCase()
      .slice(0, 8);
    const alias = `${prefix}_${parsed.builtComponents.length + 1}`;
    const declLine = `${alias} = ${mod.id}`;
    const sketchIdx = dslText.search(/\bsketch(?:\s*\([^)]*\))?\s*\{/i);
    if (sketchIdx !== -1) {
      setDslText(`${dslText.slice(0, sketchIdx).trimEnd()}\n${declLine}\n\n${dslText.slice(sketchIdx)}`);
    } else {
      setDslText(`${dslText.trimEnd()}\n${declLine}\n`);
    }
  };

  const handleBuild = (mode = "replace") => {
    if (parsed.builtComponents.length === 0) return;
    saveCtcDsl(dslText);
    onApplyCircuit({
      mode,
      components: parsed.builtComponents,
      wires: parsed.builtWires,
      mcuCode: parsed.mcuCode,
    });
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) {
      e.preventDefault();
      handleBuild("replace");
      return;
    }
    if (enterBuildsDirect && e.key === "Enter" && !e.shiftKey) {
      const beforeCursor = dslText.slice(0, e.target.selectionStart || 0);
      const openBraces = (beforeCursor.match(/\{/g) || []).length;
      const closeBraces = (beforeCursor.match(/\}/g) || []).length;
      if (openBraces <= closeBraces && parsed.builtComponents.length > 0 && parsed.errors.length === 0) {
        e.preventDefault();
        handleBuild("replace");
      }
    }
  };

  return (
    <div
      style={{
        flex: 1,
        minHeight: 0,
        display: "grid",
        gridTemplateColumns: "1.25fr 0.95fr",
        gap: 14,
        padding: 16,
        backgroundColor: "#0b1120",
        color: "#e2e8f0",
        overflow: "hidden",
      }}
    >
      {/* Left: Netlist + Sketch Editor */}
      <div
        style={{
          display: "flex",
          flexDirection: "column",
          backgroundColor: "#0f172a",
          border: "1px solid #1e293b",
          borderRadius: 10,
          overflow: "hidden",
        }}
      >
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            justifyContent: "space-between",
            gap: 8,
            padding: "10px 14px",
            borderBottom: "1px solid #1e293b",
            backgroundColor: "#111827",
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <span style={{ fontWeight: 700, color: "#38bdf8", fontSize: 13 }}>
              ⚡ NETLIST & SKETCH BUILDER
            </span>
            <select
              value=""
              onChange={(e) => {
                const found = PRESETS.find((p) => p.name === e.target.value);
                if (found) setDslText(found.code);
              }}
              style={{
                backgroundColor: "#1e293b",
                color: "#e2e8f0",
                border: "1px solid #334155",
                borderRadius: 6,
                padding: "4px 8px",
                fontSize: 12,
              }}
            >
              <option value="" disabled>
                Load Example Circuit...
              </option>
              {PRESETS.map((p) => (
                <option key={p.name} value={p.name}>
                  {p.name}
                </option>
              ))}
            </select>
          </div>

          <label style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 12, color: "#94a3b8", cursor: "pointer" }}>
            <input
              type="checkbox"
              checked={enterBuildsDirect}
              onChange={(e) => setEnterBuildsDirect(e.target.checked)}
            />
            Enter builds & opens Breadboard (Shift+Enter = newline)
          </label>
        </div>

        <textarea
          value={dslText}
          onChange={(e) => setDslText(e.target.value)}
          onKeyDown={handleKeyDown}
          spellCheck={false}
          style={{
            flex: 1,
            width: "100%",
            resize: "none",
            border: "none",
            outline: "none",
            padding: 14,
            backgroundColor: "#090d16",
            color: "#f8fafc",
            fontFamily: "JetBrains Mono, Fira Code, monospace",
            fontSize: 13,
            lineHeight: 1.55,
          }}
        />

        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            padding: "10px 14px",
            borderTop: "1px solid #1e293b",
            backgroundColor: "#111827",
            gap: 10,
          }}
        >
          <button
            type="button"
            onClick={onCancel}
            style={{
              padding: "8px 14px",
              borderRadius: 6,
              border: "1px solid #334155",
              backgroundColor: "#1e293b",
              color: "#cbd5e1",
              fontWeight: 600,
              fontSize: 12,
              cursor: "pointer",
            }}
          >
            ← Back to 2D Breadboard
          </button>

          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <button
              type="button"
              disabled={parsed.builtComponents.length === 0}
              onClick={() => handleBuild("append")}
              style={{
                padding: "8px 14px",
                borderRadius: 6,
                border: "1px solid #0284c7",
                backgroundColor: "#0c4a6e",
                color: "#e0f2fe",
                fontWeight: 700,
                fontSize: 12,
                cursor: parsed.builtComponents.length === 0 ? "not-allowed" : "pointer",
                opacity: parsed.builtComponents.length === 0 ? 0.5 : 1,
              }}
            >
              ➕ Add to Existing Circuit
            </button>

            <button
              type="button"
              disabled={parsed.builtComponents.length === 0}
              onClick={() => handleBuild("replace")}
              style={{
                padding: "8px 16px",
                borderRadius: 6,
                border: "1px solid #10b981",
                backgroundColor: "#059669",
                color: "#ffffff",
                fontWeight: 700,
                fontSize: 12,
                cursor: parsed.builtComponents.length === 0 ? "not-allowed" : "pointer",
                opacity: parsed.builtComponents.length === 0 ? 0.5 : 1,
              }}
            >
              ⚡ Replace & Open 2D Breadboard (Enter)
            </button>
          </div>
        </div>
      </div>

      {/* Right: Live Netlist Diagnostics + Searchable 127-Component & Pin Catalog */}
      <div
        style={{
          display: "flex",
          flexDirection: "column",
          gap: 12,
          overflowY: "auto",
          paddingRight: 2,
        }}
      >
        <div
          style={{
            backgroundColor: "#0f172a",
            border: "1px solid #1e293b",
            borderRadius: 10,
            padding: 14,
          }}
        >
          <div style={{ fontWeight: 700, fontSize: 13, color: "#38bdf8", marginBottom: 8 }}>
            Live Circuit Preview ({parsed.builtComponents.length} parts, {parsed.builtWires.length} wires)
          </div>

          {parsed.errors.length > 0 ? (
            <div
              style={{
                backgroundColor: "#450a0a",
                border: "1px solid #dc2626",
                borderRadius: 6,
                padding: 10,
                fontSize: 12,
                color: "#fecaca",
                marginBottom: 10,
                maxHeight: 160,
                overflowY: "auto",
              }}
            >
              {parsed.errors.map((err, i) => (
                <div key={i} style={{ marginBottom: 4 }}>
                  • {err}
                </div>
              ))}
            </div>
          ) : (
            <div
              style={{
                backgroundColor: "#052e16",
                border: "1px solid #16a34a",
                borderRadius: 6,
                padding: "7px 10px",
                fontSize: 12,
                color: "#bbf7d0",
                marginBottom: 10,
              }}
            >
              ✓ All {parsed.builtComponents.length} parts & {parsed.builtWires.length} pin connections valid — ready to generate
              {parsed.sketchCount > 1 ? ` (with ${parsed.sketchCount} embedded MCU sketches)` : parsed.sketchCount === 1 ? " (with embedded MCU sketch)" : ""}
            </div>
          )}

          <div style={{ fontSize: 12, color: "#94a3b8", marginBottom: 4, fontWeight: 600 }}>
            Declared Components & Exact Pin Names:
          </div>
          <div
            style={{
              maxHeight: 150,
              overflowY: "auto",
              backgroundColor: "#090d16",
              border: "1px solid #1e293b",
              borderRadius: 6,
              padding: 8,
              fontSize: 11,
              fontFamily: "monospace",
              marginBottom: 10,
            }}
          >
            {parsed.debugComponents.map((c) => (
              <div key={c.id} style={{ marginBottom: 5, borderBottom: "1px solid #1e293b", paddingBottom: 4 }}>
                <div>
                  <strong style={{ color: "#38bdf8" }}>{c.designator}</strong>{" "}
                  <span style={{ color: "#94a3b8" }}>({c.modelId})</span>
                </div>
                <div style={{ color: "#cbd5e1", marginTop: 2 }}>
                  Pins: {c._availPorts.length > 0 ? c._availPorts.join(", ") : "none"}
                </div>
              </div>
            ))}
          </div>

          <div style={{ fontSize: 12, color: "#94a3b8", marginBottom: 4, fontWeight: 600 }}>
            Valid Wire Connections ({parsed.builtWires.length}):
          </div>
          <div
            style={{
              maxHeight: 110,
              overflowY: "auto",
              backgroundColor: "#090d16",
              border: "1px solid #1e293b",
              borderRadius: 6,
              padding: 8,
              fontSize: 11,
              fontFamily: "monospace",
            }}
          >
            {parsed.builtWires.length === 0 ? (
              <span style={{ color: "#64748b" }}>No wires resolved yet.</span>
            ) : (
              parsed.builtWires.map((w) => (
                <div key={w.id} style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 3 }}>
                  <span style={{ width: 8, height: 8, borderRadius: "50%", backgroundColor: w.color, display: "inline-block" }} />
                  <span>
                    {w.fromLabel || `${parsed.aliasByCompId.get(w.source?.componentId || w.from?.componentId || w.from?.compId || w.fromCompId) || ""}.${w.source?.portId || w.from?.portId || w.from?.portName || ""}`} →{" "}
                    {w.toLabel || `${parsed.aliasByCompId.get(w.target?.componentId || w.to?.componentId || w.to?.compId || w.toCompId) || ""}.${w.target?.portId || w.to?.portId || w.to?.portName || ""}`}
                  </span>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Searchable All-Components & Pin Browser */}
        <div
          style={{
            backgroundColor: "#0f172a",
            border: "1px solid #1e293b",
            borderRadius: 10,
            padding: 14,
            display: "flex",
            flexDirection: "column",
            gap: 8,
          }}
        >
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8 }}>
            <span style={{ fontWeight: 700, fontSize: 13, color: "#f59e0b" }}>
              All Supported Parts & Pin Reference ({(componentModules || []).length})
            </span>
            <input
              type="text"
              value={catalogFilter}
              onChange={(e) => setCatalogFilter(e.target.value)}
              placeholder="Search gate, 555, sensor, motor..."
              style={{
                backgroundColor: "#090d16",
                color: "#e2e8f0",
                border: "1px solid #334155",
                borderRadius: 6,
                padding: "4px 8px",
                fontSize: 12,
                width: 190,
              }}
            />
          </div>

          <div
            style={{
              maxHeight: 200,
              overflowY: "auto",
              backgroundColor: "#090d16",
              border: "1px solid #1e293b",
              borderRadius: 6,
              padding: 8,
              fontSize: 11,
              fontFamily: "monospace",
            }}
          >
            {filteredCatalog.map((mod) => {
              const ports = getAllComponentPorts(mod.id, getComponentSpec).map(([pid]) => pid);
              return (
                <div
                  key={mod.id}
                  style={{
                    display: "flex",
                    alignItems: "flex-start",
                    justifyContent: "space-between",
                    gap: 8,
                    marginBottom: 6,
                    paddingBottom: 6,
                    borderBottom: "1px solid #1e293b",
                  }}
                >
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div>
                      <strong style={{ color: "#38bdf8" }}>{mod.id}</strong>{" "}
                      <span style={{ color: "#94a3b8" }}>({mod.label})</span>
                    </div>
                    <div style={{ color: "#94a3b8", marginTop: 2, wordBreak: "break-word" }}>
                      Pins: {ports.join(", ")}
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={() => handleInsertComponent(mod)}
                    style={{
                      padding: "3px 8px",
                      borderRadius: 4,
                      border: "1px solid #334155",
                      backgroundColor: "#1e293b",
                      color: "#e2e8f0",
                      fontSize: 11,
                      cursor: "pointer",
                      whiteSpace: "nowrap",
                    }}
                  >
                    + Insert
                  </button>
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </div>
  );
}

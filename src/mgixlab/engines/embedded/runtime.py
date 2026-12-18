import dataclasses
import types
import copy
import time
import bisect
import re
from contextvars import ContextVar
from dataclasses import dataclass, field
import hashlib
from typing import Any

from mgixlab.engines.embedded.cpp_interpreter import execute_cpp_firmware
from mgixlab.engines.embedded.mpy_interpreter import execute_mpy_firmware


@dataclass
class PinDrive:
    pin_id: str
    mode: str  # "dc", "pwm", "pwl", "input", "input_pullup"
    v_low: float = 0.0
    v_high: float = 0.0
    duty: float = 1.0
    frequency: float = 1000.0
    pwl_points: list[tuple[float, float]] = field(default_factory=list)
    phase_offset_s: float = 0.0


@dataclass
class McuExecutionReport:
    drives: list[PinDrive]
    serial_output: str
    serial_lines: list[dict[str, Any]]
    pin_states: dict[str, dict[str, Any]]
    diagnostics: list[str]
    has_inputs: bool
    servos: list[dict[str, Any]] = field(default_factory=list)
    i2c_transactions: list[dict[str, Any]] = field(default_factory=list)
    spi_transactions: list[dict[str, Any]] = field(default_factory=list)
    virtual_displays: dict[str, dict[str, Any]] = field(default_factory=dict)
    neopixel_state: dict[str, Any] = field(default_factory=dict)
    tm1637_state: dict[str, Any] = field(default_factory=dict)
    max7219_state: dict[str, Any] = field(default_factory=dict)
    pin_drives: list[dict[str, Any]] = field(default_factory=list)


class ServoController:
    def __init__(self, name: str, mcu: "VirtualMicrocontroller"):
        self.name = name
        self.mcu = mcu
        self.pin_id: str | None = None
        self.min_us: int = 544
        self.max_us: int = 2400
        self.angle: int = 90
        self.pulse_us: int = 1500
        self.attached: bool = False

    def attach(self, raw_pin: Any, min_us: int = 544, max_us: int = 2400):
        self.pin_id = self.mcu.normalize_pin(raw_pin)
        self.min_us = int(min_us)
        self.max_us = int(max_us)
        self.attached = self.pin_id is not None
        if self.attached:
            self.write(self.angle)

    def write(self, val: Any):
        v = int(val)
        if v >= 400:
            self.writeMicroseconds(v)
            return
        self.angle = max(0, min(180, v))
        us = int(round(self.min_us + (self.angle / 180.0) * (self.max_us - self.min_us)))
        self.writeMicroseconds(us)

    def writeMicroseconds(self, us: Any):
        self.pulse_us = max(400, min(2600, int(us)))
        self.angle = int(round(((self.pulse_us - self.min_us) / max(self.max_us - self.min_us, 1)) * 180.0))
        self.angle = max(0, min(180, self.angle))
        if self.attached and self.pin_id:
            # 50 Hz standard RC servo PWM (20,000 us period)
            duty = self.pulse_us / 20000.0
            self.mcu.set_pwm(self.pin_id, duty, 50.0)
            self.mcu.servo_events.append({
                "time_ms": round(self.mcu.time_ms, 3),
                "name": self.name,
                "pin": self.pin_id,
                "angle": self.angle,
                "pulse_us": self.pulse_us,
            })

    def read(self) -> int:
        return self.angle

    def detach(self):
        if self.attached and self.pin_id:
            self.mcu.no_tone(self.pin_id)
        self.attached = False


class VirtualWireBus:
    DEVICES = {
        0x27: "PCF8574 I2C 16x2 LCD",
        0x3C: "SSD1306 128x64 OLED",
        0x68: "DS3231 RTC / MPU6050 IMU",
        0x76: "BMP280 Pressure/Temp Sensor",
        0x77: "BMP280 Pressure/Temp Sensor (Alt)",
    }

    def __init__(self, mcu: "VirtualMicrocontroller"):
        self.mcu = mcu
        self.active = False
        self.tx_addr: int | None = None
        self.tx_buf: list[int] = []
        self.rx_buf: list[int] = []
        self.last_reg: int = 0x00
        self.transactions: list[dict[str, Any]] = []
        self.oled_lines: list[str] = []
        self.oled_by_addr: dict[int, dict[str, Any]] = {}
        self.lcd_lines: list[str] = []
        self.oled_frames: list[dict[str, Any]] = []
        self.lcd_frames: list[dict[str, Any]] = []
        self._oled_cur: str = ""
        self._lcd_cur: str = ""

    def begin(self, addr: Any = None):
        self.active = True

    def scan(self) -> list[int]:
        self.active = True
        return sorted(self.DEVICES.keys())

    def beginTransmission(self, addr: Any):
        self.active = True
        self.tx_addr = int(addr) & 0x7F
        self.tx_buf = []

    def write(self, data: Any) -> int:
        if isinstance(data, str):
            raw = [ord(ch) & 0xFF for ch in data]
        elif isinstance(data, (list, tuple, bytes, bytearray)):
            raw = [int(b) & 0xFF for b in data]
        else:
            raw = [int(data) & 0xFF]
        self.tx_buf.extend(raw)
        return len(raw)

    def endTransmission(self, stop: bool = True) -> int:
        if self.tx_addr is None:
            return 4
        addr = self.tx_addr
        dev_name = self.DEVICES.get(addr, f"I2C Slave 0x{addr:02X}")
        if self.tx_buf:
            self.last_reg = self.tx_buf[0]
        # Decode printable ASCII written to OLED (0x3C) or LCD (0x27)
        printable = "".join(chr(b) for b in self.tx_buf if 32 <= b <= 126 or b in (10, 13))
        if addr in (0x3C, 0x3D) and printable.strip():
            for line in printable.splitlines():
                if line.strip():
                    self.oled_lines.append(line.strip()[:21])
                    self.oled_lines = self.oled_lines[-4:]
            self.oled_frames.append({"time_ms": round(self.mcu.time_ms, 3), "lines": list(self.oled_lines)})
        elif addr in (0x27, 0x3F) and printable.strip():
            for line in printable.splitlines():
                if line.strip():
                    self.lcd_lines.append(line.strip()[:16])
                    self.lcd_lines = self.lcd_lines[-2:]
            self.lcd_frames.append({"time_ms": round(self.mcu.time_ms, 3), "lines": list(self.lcd_lines)})

        hex_bytes = " ".join(f"0x{b:02X}" for b in self.tx_buf)
        self.transactions.append({
            "time_ms": round(self.mcu.time_ms, 3),
            "dir": "WRITE",
            "addr": f"0x{addr:02X}",
            "device": dev_name,
            "data": hex_bytes or "(ping)",
            "text": printable.strip(),
        })
        self.tx_addr = None
        return 0

    def requestFrom(self, addr: Any, quantity: Any) -> int:
        self.active = True
        a = int(addr) & 0x7F
        qty = max(1, min(32, int(quantity)))
        dev_name = self.DEVICES.get(a, f"I2C Slave 0x{a:02X}")
        # Simulated deterministic sensor registers
        if a == 0x68:  # MPU6050: live registers from connected sensor.mpu6050
            imu = self.mcu.get_peripheral("imu_sensor") or {}
            ax_raw = int(max(-32768, min(32767, round(float(imu.get("accel_x_g", 0.0)) * 16384.0)))) & 0xFFFF
            ay_raw = int(max(-32768, min(32767, round(float(imu.get("accel_y_g", 0.0)) * 16384.0)))) & 0xFFFF
            az_raw = int(max(-32768, min(32767, round(float(imu.get("accel_z_g", 1.0)) * 16384.0)))) & 0xFFFF
            gz_raw = int(max(-32768, min(32767, round(float(imu.get("gyro_z_dps", 0.0)) * 131.0)))) & 0xFFFF
            temp_raw = int(round((25.0 - 36.53) * 340.0)) & 0xFFFF
            burst = [
                (ax_raw >> 8) & 0xFF, ax_raw & 0xFF,
                (ay_raw >> 8) & 0xFF, ay_raw & 0xFF,
                (az_raw >> 8) & 0xFF, az_raw & 0xFF,
                (temp_raw >> 8) & 0xFF, temp_raw & 0xFF,
                0x00, 0x00, 0x00, 0x00,
                (gz_raw >> 8) & 0xFF, gz_raw & 0xFF,
            ]
            reg_map = {
                0x75: [0x68],
                0x3B: burst,
                0x3F: burst[4:6],
                0x47: burst[12:14],
            }
            payload = reg_map.get(self.last_reg, [0x68] + burst[:5])
        elif a in (0x76, 0x77):  # BMP280: ID=0x58, temp=25.4C, press=1013hPa
            reg_map = {
                0xD0: [0x58],
            }
            payload = reg_map.get(self.last_reg, [0x58, 0x80, 0x12, 0x34, 0x56, 0x78])
        else:
            payload = [(a + i) & 0xFF for i in range(qty)]

        self.rx_buf = [payload[i % len(payload)] for i in range(qty)]
        self.transactions.append({
            "time_ms": round(self.mcu.time_ms, 3),
            "dir": "READ",
            "addr": f"0x{a:02X}",
            "device": dev_name,
            "data": " ".join(f"0x{b:02X}" for b in self.rx_buf),
            "text": "",
        })
        return len(self.rx_buf)

    def available(self) -> int:
        return len(self.rx_buf)

    def read(self) -> int:
        if not self.rx_buf:
            return -1
        return self.rx_buf.pop(0)


class VirtualSpiBus:
    def __init__(self, mcu: "VirtualMicrocontroller"):
        self.mcu = mcu
        self.active = False
        self.transactions: list[dict[str, Any]] = []

    def begin(self):
        self.active = True

    def beginTransaction(self, *args):
        self.active = True

    def endTransaction(self):
        pass

    def setClockDivider(self, div: Any):
        pass

    def setDataMode(self, mode: Any):
        pass

    def transfer(self, val: Any) -> int:
        self.active = True
        mosi = int(val) & 0xFF
        miso = ((mosi ^ 0xA5) + 1) & 0xFF
        self.mcu._spi_pair_reg = getattr(self.mcu, '_spi_pair_reg', {})
        self.mcu._spi_pair_bits = getattr(self.mcu, '_spi_pair_bits', {})
        self.mcu._spi_pair_reg[('SPI', 'SPI')] = ((self.mcu._spi_pair_reg.get(('SPI', 'SPI'), 0) << 8) | mosi) & 0xFFFF
        self.mcu._spi_pair_bits[('SPI', 'SPI')] = self.mcu._spi_pair_bits.get(('SPI', 'SPI'), 0) + 8
        # MAX7219_SPI_PAIR_DIRECT
        if self.mcu._spi_pair_bits[('SPI', 'SPI')] >= 16:
            if hasattr(self.mcu, '_record_max7219_word'):
                self.mcu._record_max7219_word(self.mcu._spi_pair_reg[('SPI', 'SPI')])
            self.mcu._spi_pair_bits[('SPI', 'SPI')] = 0
        if len(self.transactions) < 60:
            self.transactions.append({
                "time_ms": round(self.mcu.time_ms, 3),
                "mosi": f"0x{mosi:02X}",
                "miso": f"0x{miso:02X}",
            })
        return miso



# === MGIXLAB_PROTOCOL_CONTROLLERS_START ===
class OledDisplayController:
    _FONT_5X7: dict[str, tuple[int, ...]] = {
        " ": (0, 0, 0, 0, 0, 0, 0), "!": (4, 4, 4, 4, 4, 0, 4), '"': (10, 10, 0, 0, 0, 0, 0),
        "#": (10, 31, 10, 10, 31, 10, 0), "$": (4, 15, 20, 14, 5, 30, 4), "%": (25, 26, 4, 4, 11, 19, 0),
        "&": (8, 20, 20, 8, 21, 18, 13), "'": (4, 4, 0, 0, 0, 0, 0), "(": (2, 4, 8, 8, 8, 4, 2),
        ")": (8, 4, 2, 2, 2, 4, 8), "*": (0, 4, 21, 14, 21, 4, 0), "+": (0, 4, 4, 31, 4, 4, 0),
        ",": (0, 0, 0, 0, 4, 4, 8), "-": (0, 0, 0, 31, 0, 0, 0), ".": (0, 0, 0, 0, 0, 12, 12),
        "/": (1, 2, 2, 4, 8, 8, 16), "0": (14, 17, 19, 21, 25, 17, 14), "1": (4, 12, 4, 4, 4, 4, 14),
        "2": (14, 17, 1, 6, 8, 16, 31), "3": (31, 2, 4, 2, 1, 17, 14), "4": (2, 6, 10, 18, 31, 2, 2),
        "5": (31, 16, 30, 1, 1, 17, 14), "6": (6, 8, 16, 30, 17, 17, 14), "7": (31, 1, 2, 4, 8, 8, 8),
        "8": (14, 17, 17, 14, 17, 17, 14), "9": (14, 17, 17, 15, 1, 2, 12), ":": (0, 12, 12, 0, 12, 12, 0),
        ";": (0, 12, 12, 0, 12, 4, 8), "<": (2, 4, 8, 16, 8, 4, 2), "=": (0, 0, 31, 0, 31, 0, 0),
        ">": (8, 4, 2, 1, 2, 4, 8), "?": (14, 17, 1, 2, 4, 0, 4), "@": (14, 17, 23, 21, 23, 16, 14),
        "A": (14, 17, 17, 31, 17, 17, 17), "B": (30, 17, 17, 30, 17, 17, 30), "C": (14, 17, 16, 16, 16, 17, 14),
        "D": (28, 18, 17, 17, 17, 18, 28), "E": (31, 16, 16, 30, 16, 16, 31), "F": (31, 16, 16, 30, 16, 16, 16),
        "G": (14, 17, 16, 23, 17, 17, 15), "H": (17, 17, 17, 31, 17, 17, 17), "I": (14, 4, 4, 4, 4, 4, 14),
        "J": (7, 2, 2, 2, 2, 18, 12), "K": (17, 18, 20, 24, 20, 18, 17), "L": (16, 16, 16, 16, 16, 16, 31),
        "M": (17, 27, 21, 21, 17, 17, 17), "N": (17, 25, 21, 19, 17, 17, 17), "O": (14, 17, 17, 17, 17, 17, 14),
        "P": (30, 17, 17, 30, 16, 16, 16), "Q": (14, 17, 17, 17, 21, 18, 13), "R": (30, 17, 17, 30, 20, 18, 17),
        "S": (15, 16, 16, 14, 1, 1, 30), "T": (31, 4, 4, 4, 4, 4, 4), "U": (17, 17, 17, 17, 17, 17, 14),
        "V": (17, 17, 17, 17, 17, 10, 4), "W": (17, 17, 17, 21, 21, 27, 17), "X": (17, 17, 10, 4, 10, 17, 17),
        "Y": (17, 17, 10, 4, 4, 4, 4), "Z": (31, 1, 2, 4, 8, 16, 31), "[": (14, 8, 8, 8, 8, 8, 14),
        "]": (14, 2, 2, 2, 2, 2, 14), "^": (4, 10, 17, 0, 0, 0, 0), "_": (0, 0, 0, 0, 0, 0, 31),
        "a": (0, 0, 14, 1, 15, 17, 15), "b": (16, 16, 22, 25, 17, 17, 30), "c": (0, 0, 14, 16, 16, 17, 14),
        "d": (1, 1, 13, 19, 17, 17, 15), "e": (0, 0, 14, 17, 31, 16, 14), "f": (6, 9, 8, 28, 8, 8, 8),
        "g": (0, 15, 17, 17, 15, 1, 14), "h": (16, 16, 22, 25, 17, 17, 17), "i": (4, 0, 12, 4, 4, 4, 14),
        "j": (2, 0, 6, 2, 2, 18, 12), "k": (16, 16, 18, 20, 24, 20, 18), "l": (12, 4, 4, 4, 4, 4, 14),
        "m": (0, 0, 26, 21, 21, 21, 17), "n": (0, 0, 22, 25, 17, 17, 17), "o": (0, 0, 14, 17, 17, 17, 14),
        "p": (0, 0, 30, 17, 30, 16, 16), "q": (0, 0, 13, 19, 15, 1, 1), "r": (0, 0, 22, 25, 16, 16, 16),
        "s": (0, 0, 14, 16, 14, 1, 30), "t": (8, 8, 28, 8, 8, 9, 6), "u": (0, 0, 17, 17, 17, 19, 13),
        "v": (0, 0, 17, 17, 17, 10, 4), "w": (0, 0, 17, 17, 21, 21, 10), "x": (0, 0, 17, 10, 4, 10, 17),
        "y": (0, 17, 17, 15, 1, 14, 0), "z": (0, 0, 31, 2, 4, 8, 31),
    }

    _PALETTE_RGB: tuple[tuple[int, int, int], ...] = (
        (0, 0, 0),        # 0: off
        (248, 250, 252),  # 1: white
        (239, 68, 68),    # 2: red
        (34, 197, 94),    # 3: green
        (56, 189, 248),   # 4: cyan
        (250, 204, 21),   # 5: yellow
        (249, 115, 22),   # 6: orange
        (168, 85, 247),   # 7: purple
        (236, 72, 153),   # 8: magenta / pink
        (59, 130, 246),   # 9: blue
        (74, 222, 128),   # 10: lime
        (45, 212, 191),   # 11: teal
        (251, 113, 133),  # 12: coral
        (253, 224, 71),   # 13: gold
        (148, 163, 184),  # 14: gray
        (255, 255, 255),  # 15: bright white
    )

    _NAMED_COLORS: dict[str, int] = {
        "black": 0, "off": 0,
        "white": 1, "on": 1,
        "inverse": -1, "invert": -1,
        "red": 2,
        "green": 3,
        "cyan": 4, "ice": 4, "sky": 4, "aqua": 4,
        "yellow": 5,
        "orange": 6,
        "purple": 7, "violet": 7,
        "magenta": 8, "pink": 8, "fuchsia": 8,
        "blue": 9,
        "lime": 10,
        "teal": 11,
        "coral": 12, "rose": 12,
        "gold": 13,
        "gray": 14, "grey": 14, "silver": 14,
    }

    def __init__(self, mcu: "VirtualMicrocontroller"):
        self.mcu = mcu
        self.addr = 0x3C
        self.lines: list[str] = ["", "", "", ""]
        self.cursor_x: int = 0
        self.cursor_y: int = 0
        self.cursor_row: int = 0
        self.text_size: int = 1
        self.text_color: Any = 1
        self.powered: bool = True
        self.fb = bytearray(128 * 64)
        self.cfb = bytearray(128 * 64)

    def _nearest_palette(self, r: int, g: int, b: int) -> int:
        if r <= 12 and g <= 12 and b <= 12:
            return 0
        best_idx = 1
        best_d = 10**9
        for idx in range(1, len(self._PALETTE_RGB)):
            pr, pg, pb = self._PALETTE_RGB[idx]
            d = (r - pr) ** 2 + (g - pg) ** 2 + (b - pb) ** 2
            if d < best_d:
                best_d = d
                best_idx = idx
        return best_idx

    def _resolve_color(self, c: Any) -> int:
        if c is None:
            return 1
        if isinstance(c, bool):
            return 1 if c else 0
        if isinstance(c, (tuple, list)) and len(c) >= 3:
            return self._nearest_palette(int(c[0]), int(c[1]), int(c[2]))
        if isinstance(c, str):
            s = c.strip().lower()
            if s in self._NAMED_COLORS:
                return self._NAMED_COLORS[s]
            if s.startswith("#") and len(s) == 7:
                try:
                    return self._nearest_palette(int(s[1:3], 16), int(s[3:5], 16), int(s[5:7], 16))
                except ValueError:
                    return 1
            if s.isdigit():
                c = int(s)
            else:
                return 1
        val = int(c)
        if val == 0:
            return 0
        if val == 1:
            return 1
        if val == 2:
            return -1  # XOR inverse
        if 3 <= val <= 15:
            return val
        if val <= 0xFFFF:
            # RGB565
            r = ((val >> 11) & 0x1F) * 255 // 31
            g = ((val >> 5) & 0x3F) * 255 // 63
            b = (val & 0x1F) * 255 // 31
            return self._nearest_palette(r, g, b)
        # 24-bit 0xRRGGBB
        return self._nearest_palette((val >> 16) & 0xFF, (val >> 8) & 0xFF, val & 0xFF)

    def color565(self, r: Any, g: Any, b: Any) -> int:
        return ((int(r) & 0xF8) << 8) | ((int(g) & 0xFC) << 3) | (int(b) >> 3)

    def Color(self, r: Any, g: Any, b: Any) -> int:
        return ((int(r) & 0xFF) << 16) | ((int(g) & 0xFF) << 8) | (int(b) & 0xFF)

    def begin(self, *args) -> int:
        for _a in args:
            if isinstance(_a, int) and 0x08 <= _a <= 0x77:
                self.addr = _a
        self.powered = True
        self.mcu.wire.active = True
        return 1

    def clearDisplay(self):
        self.lines = ["", "", "", ""]
        self.cursor_x = 0
        self.cursor_y = 0
        self.cursor_row = 0
        self.fb = bytearray(128 * 64)
        self.cfb = bytearray(128 * 64)

    def setTextSize(self, sz: Any):
        self.text_size = max(1, int(sz))

    def setTextColor(self, *args):
        if args:
            self.text_color = args[0]

    def setCursor(self, x: Any, y: Any):
        self.cursor_x = int(float(x))
        self.cursor_y = int(float(y))
        row = self.cursor_y // 16 if self.cursor_y >= 8 else self.cursor_y
        self.cursor_row = max(0, min(3, row))

    def print(self, val: Any):
        s = str(val)
        self.lines[self.cursor_row] = (self.lines[self.cursor_row] + s)[:21]

    def println(self, val: Any = ""):
        self.print(val)
        self.cursor_row = min(3, self.cursor_row + 1)

    def _set_px(self, x: int, y: int, c: Any = 1):
        if 0 <= x < 128 and 0 <= y < 64:
            idx = y * 128 + x
            code = self._resolve_color(c)
            if code == -1:
                self.fb[idx] ^= 1
                self.cfb[idx] = 1 if self.fb[idx] else 0
            else:
                self.fb[idx] = 1 if code > 0 else 0
                self.cfb[idx] = code if code > 0 else 0

    def fill(self, c: Any = 0):
        code = self._resolve_color(c)
        if code <= 0:
            self.fb = bytearray(128 * 64)
            self.cfb = bytearray(128 * 64)
            self.lines = ["", "", "", ""]
            self.cursor_row = 0
        else:
            self.fb = bytearray([1] * (128 * 64))
            self.cfb = bytearray([code] * (128 * 64))

    def pixel(self, x: Any, y: Any, c: Any = 1):
        self._set_px(int(x), int(y), c)

    def hline(self, x: Any, y: Any, w: Any, c: Any = 1):
        self.drawLine(x, y, int(x) + int(w) - 1, y, c)

    def vline(self, x: Any, y: Any, h: Any, c: Any = 1):
        self.drawLine(x, y, x, int(y) + int(h) - 1, c)

    def line(self, x0: Any, y0: Any, x1: Any, y1: Any, c: Any = 1):
        self.drawLine(x0, y0, x1, y1, c)

    def rect(self, x: Any, y: Any, w: Any, h: Any, c: Any = 1):
        self.drawRect(x, y, w, h, c)

    def fill_rect(self, x: Any, y: Any, w: Any, h: Any, c: Any = 1):
        self.fillRect(x, y, w, h, c)

    def text(self, s: Any, x: Any = 0, y: Any = 0, c: Any = 1):
        txt = str(s)
        bx = int(float(x))
        by = int(float(y))
        for idx, ch in enumerate(txt):
            glyph = self._FONT_5X7.get(ch) or self._FONT_5X7.get(ch.upper()) or self._FONT_5X7[" "]
            cx = bx + idx * 6
            for gy in range(7):
                bits = glyph[gy]
                if not bits:
                    continue
                for gx in range(5):
                    if bits & (1 << (4 - gx)):
                        self._set_px(cx + gx, by + gy, c)

    def show(self):
        self.display()

    def drawPixel(self, x: Any, y: Any, c: Any = 1):
        self._set_px(int(x), int(y), c)

    def drawLine(self, x0: Any, y0: Any, x1: Any, y1: Any, c: Any = 1):
        x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self._set_px(x0, y0, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def drawRect(self, x: Any, y: Any, w: Any, h: Any, c: Any = 1):
        x, y, w, h = int(x), int(y), int(w), int(h)
        self.drawLine(x, y, x + w - 1, y, c)
        self.drawLine(x, y + h - 1, x + w - 1, y + h - 1, c)
        self.drawLine(x, y, x, y + h - 1, c)
        self.drawLine(x + w - 1, y, x + w - 1, y + h - 1, c)

    def fillRect(self, x: Any, y: Any, w: Any, h: Any, c: Any = 1):
        x, y, w, h = int(x), int(y), int(w), int(h)
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self._set_px(xx, yy, c)

    def drawCircle(self, x0: Any, y0: Any, r: Any, c: Any = 1):
        x0, y0, r = int(x0), int(y0), int(r)
        x, y, err = r, 0, 0
        while x >= y:
            for dx, dy in ((x, y), (y, x), (-y, x), (-x, y), (-x, -y), (-y, -x), (y, -x), (x, -y)):
                self._set_px(x0 + dx, y0 + dy, c)
            y += 1
            err += 1 + 2 * y
            if 2 * (err - x) + 1 > 0:
                x -= 1
                err += 1 - 2 * x

    def fillCircle(self, x0: Any, y0: Any, r: Any, c: Any = 1):
        x0, y0, r = int(x0), int(y0), int(r)
        for yy in range(-r, r + 1):
            for xx in range(-r, r + 1):
                if xx * xx + yy * yy <= r * r:
                    self._set_px(x0 + xx, y0 + yy, c)

    def drawBitmap(self, x: Any, y: Any, bitmap: Any, w: Any, h: Any, c: Any = 1):
        x0, y0, bw, bh = int(x), int(y), int(w), int(h)
        if isinstance(bitmap, (bytes, bytearray, list, tuple)):
            row_bytes = (bw + 7) // 8
            for yy in range(bh):
                for xx in range(bw):
                    idx = yy * row_bytes + (xx >> 3)
                    if idx < len(bitmap) and (int(bitmap[idx]) & (0x80 >> (xx & 7))):
                        self._set_px(x0 + xx, y0 + yy, c)

    def _pack_fb(self) -> str:
        if not any(self.fb):
            return ""
        out = bytearray(1024)
        for i in range(1024):
            b = 0
            base = i * 8
            for bit in range(8):
                if self.fb[base + bit]:
                    b |= (1 << (7 - bit))
            out[i] = b
        return out.hex()

    def _pack_cfb(self) -> str:
        if not any(v > 1 for v in self.cfb):
            return ""
        out = bytearray(4096)
        for i in range(4096):
            hi = self.cfb[i * 2] & 0x0F
            lo = self.cfb[i * 2 + 1] & 0x0F
            out[i] = (hi << 4) | lo
        return out.hex()

    def display(self):
        clean = [ln for ln in self.lines if ln] or list(self.lines)
        gfx_hex = self._pack_fb()
        cgfx_hex = self._pack_cfb()
        frame_obj = {
            "time_ms": round(self.mcu.time_ms, 3),
            "lines": list(clean[:4]),
            "gfx": gfx_hex,
            "cgfx": cgfx_hex,
        }
        self.mcu.wire.oled_lines = list(clean[:4])
        _slot = self.mcu.wire.oled_by_addr.setdefault(self.addr, {"lines": [], "gfx": "", "cgfx": "", "frames": []})
        _slot["lines"] = list(clean[:4])
        _slot["gfx"] = gfx_hex
        _slot["cgfx"] = cgfx_hex
        _slot["frames"].append(frame_obj)
        self.mcu.wire.oled_frames.append(frame_obj)


class NeoPixelController:
    def __init__(self, mcu: "VirtualMicrocontroller", count: int = 12, pin: Any = 6):
        self.mcu = mcu
        self.count = max(1, min(64, int(count)))
        self.pin_id = mcu.normalize_pin(pin)
        self.brightness = 255
        self.pixels: list[list[int]] = [[0, 0, 0] for _ in range(self.count)]

    def begin(self):
        if self.pin_id:
            self.mcu.pin_mode(self.pin_id, "OUTPUT")

    def clear(self):
        self.pixels = [[0, 0, 0] for _ in range(self.count)]

    def setBrightness(self, b: Any):
        self.brightness = max(0, min(255, int(b)))

    def Color(self, r: Any, g: Any, b: Any) -> int:
        return ((int(r) & 0xFF) << 16) | ((int(g) & 0xFF) << 8) | (int(b) & 0xFF)

    def setPixelColor(self, idx: Any, r_or_packed: Any, g: Any = None, b: Any = None):
        i = int(idx)
        if i < 0 or i >= self.count:
            return
        if g is None or b is None:
            packed = int(r_or_packed)
            r = (packed >> 16) & 0xFF
            gv = (packed >> 8) & 0xFF
            bv = packed & 0xFF
        else:
            r, gv, bv = int(r_or_packed) & 0xFF, int(g) & 0xFF, int(b) & 0xFF
        self.pixels[i] = [r, gv, bv]

    def fill(self, color: Any = 0, first: Any = 0, count: Any = 0):
        packed = int(color)
        rgb = [(packed >> 16) & 0xFF, (packed >> 8) & 0xFF, packed & 0xFF]
        start = max(0, int(first))
        end = self.count if int(count) <= 0 else min(self.count, start + int(count))
        for i in range(start, end):
            self.pixels[i] = list(rgb)

    def numPixels(self) -> int:
        return self.count

    def show(self):
        scale = self.brightness / 255.0
        scaled = [[int(round(c * scale)) for c in px] for px in self.pixels]
        if self.pin_id:
            any_on = any(sum(px) > 0 for px in scaled)
            self.mcu.digital_write(self.pin_id, 1 if any_on else 0)
        self.mcu.neopixel_frames.append({
            "time_ms": round(self.mcu.time_ms, 3),
            "pin": self.pin_id,
            "pixels": scaled,
            "brightness": round(scale * 100.0, 1),
        })




class Tm1637DisplayController:
    _DIGIT_SEG = {
        0: 0x3F, 1: 0x06, 2: 0x5B, 3: 0x4F, 4: 0x66,
        5: 0x6D, 6: 0x7D, 7: 0x07, 8: 0x7F, 9: 0x6F,
        10: 0x77, 11: 0x7C, 12: 0x39, 13: 0x5E, 14: 0x79, 15: 0x71,
    }

    def __init__(self, mcu: "VirtualMicrocontroller", clk_pin: Any = 2, dio_pin: Any = 3):
        self.mcu = mcu
        self.clk_id = mcu.normalize_pin(clk_pin) or "D2"
        self.dio_id = mcu.normalize_pin(dio_pin) or "D3"
        self.segments: list[int] = [0, 0, 0, 0]
        self.brightness: int = 7
        self.on: bool = True
        self.colon: bool = False
        self.mcu.pin_mode(self.clk_id, "OUTPUT")
        self.mcu.pin_mode(self.dio_id, "OUTPUT")

    def _commit(self):
        segs = [int(x) & 0xFF for x in self.segments[:4]]
        colon_on = bool(self.colon or (segs[1] & 0x80))
        if colon_on:
            segs[1] |= 0x80
        else:
            segs[1] &= 0x7F
        entry = {
            "time_ms": round(self.mcu.time_ms, 3),
            "clk_pin": self.clk_id,
            "dio_pin": self.dio_id,
            "segments": list(segs),
            "colon": colon_on,
            "brightness": int(self.brightness),
            "on": bool(self.on),
        }
        key = f"{self.clk_id}:{self.dio_id}"
        self.mcu.tm1637_by_pins[key] = dict(entry)
        self.mcu.tm1637_frames.append(entry)

    def setBrightness(self, b: Any, on: Any = True):
        self.brightness = max(0, min(7, int(b) & 0x07))
        self.on = bool(on)
        self._commit()

    def clear(self):
        self.segments = [0, 0, 0, 0]
        self.colon = False
        self._commit()

    def encodeDigit(self, d: Any) -> int:
        return self._DIGIT_SEG.get(int(d) & 0x0F, 0)

    def setSegments(self, segs: Any, length: Any = 4, pos: Any = 0):
        arr = list(segs) if isinstance(segs, (list, tuple)) else [int(segs)]
        n_len = max(0, min(4, int(length)))
        start = max(0, min(3, int(pos)))
        for idx in range(min(n_len, len(arr))):
            if start + idx < 4:
                self.segments[start + idx] = int(arr[idx]) & 0xFF
        self.colon = bool(self.segments[1] & 0x80)
        self._commit()

    def showNumberDecEx(self, num: Any, dots: Any = 0, leading_zero: Any = False, length: Any = 4, pos: Any = 0):
        val = int(num)
        neg = val < 0
        aval = abs(val)
        n_len = max(1, min(4, int(length)))
        start = max(0, min(3, int(pos)))
        lz = bool(leading_zero)
        dot_mask = int(dots) & 0xFF
        digits = [0] * n_len
        for i in range(n_len - 1, -1, -1):
            d = aval % 10
            aval //= 10
            if d == 0 and aval == 0 and i < n_len - 1 and not lz:
                digits[i] = 0x40 if (neg and i == 0) else 0x00
            else:
                digits[i] = self._DIGIT_SEG.get(d, 0)
        for i in range(n_len):
            if start + i < 4:
                b = digits[i]
                if dot_mask & (0x80 >> (start + i)):
                    b |= 0x80
                self.segments[start + i] = b
        self.colon = bool((dot_mask & 0x40) or (self.segments[1] & 0x80))
        self._commit()

    def showNumberDec(self, num: Any, leading_zero: Any = False, length: Any = 4, pos: Any = 0):
        self.showNumberDecEx(num, 0, leading_zero, length, pos)


class DhtSensorController:
    def __init__(self, mcu: "VirtualMicrocontroller", pin: Any = 2, dtype: Any = 22):
        self.mcu = mcu
        self.pin_id = mcu.normalize_pin(pin)
        self.dtype = int(dtype) if isinstance(dtype, (int, float)) else 22

    def begin(self):
        if self.pin_id:
            self.mcu.pin_mode(self.pin_id, "INPUT_PULLUP")

    def _sensor_params(self) -> dict[str, Any]:
        return self.mcu.get_peripheral("dht22", self.pin_id) or {}

    def readTemperature(self, is_fahrenheit: Any = False) -> float:
        if self.pin_id:
            self.mcu.delay_ms(0.2)
        p = self._sensor_params()
        tc = float(p.get("temperature_c", 24.5))
        return round(tc * 1.8 + 32.0, 2) if bool(is_fahrenheit) else round(tc, 2)

    def readHumidity(self) -> float:
        if self.pin_id:
            self.mcu.delay_ms(0.2)
        p = self._sensor_params()
        return round(float(p.get("humidity_pct", 55.0)), 2)

    def computeHeatIndex(self, t: Any, h: Any, is_fahrenheit: Any = True) -> float:
        return round(float(t) + 0.05 * float(h), 2)


class Mpu6050Controller:
    def __init__(self, mcu: "VirtualMicrocontroller"):
        self.mcu = mcu

    def initialize(self):
        self.mcu.wire.active = True

    def begin(self, *args) -> int:
        self.mcu.wire.active = True
        return 1

    def testConnection(self) -> int:
        return 1

    def _params(self) -> dict[str, Any]:
        return self.mcu.get_peripheral("imu_sensor") or {}

    def getAccelerationX(self) -> int:
        return int(round(float(self._params().get("accel_x_g", 0.0)) * 16384.0))

    def getAccelerationY(self) -> int:
        return int(round(float(self._params().get("accel_y_g", 0.0)) * 16384.0))

    def getAccelerationZ(self) -> int:
        return int(round(float(self._params().get("accel_z_g", 1.0)) * 16384.0))

    def getRotationZ(self) -> int:
        return int(round(float(self._params().get("gyro_z_dps", 0.0)) * 131.0))


class LcdController:
    def __init__(self, mcu: "VirtualMicrocontroller", is_i2c: bool = True):
        self.mcu = mcu
        self.is_i2c = is_i2c
        self.lines: list[str] = ["", ""]
        self.col: int = 0
        self.row: int = 0

    def init(self):
        self.mcu.wire.active = True

    def begin(self, cols: Any = 16, rows: Any = 2):
        if self.is_i2c:
            self.mcu.wire.active = True

    def backlight(self):
        pass

    def noBacklight(self):
        pass

    def clear(self):
        self.lines = ["", ""]
        self.col = 0
        self.row = 0
        self._sync()

    def setCursor(self, c: Any, r: Any):
        self.col = max(0, min(15, int(c)))
        self.row = max(0, min(1, int(r)))

    def print(self, val: Any):
        s = str(val)
        cur = self.lines[self.row].ljust(self.col)
        updated = (cur[:self.col] + s + cur[self.col + len(s):])[:16]
        self.lines[self.row] = updated
        self.col = min(15, self.col + len(s))
        self._sync()

    def println(self, val: Any = ""):
        self.print(val)
        self.row = min(1, self.row + 1)
        self.col = 0

    def _sync(self):
        self.mcu.wire.lcd_lines = list(self.lines)
        self.mcu.wire.lcd_frames.append({
            "time_ms": round(self.mcu.time_ms, 3),
            "lines": list(self.lines),
        })
# === MGIXLAB_PROTOCOL_CONTROLLERS_END ===


class Max7219Controller:
    _FONT_HEX = {
        "0": 0x7E, "1": 0x30, "2": 0x6D, "3": 0x79, "4": 0x33,
        "5": 0x5B, "6": 0x5F, "7": 0x70, "8": 0x7F, "9": 0x7B,
        "A": 0x77, "B": 0x1F, "C": 0x4E, "D": 0x3D, "E": 0x4F, "F": 0x47,
        "-": 0x01, "_": 0x08, " ": 0x00,
    }

    def __init__(self, mcu: "VirtualMicrocontroller", din_pin: Any = 11, clk_pin: Any = 13, cs_pin: Any = 10, num_devices: Any = 1):
        self.mcu = mcu
        self.din_id = mcu.normalize_pin(din_pin) or "D11"
        self.clk_id = mcu.normalize_pin(clk_pin) or "D13"
        self.cs_id = mcu.normalize_pin(cs_pin) or "D10"
        self.num_devices = max(1, int(num_devices))
        self.rows: list[int] = [0] * 8
        self.intensity: int = 8
        self.scan_limit: int = 7
        self.is_shutdown: bool = False
        self.display_test: bool = False
        self.mcu.pin_mode(self.din_id, "OUTPUT")
        self.mcu.pin_mode(self.clk_id, "OUTPUT")
        self.mcu.pin_mode(self.cs_id, "OUTPUT")
        self._commit()

    def _commit(self):
        entry = {
            "time_ms": round(self.mcu.time_ms, 3),
            "din_pin": self.din_id,
            "clk_pin": self.clk_id,
            "cs_pin": self.cs_id,
            "rows": [int(r) & 0xFF for r in self.rows[:8]],
            "intensity": int(self.intensity),
            "on": not bool(self.is_shutdown),
            "display_test": bool(self.display_test),
        }
        key = f"{self.din_id}:{self.cs_id}:{self.clk_id}"
        self.mcu.max7219_by_pins[key] = dict(entry)
        self.mcu.max7219_frames.append(entry)

    def begin(self, *args):
        self.is_shutdown = False
        self._commit()
        return True

    def shutdown(self, addr: Any, status: Any):
        self.is_shutdown = bool(status)
        self._commit()

    def setIntensity(self, addr: Any, intensity: Any):
        self.intensity = max(0, min(15, int(intensity) & 0x0F))
        self._commit()

    def setScanLimit(self, addr: Any, limit: Any):
        self.scan_limit = max(0, min(7, int(limit) & 0x07))
        self._commit()

    def clearDisplay(self, addr: Any = 0):
        self.rows = [0] * 8
        self._commit()

    def clear(self, *args):
        self.clearDisplay(0)

    def setLed(self, addr: Any, row: Any, col: Any, state: Any):
        r, c = int(row), int(col)
        if 0 <= r < 8 and 0 <= c < 8:
            mask = 0x80 >> c
            if bool(state):
                self.rows[r] |= mask
            else:
                self.rows[r] &= ~mask
            self._commit()

    def setPoint(self, r: Any, c: Any, state: Any):
        self.setLed(0, r, c, state)

    def setRow(self, addr_or_row: Any, row_or_val: Any, value: Any = None):
        if value is None:
            r, val = int(addr_or_row), int(row_or_val) & 0xFF
        else:
            r, val = int(row_or_val), int(value) & 0xFF
        if 0 <= r < 8:
            self.rows[r] = val
            self._commit()

    def setColumn(self, addr_or_col: Any, col_or_val: Any, value: Any = None):
        if value is None:
            c, val = int(addr_or_col), int(col_or_val) & 0xFF
        else:
            c, val = int(col_or_val), int(value) & 0xFF
        if 0 <= c < 8:
            mask = 0x80 >> c
            for r in range(8):
                if val & (0x80 >> r):
                    self.rows[r] |= mask
                else:
                    self.rows[r] &= ~mask
            self._commit()

    def setDigit(self, addr: Any, digit: Any, value: Any, dp: Any = False):
        ch = f"{int(value) & 0x0F:X}"
        seg = self._FONT_HEX.get(ch, 0) | (0x80 if dp else 0)
        self.setRow(addr, digit, seg)

    def setChar(self, addr: Any, digit: Any, value: Any, dp: Any = False):
        ch = chr(value).upper() if isinstance(value, int) else str(value).upper()[:1]
        seg = self._FONT_HEX.get(ch, 0) | (0x80 if dp else 0)
        self.setRow(addr, digit, seg)

    def control(self, *args):
        if len(args) >= 2:
            mode, val = int(args[-2]), int(args[-1])
            if mode == 0:
                self.is_shutdown = bool(val)
            elif mode == 1:
                self.intensity = max(0, min(15, val & 0x0F))
            elif mode == 3:
                self.display_test = bool(val)
            self._commit()


class KeypadController:
    def __init__(self, mcu: "VirtualMicrocontroller", keymap: Any, row_pins: Any, col_pins: Any, rows: Any = 4, cols: Any = 4):
        self.mcu = mcu
        self.row_pins = [mcu.normalize_pin(p) for p in list(row_pins or [])]
        self.col_pins = [mcu.normalize_pin(p) for p in list(col_pins or [])]
        self.n_rows = min(int(rows), len(self.row_pins))
        self.n_cols = min(int(cols), len(self.col_pins))
        flat: list[str] = []
        if isinstance(keymap, (list, tuple)):
            for item in keymap:
                if isinstance(item, (list, tuple)):
                    flat.extend(str(x) for x in item)
                else:
                    flat.append(str(item))
        self.keymap = flat
        self._last_key: str = ""
        for cp in self.col_pins:
            if cp:
                mcu.pin_mode(cp, "INPUT_PULLUP")

    def _scan_pressed_char(self) -> str:
        for p in self.mcu.peripherals:
            if str(p.get("model_id", "")) == "switch.keypad_4x4":
                params = p.get("parameters") or {}
                init_st = p.get("initial_state") or {}
                ar = int(round(float(params.get("active_row", init_st.get("active_row", 0)))))
                ac = int(round(float(params.get("active_col", init_st.get("active_col", 0)))))
                if 1 <= ar <= self.n_rows and 1 <= ac <= self.n_cols:
                    idx = (ar - 1) * self.n_cols + (ac - 1)
                    if 0 <= idx < len(self.keymap):
                        return self.keymap[idx]
        for r_idx in range(self.n_rows):
            rp = self.row_pins[r_idx]
            if not rp:
                continue
            self.mcu.pin_mode(rp, "OUTPUT")
            self.mcu.digital_write(rp, 0)
            for c_idx in range(self.n_cols):
                cp = self.col_pins[c_idx]
                if cp and self.mcu.digital_read(cp) == 0:
                    self.mcu.digital_write(rp, 1)
                    idx = r_idx * self.n_cols + c_idx
                    if 0 <= idx < len(self.keymap):
                        return self.keymap[idx]
            self.mcu.digital_write(rp, 1)
        return ""

    def getKey(self) -> Any:
        cur = self._scan_pressed_char()
        if cur and cur != self._last_key:
            self._last_key = cur
            return cur
        if not cur:
            self._last_key = ""
        return 0

    def waitForKey(self) -> Any:
        return self.getKey()

    def getState(self) -> int:
        return 1 if self._scan_pressed_char() else 0


class VirtualMicrocontroller:
    def __init__(
        self,
        vcc: float,
        port_ids: list[str],
        stop_time_ms: float = 20.0,
        max_loops: int = 5000,
        adc_bits: int = 10,
        sense_voltages: dict[str, float] | None = None,
        sense_waveforms: dict[str, list[tuple[float, float]]] | None = None,
        peripherals: list[dict[str, Any]] | None = None,
    ):
        self.vcc = float(vcc)
        self.valid_ports = set(port_ids)
        if "gp0" in self.valid_ports:
            self.valid_ports.add("gp25")
        self.stop_time_ms = max(float(stop_time_ms), 1e-4)
        self._wall_start = time.monotonic()
        self.max_loops = max_loops
        self.adc_bits = adc_bits
        self.adc_max = (1 << adc_bits) - 1
        self.sense_voltages = dict(sense_voltages or {})
        self.sense_waveforms = dict(sense_waveforms or {})

        self.time_ms: float = 0.0
        self.serial_baud: int = 9600
        self._serial_buf: str = ""
        self.serial_lines: list[dict[str, Any]] = []
        self.diagnostics: list[str] = []

        self.pin_modes: dict[str, str] = {}
        self.pin_events: dict[str, list[tuple[float, str, float, float]]] = {}
        self.current_output: dict[str, tuple[str, float, float]] = {}
        self.pwm_epochs_ms: dict[str, tuple[float, float]] = {}
        self._slice_start_ms: float = 0.0

        self.servos: dict[str, ServoController] = {}
        self.servo_events: list[dict[str, Any]] = []
        self.wire = VirtualWireBus(self)
        self.spi = VirtualSpiBus(self)
        self.peripherals = list(peripherals or [])
        self.neopixel_frames: list[dict[str, Any]] = []
        self.tm1637_frames: list[dict[str, Any]] = []
        self.tm1637_by_pins: dict[str, dict[str, Any]] = {}
        self.max7219_frames: list[dict[str, Any]] = []
        self.max7219_by_pins: dict[str, dict[str, Any]] = {}
        self._bb_shift16: int = 0
        self._bb_bit_count: int = 0
        self._bb_last_din: str = ""
        self.interrupts: dict[str, dict[str, Any]] = {}

    def clone(self) -> "VirtualMicrocontroller":
        dst = VirtualMicrocontroller.__new__(VirtualMicrocontroller)
        dst.__dict__.update(self.__dict__)
        dst.valid_ports = set(self.valid_ports)
        dst.sense_voltages = dict(self.sense_voltages)
        dst.sense_waveforms = dict(self.sense_waveforms)
        dst.serial_lines = [dict(x) for x in self.serial_lines]
        dst.diagnostics = list(self.diagnostics)
        dst.pin_modes = dict(self.pin_modes)
        dst.pin_events = {k: list(v) for k, v in self.pin_events.items()}
        dst.current_output = dict(self.current_output)
        dst.pwm_epochs_ms = dict(self.pwm_epochs_ms)
        dst.servo_events = [dict(x) for x in self.servo_events]
        dst.neopixel_frames = list(self.neopixel_frames)
        dst.tm1637_frames = list(self.tm1637_frames)
        dst.tm1637_by_pins = {k: dict(v) for k, v in self.tm1637_by_pins.items()}
        dst.max7219_frames = list(self.max7219_frames)
        dst.max7219_by_pins = {k: dict(v) for k, v in self.max7219_by_pins.items()}
        dst._bb_shift16 = int(getattr(self, '_bb_shift16', 0))
        dst._bb_bit_count = int(getattr(self, '_bb_bit_count', 0))
        dst._bb_last_din = str(getattr(self, '_bb_last_din', ''))
        dst.interrupts = {k: dict(v) for k, v in self.interrupts.items()}
        servos_copy: dict[str, ServoController] = {}
        for s_name, s_obj in self.servos.items():
            s_clone = ServoController.__new__(ServoController)
            s_clone.__dict__.update(s_obj.__dict__)
            s_clone.mcu = dst
            servos_copy[s_name] = s_clone
        dst.servos = servos_copy
        w_clone = VirtualWireBus.__new__(VirtualWireBus)
        w_clone.__dict__.update(self.wire.__dict__)
        w_clone.mcu = dst
        w_clone.tx_buf = list(getattr(self.wire, "tx_buf", []))
        w_clone.rx_buf = list(getattr(self.wire, "rx_buf", []))
        w_clone.transactions = list(getattr(self.wire, "transactions", []))
        w_clone.oled_lines = list(getattr(self.wire, "oled_lines", []))
        w_clone.oled_frames = list(getattr(self.wire, "oled_frames", []))
        w_clone.oled_by_addr = {
            addr: {
                "lines": list(slot.get("lines", [])),
                "gfx": slot.get("gfx", ""),
                "cgfx": slot.get("cgfx", ""),
                "frames": list(slot.get("frames", [])),
            }
            for addr, slot in getattr(self.wire, "oled_by_addr", {}).items()
        }
        w_clone.lcd_lines = list(getattr(self.wire, "lcd_lines", []))
        w_clone.lcd_frames = list(getattr(self.wire, "lcd_frames", []))
        dst.wire = w_clone
        spi_clone = VirtualSpiBus.__new__(VirtualSpiBus)
        spi_clone.__dict__.update(self.spi.__dict__)
        spi_clone.mcu = dst
        spi_clone.transactions = list(getattr(self.spi, "transactions", []))
        dst.spi = spi_clone
        return dst

    def get_peripheral(self, family: str, pin_id: str | None = None) -> dict[str, Any] | None:
        for p in self.peripherals:
            if p.get("family") == family:
                if pin_id is None or pin_id in (p.get("mcu_pins") or []):
                    return p.get("parameters") or {}
        for p in self.peripherals:
            if p.get("family") == family:
                return p.get("parameters") or {}
        return None

    def create_servo(self, name: str) -> ServoController:
        srv = ServoController(name, self)
        self.servos[name] = srv
        return srv

    def should_stop(self) -> bool:
        if self.time_ms >= self.stop_time_ms:
            return True
        if (time.monotonic() - self._wall_start) > 1.5:
            return True
        return False

    def attach_interrupt(self, raw_pin: Any, isr_callback: Any, mode: Any = "CHANGE"):
        pin = self.normalize_pin(raw_pin)
        if not pin:
            _diag_msg = f"Unknown interrupt pin '{raw_pin}'"
            if _diag_msg not in self.diagnostics:
                self.diagnostics.append(_diag_msg)
            return
        if pin not in self.pin_modes:
            self.pin_modes[pin] = "INPUT"
        self.interrupts[pin] = {
            "callback": isr_callback,
            "mode": str(mode).upper(),
            "last_level": self.digital_read(pin),
        }

    def poll_interrupts(self):
        for pin, info in list(self.interrupts.items()):
            cur = self.digital_read(pin)
            prev = info["last_level"]
            info["last_level"] = cur
            mode = info["mode"]
            fired = (
                (mode == "RISING" and prev == 0 and cur == 1)
                or (mode == "FALLING" and prev == 1 and cur == 0)
                or (mode == "CHANGE" and prev != cur)
            )
            if fired and callable(info["callback"]):
                info["callback"]()

    def normalize_pin(self, raw: Any) -> str | None:
        _p_raw = str(raw).strip().lower()
        if "gp0" in self.valid_ports and _p_raw in ("25", "gp25", "led", "led_builtin"):
            return "gp25"
        if _p_raw.isdigit() and f"gp{_p_raw}" in self.valid_ports:
            return f"gp{_p_raw}"
        token = str(raw).strip().strip('"\'').upper()
        _raw_s = str(raw).strip().lower()
        if _raw_s.isdigit() and f"gp{_raw_s}" in self.valid_ports:
            return f"gp{_raw_s}"
        if token == "LED_BUILTIN":
            for builtin in ("d13", "gpio2", "gp25", "pa5", "gpio48"):
                if builtin in self.valid_ports:
                    return builtin
        common_aliases = {
            "SDA": "sda", "SCL": "scl", "SDA1": "d20", "SCL1": "d21",
            "TX": "d1", "RX": "d0", "TX0": "d1", "RX0": "d0",
            "TX1": "d18", "RX1": "d19", "TX2": "d16", "RX2": "d17",
            "TX3": "d14", "RX3": "d15",
            "MOSI": "d11", "MISO": "d12", "SCK": "d13", "SS": "d10",
            "DAC0": "dac0", "DAC1": "dac1",
        }
        if token in common_aliases and common_aliases[token] in self.valid_ports:
            return common_aliases[token]
        if "gpio21" in self.valid_ports or "vp" in self.valid_ports:
            esp_map = {
                "36": "vp", "GPIO36": "vp", "IO36": "vp", "SVP": "vp", "SENSOR_VP": "vp", "A0": "a0",
                "39": "vn", "GPIO39": "vn", "IO39": "vn", "SVN": "vn", "SENSOR_VN": "vn",
                "1": "tx0", "GPIO1": "tx0", "IO1": "tx0", "TX": "tx0",
                "3": "rx0", "GPIO3": "rx0", "IO3": "rx0", "RX": "rx0",
                "6": "clk", "GPIO6": "clk", "IO6": "clk",
                "7": "sd0", "GPIO7": "sd0", "IO7": "sd0",
                "8": "sd1", "GPIO8": "sd1", "IO8": "sd1",
                "9": "sd2", "GPIO9": "sd2", "IO9": "sd2",
                "10": "sd3", "GPIO10": "sd3", "IO10": "sd3",
                "11": "cmd", "GPIO11": "cmd", "IO11": "cmd",
                "SDA": "gpio21", "SCL": "gpio22",
                "MOSI": "gpio23", "MISO": "gpio19", "SCK": "gpio18", "SS": "gpio5",
                "DAC1": "gpio25", "DAC2": "gpio26",
            }
            mapped = esp_map.get(token)
            if mapped and mapped in self.valid_ports:
                return mapped
            if token.startswith("IO") and token[2:].isdigit():
                g_cand = f"gpio{token[2:]}"
                if g_cand in self.valid_ports:
                    return g_cand
        candidates = [
            token.lower(),
            f"d{token.lower()}",
            f"gpio{token.lower()}",
            f"gp{token.lower()}",
        ]
        for cand in candidates:
            if cand in self.valid_ports:
                return cand
        for port in self.valid_ports:
            if port.upper() == token:
                return port
        return None

    def pin_mode(self, raw_pin: Any, mode: Any):
        pin = self.normalize_pin(raw_pin)
        if not pin:
            _diag_msg = f"Unknown pin '{raw_pin}' in pinMode()"
            if _diag_msg not in self.diagnostics:
                self.diagnostics.append(_diag_msg)
            return
        m = str(mode).upper()
        if "PULLUP" in m:
            self.pin_modes[pin] = "INPUT_PULLUP"
        elif "IN" in m:
            self.pin_modes[pin] = "INPUT"
        else:
            self.pin_modes[pin] = "OUTPUT"
            if pin not in self.current_output:
                self._record_output(pin, "dc", 0.0, 0.0)

    def _record_output(self, pin: str, kind: str, a: float, b: float):
        if pin not in self.pin_modes:
            self.pin_modes[pin] = "OUTPUT"
        state = (kind, a, b)
        if self.current_output.get(pin) == state:
            return
        self.current_output[pin] = state
        events = self.pin_events.setdefault(pin, [])
        if events and abs(events[-1][0] - self.time_ms) < 1e-9:
            events[-1] = (self.time_ms, kind, a, b)
        else:
            events.append((self.time_ms, kind, a, b))

    def _record_max7219_word(self, word: int) -> None:
        word &= 0xFFFF
        reg = (word >> 8) & 0x0F
        val = word & 0xFF
        if reg not in (0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07, 0x08, 0x0A, 0x0C, 0x0F):
            return
        slot = self.max7219_by_pins.setdefault("RAW:RAW:RAW", {
            "time_ms": round(self.time_ms, 3),
            "din_pin": "RAW",
            "clk_pin": "RAW",
            "cs_pin": "RAW",
            "rows": [0] * 8,
            "intensity": 8,
            "on": True,
            "display_test": False,
        })
        if 1 <= reg <= 8:
            slot["rows"][reg - 1] = val
        elif reg == 0x0A:
            slot["intensity"] = val & 0x0F
        elif reg == 0x0C:
            slot["on"] = (val & 0x01) != 0
        elif reg == 0x0F:
            slot["display_test"] = (val & 0x01) != 0
        slot["time_ms"] = round(self.time_ms, 3)
        self.max7219_frames.append({**slot, "rows": list(slot["rows"])})

    def digital_write(self, raw_pin: Any, raw_val: Any):
        pin = self.normalize_pin(raw_pin)
        if not pin:
            _diag_msg = f"Unknown pin '{raw_pin}' in digitalWrite()"
            if _diag_msg not in self.diagnostics:
                self.diagnostics.append(_diag_msg)
            return
        prev_lvl = self.get_output_level(pin)
        high = bool(raw_val) if isinstance(raw_val, (int, float, bool)) else str(raw_val).upper() in {"HIGH", "1", "TRUE"}
        self._record_output(pin, "dc", self.vcc if high else 0.0, 0.0)

        # Per-pair (DIN, CLK) rising-edge shift register + CS rising-edge latch
        pair_reg = getattr(self, "_spi_pair_reg", None)
        if pair_reg is None:
            pair_reg = {}
            self._spi_pair_reg = pair_reg
        pair_bits = getattr(self, "_spi_pair_bits", None)
        if pair_bits is None:
            pair_bits = {}
            self._spi_pair_bits = pair_bits

        if prev_lvl and not high:
            # Falling edge (CS going LOW): reset bit counts for transfers not involving this pin
            for k_pair in list(pair_bits.keys()):
                if pin not in k_pair and k_pair != ("SPI", "SPI"):
                    pair_bits[k_pair] = 0
                    pair_reg[k_pair] = 0
        elif not prev_lvl and high:
            # Rising edge: check if this pin is CS latching a completed 16-bit (DIN, CLK) word
            latched = False
            for (d_p, c_p), b_cnt in list(pair_bits.items()):
                if b_cnt >= 16 and pin != d_p and pin != c_p:
                    word = pair_reg.get((d_p, c_p), 0) & 0xFFFF
                    reg = (word >> 8) & 0x0F
                    val = word & 0xFF
                    if reg in (0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07, 0x08, 0x0A, 0x0C, 0x0F):
                        slot = self.max7219_by_pins.setdefault("RAW:RAW:RAW", {
                            "time_ms": round(self.time_ms, 3),
                            "din_pin": "RAW", "clk_pin": "RAW", "cs_pin": "RAW",
                            "rows": [0] * 8, "intensity": 8, "on": True, "display_test": False,
                        })
                        if 1 <= reg <= 8:
                            slot["rows"][reg - 1] = val
                        elif reg == 0x0A:
                            slot["intensity"] = val & 0x0F
                        elif reg == 0x0C:
                            slot["on"] = (val & 0x01) != 0
                        elif reg == 0x0F:
                            slot["display_test"] = (val & 0x01) != 0
                        slot["time_ms"] = round(self.time_ms, 3)
                        self.max7219_frames.append({**slot, "rows": list(slot["rows"])})
                        pair_bits[(d_p, c_p)] = 0
                        pair_reg[(d_p, c_p)] = 0
                        latched = True
                        break
            if not latched:
                for d_p in list(self.current_output.keys()):
                    if d_p != pin:
                        pair_reg[(d_p, pin)] = ((pair_reg.get((d_p, pin), 0) << 1) | self.get_output_level(d_p)) & 0xFFFF
                        pair_bits[(d_p, pin)] = pair_bits.get((d_p, pin), 0) + 1

    def get_output_level(self, raw_pin: Any) -> int:
        pin = self.normalize_pin(raw_pin)
        if not pin or pin not in self.current_output:
            return 0
        kind, a, _ = self.current_output[pin]
        return 1 if a > (self.vcc * 0.5 if kind == "dc" else 0.5) else 0

    def _interpolate_waveform(self, pts: list[tuple[float, float]], t_sec: float) -> float:
        if not pts:
            return 0.0
        if t_sec <= pts[0][0]:
            return pts[0][1]
        if t_sec >= pts[-1][0]:
            return pts[-1][1]
        times = [p[0] for p in pts]
        idx = bisect.bisect_left(times, t_sec)
        if idx == 0:
            return pts[0][1]
        t0, v0 = pts[idx - 1]
        t1, v1 = pts[idx]
        if t1 <= t0:
            return v1
        alpha = (t_sec - t0) / (t1 - t0)
        return v0 + alpha * (v1 - v0)

    def _measured_pin_voltage(self, pin: str) -> float:
        if pin in self.sense_waveforms and self.sense_waveforms[pin]:
            return self._interpolate_waveform(self.sense_waveforms[pin], self.time_ms / 1000.0)
        if pin in self.sense_voltages:
            return float(self.sense_voltages[pin])
        if self.pin_modes.get(pin) == "INPUT_PULLUP":
            return self.vcc
        if pin in self.current_output:
            kind, a, _ = self.current_output[pin]
            return a if kind == "dc" else a * self.vcc
        return 0.0

    def digital_read(self, raw_pin: Any) -> int:
        pin = self.normalize_pin(raw_pin)
        if not pin:
            return 0
        if pin not in self.pin_modes:
            self.pin_modes[pin] = "INPUT"
        v = self._measured_pin_voltage(pin)
        return 1 if v >= (self.vcc * 0.5) else 0

    def pulse_in(self, raw_pin: Any, raw_state: Any = 1, timeout_us: float = 30000.0) -> int:
        pin = self.normalize_pin(raw_pin)
        if not pin:
            return 0
        if pin not in self.pin_modes:
            self.pin_modes[pin] = "INPUT"
        want_high = bool(raw_state) if isinstance(raw_state, (int, float, bool)) else str(raw_state).upper() in {"HIGH", "1", "TRUE"}
        us_params = self.get_peripheral("ultrasonic", pin) or self.get_peripheral("ultrasonic")
        if us_params is not None:
            dist_cm = max(2.0, min(400.0, float(us_params.get("distance_cm", 25.0))))
            pulse_us = int(round((2.0 * dist_cm) / 0.0343))
            self.delay_ms(min(float(timeout_us) / 1000.0, pulse_us / 1000.0))
            return pulse_us if want_high else 0
        wf = self.sense_waveforms.get(pin) or []
        if len(wf) >= 2:
            thresh = self.vcc * 0.5
            t_start = None
            for t_s, v in wf:
                is_hi = v >= thresh
                if is_hi == want_high and t_start is None:
                    t_start = t_s
                elif is_hi != want_high and t_start is not None:
                    dur_us = int(round((t_s - t_start) * 1e6))
                    self.delay_ms(min(float(timeout_us) / 1000.0, dur_us / 1000.0))
                    return dur_us
        return 0

    def analog_read(self, raw_pin: Any) -> int:
        pin = self.normalize_pin(raw_pin)
        if not pin:
            return 0
        if pin not in self.pin_modes:
            self.pin_modes[pin] = "INPUT"
        v = max(0.0, min(self.vcc, self._measured_pin_voltage(pin)))
        return int(round((v / max(self.vcc, 1e-6)) * self.adc_max))

    def analog_write(self, raw_pin: Any, raw_val: Any):
        pin = self.normalize_pin(raw_pin)
        if not pin:
            return
        duty = max(0.0, min(1.0, float(raw_val) / 255.0))
        self.set_pwm(pin, duty, 1000.0)

    def set_pwm(self, raw_pin: Any, duty: float, freq_hz: float):
        pin = self.normalize_pin(raw_pin)
        if not pin:
            return
        self.pin_modes[pin] = "OUTPUT"
        duty = max(0.0, min(1.0, float(duty)))
        freq_hz = max(1.0, float(freq_hz))
        if duty <= 0.0:
            self.pwm_epochs_ms.pop(pin, None)
            self._record_output(pin, "dc", 0.0, 0.0)
        elif duty >= 1.0:
            self.pwm_epochs_ms.pop(pin, None)
            self._record_output(pin, "dc", self.vcc, 0.0)
        else:
            prev_ep = self.pwm_epochs_ms.get(pin)
            prev_out = self.current_output.get(pin)
            if prev_ep is None or abs(prev_ep[0] - freq_hz) > 1e-6 or not prev_out or prev_out[0] != "pwm":
                self.pwm_epochs_ms[pin] = (freq_hz, self.time_ms)
            self._record_output(pin, "pwm", duty, freq_hz)

    def tone(self, raw_pin: Any, freq_hz: float, duration_ms: float | None = None):
        pin = self.normalize_pin(raw_pin)
        if not pin:
            return
        self.set_pwm(pin, 0.5, freq_hz)
        if duration_ms is not None and duration_ms > 0:
            self.delay_ms(duration_ms)
            self.no_tone(pin)

    def no_tone(self, raw_pin: Any):
        pin = self.normalize_pin(raw_pin)
        if not pin:
            return
        self._record_output(pin, "dc", 0.0, 0.0)

    def delay_ms(self, ms: float):
        if ms > 0:
            self.time_ms = min(self.stop_time_ms, self.time_ms + float(ms))

    def serial_print(self, text: str):
        self._serial_buf += str(text)
        while "\n" in self._serial_buf:
            line, self._serial_buf = self._serial_buf.split("\n", 1)
            self.serial_lines.append({"time_ms": round(self.time_ms, 3), "text": line})

    def serial_println(self, text: str = ""):
        self.serial_print(f"{text}\n")

    def finalize(self) -> McuExecutionReport:
        if self._serial_buf:
            self.serial_lines.append({"time_ms": round(self.time_ms, 3), "text": self._serial_buf})
            self._serial_buf = ""

        drives: list[PinDrive] = []
        pin_states: dict[str, dict[str, Any]] = {}
        has_inputs = False

        for pin in sorted(self.pin_modes.keys()):
            mode = self.pin_modes[pin]
            if mode in {"INPUT", "INPUT_PULLUP"}:
                has_inputs = True
                v = self._measured_pin_voltage(pin)
                adc_val = int(round((max(0.0, min(self.vcc, v)) / max(self.vcc, 1e-6)) * self.adc_max))
                drives.append(
                    PinDrive(
                        pin_id=pin,
                        mode="input_pullup" if mode == "INPUT_PULLUP" else "input",
                        v_low=0.0,
                        v_high=self.vcc if mode == "INPUT_PULLUP" else 0.0,
                    )
                )
                pin_states[pin] = {
                    "mode": mode,
                    "voltage": round(v, 3),
                    "logic": "HIGH" if v >= self.vcc * 0.5 else "LOW",
                    "adc": adc_val,
                }
                continue

            slice_start = float(getattr(self, "_slice_start_ms", 0.0) or 0.0)
            raw_events = self.pin_events.get(pin) or [(slice_start, "dc", 0.0, 0.0)]
            pre_events = [ev for ev in raw_events if ev[0] <= slice_start + 1e-9]
            post_events = [ev for ev in raw_events if ev[0] > slice_start + 1e-9]
            if pre_events:
                _, _k0, _a0, _b0 = pre_events[-1]
                events = [(slice_start, _k0, _a0, _b0), *post_events]
            else:
                events = list(post_events) if post_events else [(slice_start, "dc", 0.0, 0.0)]
            self.pin_events[pin] = list(events)
            if len(events) == 2 and abs(events[0][0] - slice_start) <= 1e-6 and (events[1][0] - events[0][0]) <= 0.5:
                events = [events[1]]
            if len(events) == 1:
                _, kind, a, b = events[0]
                if kind == "dc":
                    drives.append(PinDrive(pin_id=pin, mode="dc", v_low=0.0, v_high=a, duty=1.0))
                    pin_states[pin] = {
                        "mode": "OUTPUT",
                        "voltage": round(a, 3),
                        "logic": "HIGH" if a >= self.vcc * 0.5 else "LOW",
                    }
                else:
                    avg_v = a * self.vcc
                    ep_info = self.pwm_epochs_ms.get(pin)
                    phase_s = 0.0
                    if ep_info is not None and b > 0:
                        elapsed_s = max(0.0, (self._slice_start_ms - ep_info[1]) / 1000.0)
                        phase_s = elapsed_s % (1.0 / b)
                    drives.append(PinDrive(pin_id=pin, mode="pwm", v_low=0.0, v_high=self.vcc, duty=a, frequency=b, phase_offset_s=phase_s))
                    pin_states[pin] = {
                        "mode": f"PWM ({int(b)} Hz)",
                        "voltage": round(avg_v, 3),
                        "duty_pct": round(a * 100.0, 1),
                    }
                continue

            pwl: list[tuple[float, float]] = []
            end_ms = max(self.time_ms, self.stop_time_ms, slice_start)
            for idx, (t0_ms, kind, a, b) in enumerate(events):
                t1_ms = events[idx + 1][0] if idx + 1 < len(events) else end_ms
                t0_s = max(0.0, (t0_ms - slice_start) / 1000.0)
                t1_s = max(t0_s, (t1_ms - slice_start) / 1000.0)
                if kind == "dc":
                    if pwl and abs(pwl[-1][1] - a) > 1e-6:
                        pwl.append((max(pwl[-1][0] + 1e-7, t0_s), a))
                    elif not pwl:
                        pwl.append((t0_s, a))
                    if t1_s > pwl[-1][0]:
                        pwl.append((t1_s, a))
                else:
                    span_s = max(0.0, t1_s - t0_s)
                    if span_s <= 0.0:
                        continue
                    raw_period = 1.0 / max(b, 1.0)
                    # Cap carrier at 250 Hz (0.004 s) with symmetric slew edges to avoid 100 ns SPICE breakpoint storms
                    eff_period = max(raw_period, 0.004)
                    max_cycles = 300
                    est_cycles = span_s / eff_period
                    period = eff_period if est_cycles <= max_cycles else (span_s / max_cycles)
                    tr = min(2.5e-5, period * 0.05)
                    ep_info = self.pwm_epochs_ms.get(pin)
                    ep_rel_s = ((ep_info[1] - self._slice_start_ms) / 1000.0) if ep_info is not None else t0_s
                    phase_at_t0 = ((t0_s - ep_rel_s) % period) if period > 0 else 0.0
                    t_cur = t0_s - phase_at_t0
                    while t_cur < t1_s - 1e-9:
                        t_high_end = t_cur + period * a
                        t_next = t_cur + period
                        seg_hi_start = max(t0_s, t_cur)
                        seg_hi_end = min(t1_s, t_high_end)
                        if seg_hi_end > seg_hi_start + 1e-9:
                            if not pwl:
                                pwl.append((seg_hi_start, self.vcc))
                            else:
                                t_on = max(pwl[-1][0] + 1e-7, min(t1_s, seg_hi_start + tr))
                                pwl.append((t_on, self.vcc))
                            t_hold = max(pwl[-1][0] + 1e-7, seg_hi_end)
                            if t_hold <= t1_s:
                                pwl.append((t_hold, self.vcc))
                        seg_lo_start = max(t0_s, t_high_end)
                        seg_lo_end = min(t1_s, t_next)
                        if seg_lo_end > seg_lo_start + 1e-9:
                            if not pwl:
                                pwl.append((seg_lo_start, 0.0))
                            else:
                                t_off = max(pwl[-1][0] + 1e-7, min(t1_s, seg_lo_start + tr))
                                pwl.append((t_off, 0.0))
                            if seg_lo_end > pwl[-1][0] + 1e-7:
                                pwl.append((seg_lo_end, 0.0))
                        if t_next <= t_cur:
                            break
                        t_cur = t_next

            if not pwl:
                pwl = [(0.0, 0.0)]
            avg_v = sum(v for _, v in pwl) / len(pwl)
            drives.append(
                PinDrive(
                    pin_id=pin,
                    mode="pwl",
                    v_low=min(v for _, v in pwl),
                    v_high=max(v for _, v in pwl),
                    duty=avg_v / max(self.vcc, 1e-6),
                    pwl_points=pwl,
                )
            )
            last_v = pwl[-1][1]
            pin_states[pin] = {
                "mode": "OUTPUT (Dynamic)",
                "voltage": round(last_v, 3),
                "logic": "HIGH" if last_v >= self.vcc * 0.5 else "LOW",
            }

        servos_summary = [
            {
                "name": s.name,
                "pin": s.pin_id,
                "angle": s.angle,
                "pulse_us": s.pulse_us,
                "attached": s.attached,
            }
            for s in self.servos.values()
        ]
        virtual_displays = {}
        if self.wire.oled_lines or self.wire.oled_frames or self.wire.oled_by_addr:
            virtual_displays["oled"] = copy.deepcopy({
                "type": "SSD1306 128x64 OLED (0x3C)",
                "lines": self.wire.oled_lines,
                "frames": self.wire.oled_frames,
                "by_addr": self.wire.oled_by_addr,
            })
        if self.wire.lcd_lines or self.wire.lcd_frames:
            virtual_displays["lcd"] = {
                "type": "PCF8574 16x2 LCD (0x27)",
                "lines": self.wire.lcd_lines,
                "frames": self.wire.lcd_frames,
            }
        neopixel_state = {}
        if self.neopixel_frames:
            last_np = self.neopixel_frames[-1]
            neopixel_state = {
                "pin": last_np.get("pin"),
                "pixels": last_np.get("pixels", []),
                "brightness": last_np.get("brightness", 100.0),
                "frames": self.neopixel_frames,
            }
        tm1637_state = {}
        if self.tm1637_by_pins or self.tm1637_frames:
            tm1637_state = {
                "by_pins": {k: dict(v) for k, v in self.tm1637_by_pins.items()},
                "frames": list(self.tm1637_frames),
            }
        max7219_state = {}
        if self.max7219_by_pins or self.max7219_frames:
            max7219_state = {
                "by_pins": {k: dict(v) for k, v in self.max7219_by_pins.items()},
                "frames": list(self.max7219_frames),
            }

        serialized_drives = [
            {
                "port_id": d.pin_id,
                "mode": d.mode,
                "v_low": round(d.v_low, 4),
                "v_high": round(d.v_high, 4),
                "duty": round(d.duty, 4),
                "frequency": round(d.frequency, 2),
                "timeline": list(d.pwl_points) if d.pwl_points else [(0.0, d.v_high if d.mode == "dc" else d.v_low)],
            }
            for d in drives
        ]
        serial_text = "\n".join(item["text"] for item in self.serial_lines)
        return McuExecutionReport(
            drives=drives,
            serial_output=serial_text,
            serial_lines=self.serial_lines,
            pin_states=pin_states,
            diagnostics=self.diagnostics,
            has_inputs=has_inputs,
            servos=servos_summary,
            i2c_transactions=self.wire.transactions,
            spi_transactions=self.spi.transactions,
            virtual_displays=virtual_displays,
            neopixel_state=neopixel_state,
            tm1637_state=tm1637_state,
            max7219_state=max7219_state,
            pin_drives=serialized_drives,
        )


def _is_micropython(code: str) -> bool:
    return bool(re.search(r"^\s*(?:from\s+machine\s+import|import\s+(?:machine|time|utime)|def\s+\w+\s*\(|while\s+True\s*:)", code, re.M))


_ACTIVE_MCU_STORE: ContextVar[dict[str, dict[str, Any]] | None] = ContextVar("_ACTIVE_MCU_STORE", default=None)


import contextvars as _ctxvars
_ACTIVE_SIM_NONCE = _ctxvars.ContextVar("_ACTIVE_SIM_NONCE", default=None)




class _PeripheralProxy:
    def __init__(self, ctrl: Any):
        self._ctrl = ctrl

    def __getattr__(self, name: str) -> Any:
        return getattr(self._ctrl, name)

    def __getitem__(self, idx: int) -> Any:
        return tuple(self._ctrl.pixels[int(idx)])

    def __setitem__(self, idx: int, val: Any) -> None:
        if isinstance(val, (tuple, list)) and len(val) >= 3:
            self._ctrl.setPixelColor(int(idx), int(val[0]), int(val[1]), int(val[2]))

    def __len__(self) -> int:
        return len(self._ctrl.pixels)


def _clone_controller_obj(ctrl: Any, mcu_copy: Any) -> Any:
    cls = type(ctrl)
    c = cls.__new__(cls)
    c.__dict__.update(ctrl.__dict__)
    if hasattr(c, "mcu"):
        c.mcu = mcu_copy
    if isinstance(getattr(c, "lines", None), list):
        c.lines = list(c.lines)
    if isinstance(getattr(c, "fb", None), bytearray):
        c.fb = bytearray(c.fb)
    if isinstance(getattr(c, "cfb", None), bytearray):
        c.cfb = bytearray(c.cfb)
    if isinstance(getattr(c, "pixels", None), list):
        c.pixels = [list(px) if isinstance(px, list) else px for px in c.pixels]
    return c


_IMMUTABLE_STATE_KEYS = frozenset({
    "setup_stmts", "loop_stmts", "functions", "ast", "compiled_code",
    "struct_defs", "class_defs", "enum_defs", "const_env",
})


def _clone_state_entry(entry: dict[str, Any]) -> dict[str, Any]:
    mcu_src = entry.get("mcu")
    if mcu_src is not None and hasattr(mcu_src, "clone"):
        mcu_copy = mcu_src.clone()
    else:
        mcu_copy = copy.deepcopy(mcu_src) if mcu_src is not None else None
        if mcu_copy is not None:
            if hasattr(mcu_copy, "wire") and hasattr(mcu_copy.wire, "mcu"):
                mcu_copy.wire.mcu = mcu_copy
            if hasattr(mcu_copy, "spi") and hasattr(mcu_copy.spi, "mcu"):
                mcu_copy.spi.mcu = mcu_copy
    out: dict[str, Any] = {}
    for k, v in entry.items():
        if k in {"_nonce", "_snap", "_cached_reports"}:
            continue
        if k == "mcu":
            out["mcu"] = mcu_copy
        elif k in _IMMUTABLE_STATE_KEYS:
            out[k] = v
        elif k in {"env", "global_env"} and isinstance(v, dict):
            env_copy: dict[str, Any] = {}
            for ek, ev in v.items():
                if ek == "Wire" and mcu_copy is not None:
                    env_copy[ek] = mcu_copy.wire
                elif ek == "SPI" and mcu_copy is not None:
                    env_copy[ek] = mcu_copy.spi
                elif isinstance(ev, ServoController) and mcu_copy is not None:
                    srv_obj = mcu_copy.servos.get(ev.name)
                    if srv_obj is None:
                        srv_obj = _clone_controller_obj(ev, mcu_copy)
                        mcu_copy.servos[ev.name] = srv_obj
                    srv_obj.mcu = mcu_copy
                    env_copy[ek] = srv_obj
                elif hasattr(ev, "_ctrl") and getattr(ev, "_ctrl", None) is not None:
                    env_copy[ek] = _PeripheralProxy(_clone_controller_obj(ev._ctrl, mcu_copy))
                elif hasattr(ev, "mcu"):
                    env_copy[ek] = _clone_controller_obj(ev, mcu_copy)
                elif isinstance(ev, (int, float, str, bool, bytes, type(None))):
                    env_copy[ek] = ev
                elif isinstance(ev, bytearray):
                    env_copy[ek] = bytearray(ev)
                elif isinstance(ev, list):
                    env_copy[ek] = list(ev)
                elif isinstance(ev, dict):
                    env_copy[ek] = dict(ev)
                elif isinstance(ev, set):
                    env_copy[ek] = set(ev)
                elif isinstance(ev, tuple):
                    env_copy[ek] = ev
            out[k] = env_copy
        elif isinstance(v, (int, float, str, bool, bytes, tuple, type(None))):
            out[k] = v
        elif isinstance(v, list):
            out[k] = list(v)
        elif isinstance(v, dict):
            out[k] = dict(v)
        else:
            try:
                out[k] = copy.deepcopy(v)
            except Exception:
                out[k] = v
    return out


def run_mcu_firmware(
    firmware: str,
    vcc: float,
    port_ids: list[str],
    stop_time_ms: float = 20.0,
    adc_bits: int = 10,
    sense_voltages: dict[str, float] | None = None,
    sense_waveforms: dict[str, list[tuple[float, float]]] | None = None,
    peripherals: list[dict[str, Any]] | None = None,
) -> McuExecutionReport:
    code = (firmware or "").strip()
    store = _ACTIVE_MCU_STORE.get()
    state_entry: dict[str, Any] | None = None

    if store is not None and code:
        key_raw = f"{code}|{','.join(sorted(port_ids))}"
        mcu_key = hashlib.sha256(key_raw.encode("utf-8")).hexdigest()[:20]
        sim_nonce = _ACTIVE_SIM_NONCE.get()
        sense_sig = (round(float(stop_time_ms), 6), bool(sense_voltages), bool(sense_waveforms))
        state_entry = store.get(mcu_key)
        if state_entry is not None and sim_nonce:
            if state_entry.get("_nonce") == sim_nonce:
                cached_reports = state_entry.setdefault("_cached_reports", {})
                if sense_sig in cached_reports:
                    _cr = cached_reports[sense_sig]
                    return dataclasses.replace(
                        _cr,
                        pin_drives=list(_cr.pin_drives),
                        pin_states={k: dict(v) for k, v in _cr.pin_states.items()},
                        serial_lines=[dict(x) for x in _cr.serial_lines],
                        diagnostics=list(_cr.diagnostics),
                    )
                if "_snap" in state_entry:
                    restored = _clone_state_entry(state_entry["_snap"])
                    restored["_nonce"] = sim_nonce
                    restored["_snap"] = state_entry["_snap"]
                    restored["_cached_reports"] = cached_reports
                    store[mcu_key] = restored
                    state_entry = restored
            else:
                snap_copy = _clone_state_entry(state_entry)
                state_entry["_nonce"] = sim_nonce
                state_entry["_snap"] = snap_copy
                state_entry["_cached_reports"] = {}
        if state_entry is None:
            mcu = VirtualMicrocontroller(
                vcc=vcc,
                port_ids=port_ids,
                stop_time_ms=stop_time_ms,
                adc_bits=adc_bits,
                sense_voltages=sense_voltages,
                sense_waveforms=sense_waveforms,
                peripherals=peripherals,
            )
            state_entry = {"mcu": mcu}
            if sim_nonce:
                state_entry["_nonce"] = sim_nonce
                state_entry["_snap"] = _clone_state_entry({"mcu": mcu})
            store[mcu_key] = state_entry
        else:
            mcu = state_entry["mcu"]
            slice_start = float(mcu.time_ms)
            mcu.sense_voltages = dict(sense_voltages or {})
            mcu.sense_waveforms = dict(sense_waveforms or {})
            mcu.peripherals = list(peripherals or [])
            mcu._wall_start = time.monotonic()
            mcu.stop_time_ms = slice_start + max(float(stop_time_ms), 1e-4)
            # Re-anchor pin_events to the current slice start while holding each pin's last output state
            for pin, evs in list(mcu.pin_events.items()):
                if evs:
                    last_ev = evs[-1]
                    mcu.pin_events[pin] = [(slice_start, last_ev[1], last_ev[2], last_ev[3])]
            mcu.neopixel_frames.clear()
            mcu.servo_events.clear()
            mcu.tm1637_frames.clear()
            mcu.max7219_frames.clear()
            mcu.wire.oled_frames.clear()
            mcu.wire.lcd_frames.clear()
            for _addr_slot in mcu.wire.oled_by_addr.values():
                if isinstance(_addr_slot, dict) and isinstance(_addr_slot.get("frames"), list):
                    _addr_slot["frames"].clear()
            if len(mcu.serial_lines) > 120:
                del mcu.serial_lines[:-60]
    else:
        mcu = VirtualMicrocontroller(
            vcc=vcc,
            port_ids=port_ids,
            stop_time_ms=stop_time_ms,
            adc_bits=adc_bits,
            sense_voltages=sense_voltages,
            sense_waveforms=sense_waveforms,
            peripherals=peripherals,
        )

    slice_offset_ms = float(mcu.time_ms)
    mcu._slice_start_ms = slice_offset_ms
    mcu.stop_time_ms = slice_offset_ms + float(stop_time_ms)
    mcu.max_loops = max(int(getattr(mcu, 'max_loops', 2000)), 2000)
    if code:
        try:
            if _is_micropython(code):
                execute_mpy_firmware(code, mcu, persistent_state=state_entry)
            else:
                execute_cpp_firmware(code, mcu, persistent_state=state_entry)
        except Exception as exc:
            mcu.diagnostics.append(f"Firmware runtime error: {exc}")

    # Normalize slice timestamps to [0, stop_time_ms] for ngspice while preserving mcu.time_ms clock
    if state_entry is not None and slice_offset_ms > 0.0:
        orig_events = {p: list(evs) for p, evs in mcu.pin_events.items()}
        orig_np = [dict(fr) for fr in mcu.neopixel_frames]
        orig_oled = [dict(fr) for fr in mcu.wire.oled_frames]
        orig_lcd = [dict(fr) for fr in mcu.wire.lcd_frames]
        orig_oled_addr = {
            k: [dict(fr) for fr in v.get("frames", [])]
            for k, v in mcu.wire.oled_by_addr.items()
            if isinstance(v, dict)
        }
        orig_stop = mcu.stop_time_ms
        try:
            mcu.stop_time_ms = max(float(stop_time_ms), 1e-4)
            for p, evs in mcu.pin_events.items():
                mcu.pin_events[p] = [
                    (max(0.0, t - slice_offset_ms), mode, v, freq)
                    for (t, mode, v, freq) in evs
                ]
            _shifted_fr_ids: set[int] = set()
            for _flist in (
                mcu.neopixel_frames,
                mcu.wire.oled_frames,
                mcu.wire.lcd_frames,
                *(
                    v.get("frames", [])
                    for v in mcu.wire.oled_by_addr.values()
                    if isinstance(v, dict)
                ),
            ):
                for fr in _flist:
                    if isinstance(fr, dict) and "time_ms" in fr and id(fr) not in _shifted_fr_ids:
                        _shifted_fr_ids.add(id(fr))
                        fr["time_ms"] = round(max(0.0, float(fr.get("time_ms", 0.0)) - slice_offset_ms), 6)
            res_fin = mcu.finalize()
            if state_entry is not None and sim_nonce:
                state_entry.setdefault("_cached_reports", {})[sense_sig] = copy.deepcopy(res_fin)
            return res_fin
        finally:
            mcu.stop_time_ms = orig_stop
            mcu.pin_events = orig_events
            mcu.neopixel_frames = orig_np
            mcu.wire.oled_frames = orig_oled
            mcu.wire.lcd_frames = orig_lcd
            for k, frs in orig_oled_addr.items():
                if k in mcu.wire.oled_by_addr and isinstance(mcu.wire.oled_by_addr[k], dict):
                    mcu.wire.oled_by_addr[k]["frames"] = frs
            mcu.wire.oled_frames = orig_oled
            mcu.wire.lcd_frames = orig_lcd
            for k, frs in orig_oled_addr.items():
                if k in mcu.wire.oled_by_addr and isinstance(mcu.wire.oled_by_addr[k], dict):
                    mcu.wire.oled_by_addr[k]["frames"] = frs

    return mcu.finalize()

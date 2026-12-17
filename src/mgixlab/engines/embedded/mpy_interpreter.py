import ast
import math
from typing import Any


class _StopMicroPython(Exception):
    pass


class _ReturnMicroPython(Exception):
    def __init__(self, value: Any = None):
        self.value = value


def execute_mpy_firmware(code: str, mcu, persistent_state: dict[str, Any] | None = None) -> None:
    tree = ast.parse(code)

    class PinObj:
        OUT = "OUTPUT"
        IN = "INPUT"
        PULL_UP = "INPUT_PULLUP"

        def __init__(self, pin_id, mode="INPUT", pull=None):
            self.pin_id = pin_id
            effective_mode = pull if pull == "INPUT_PULLUP" else mode
            mcu.pin_mode(pin_id, effective_mode)

        def value(self, val=None):
            if val is None:
                return mcu.digital_read(self.pin_id)
            mcu.digital_write(self.pin_id, val)
            return None

        def on(self):
            mcu.digital_write(self.pin_id, 1)

        def off(self):
            mcu.digital_write(self.pin_id, 0)

        def toggle(self):
            cur = mcu.get_output_level(self.pin_id)
            mcu.digital_write(self.pin_id, 0 if cur else 1)

    class PWMObj:
        def __init__(self, pin_obj, freq=1000, duty_u16=None, duty=None):
            self.pin_id = pin_obj.pin_id if isinstance(pin_obj, PinObj) else pin_obj
            self._freq = float(freq)
            if duty_u16 is not None:
                self._duty_255 = int(round((float(duty_u16) / 65535.0) * 255.0))
            elif duty is not None:
                self._duty_255 = int(round((float(duty) / 1023.0) * 255.0))
            else:
                self._duty_255 = 128
            mcu.set_pwm(self.pin_id, self._duty_255 / 255.0, self._freq)

        def freq(self, val=None):
            if val is None:
                return self._freq
            self._freq = float(val)
            mcu.set_pwm(self.pin_id, self._duty_255 / 255.0, self._freq)
            return None

        def duty_u16(self, val=None):
            if val is None:
                return int(self._duty_255 * 65535 / 255)
            ratio = max(0.0, min(1.0, float(val) / 65535.0))
            self._duty_255 = int(round(ratio * 255.0))
            mcu.set_pwm(self.pin_id, ratio, self._freq)
            return None

        def duty(self, val=None):
            if val is None:
                return int(self._duty_255 * 1023 / 255)
            self._duty_255 = int(round((float(val) / 1023.0) * 255.0))
            mcu.set_pwm(self.pin_id, self._duty_255 / 255.0, self._freq)
            return None

        def deinit(self):
            mcu.no_tone(self.pin_id)

    class ADCObj:
        def __init__(self, pin_obj):
            self.pin_id = pin_obj.pin_id if isinstance(pin_obj, PinObj) else pin_obj
            mcu.pin_mode(self.pin_id, "INPUT")

        def read_u16(self):
            raw = mcu.analog_read(self.pin_id)
            return int((raw / max(mcu.adc_max, 1)) * 65535)

        def read(self):
            return mcu.analog_read(self.pin_id)

    class I2CObj:
        def __init__(self, bus_id=0, scl=None, sda=None, freq=400000):
            mcu.wire.begin()

        def scan(self):
            return mcu.wire.scan()

        def writeto(self, addr, buf):
            mcu.wire.beginTransmission(addr)
            if isinstance(buf, (bytes, bytearray)):
                for b in buf:
                    mcu.wire.write(b)
            elif isinstance(buf, str):
                mcu.wire.write(buf)
            elif isinstance(buf, (list, tuple)):
                for b in buf:
                    mcu.wire.write(b)
            else:
                mcu.wire.write(int(buf))
            mcu.wire.endTransmission()

        def readfrom(self, addr, nbytes):
            mcu.wire.requestFrom(addr, nbytes)
            return bytes([mcu.wire.read() & 0xFF for _ in range(nbytes)])

    class SPIObj:
        def __init__(self, bus_id=0, baudrate=1000000, sck=None, mosi=None, miso=None):
            mcu.spi.begin()

        def write(self, buf):
            if isinstance(buf, (bytes, bytearray, list, tuple)):
                for b in buf:
                    mcu.spi.transfer(int(b))
            elif isinstance(buf, str):
                for ch in buf:
                    mcu.spi.transfer(ord(ch))
            else:
                mcu.spi.transfer(int(buf))

        def read(self, nbytes, write_val=0x00):
            return bytes([mcu.spi.transfer(write_val) & 0xFF for _ in range(nbytes)])

    class TimeMod:
        @staticmethod
        def sleep(sec):
            mcu.delay_ms(float(sec) * 1000.0)
            if mcu.should_stop():
                raise _StopMicroPython()

        @staticmethod
        def sleep_ms(ms):
            mcu.delay_ms(float(ms))
            if mcu.should_stop():
                raise _StopMicroPython()

        @staticmethod
        def sleep_us(us):
            mcu.delay_ms(float(us) / 1000.0)
            if mcu.should_stop():
                raise _StopMicroPython()

        @staticmethod
        def ticks_ms():
            return int(mcu.time_ms)

        @staticmethod
        def ticks_us():
            return int(mcu.time_ms * 1000.0)

        @staticmethod
        def ticks_diff(a, b):
            return a - b

    class SSD1306_I2C_Obj:
        def __init__(self, width=128, height=64, i2c=None, addr=0x3C, external_vcc=False):
            from mgixlab.engines.embedded.runtime import OledDisplayController
            self._ctrl = OledDisplayController(mcu)
            self._ctrl.begin(int(addr))

        def __getattr__(self, name):
            return getattr(self._ctrl, name)

    class NeoPixelObj:
        def __init__(self, pin_obj, n=12, bpp=3, timing=1):
            from mgixlab.engines.embedded.runtime import NeoPixelController
            pin_id = pin_obj.pin_id if isinstance(pin_obj, PinObj) else pin_obj
            self._ctrl = NeoPixelController(mcu, pin_id, int(n))
            self._ctrl.begin()

        def __setitem__(self, idx, val):
            if isinstance(val, (tuple, list)) and len(val) >= 3:
                self._ctrl.setPixelColor(int(idx), int(val[0]), int(val[1]), int(val[2]))

        def __getitem__(self, idx):
            return tuple(self._ctrl.pixels[int(idx)])

        def __len__(self):
            return len(self._ctrl.pixels)

        def fill(self, val):
            if isinstance(val, (tuple, list)) and len(val) >= 3:
                for i in range(len(self._ctrl.pixels)):
                    self._ctrl.setPixelColor(i, int(val[0]), int(val[1]), int(val[2]))

        def write(self):
            self._ctrl.show()

        def show(self):
            self._ctrl.show()

    class DHT22Obj:
        def __init__(self, pin_obj):
            from mgixlab.engines.embedded.runtime import DhtSensorController
            pin_id = pin_obj.pin_id if isinstance(pin_obj, PinObj) else pin_obj
            self._ctrl = DhtSensorController(mcu, pin_id, 22)

        def measure(self):
            pass

        def temperature(self):
            return self._ctrl.readTemperature()

        def humidity(self):
            return self._ctrl.readHumidity()

    class MachineMod:
        Pin = PinObj
        PWM = PWMObj
        ADC = ADCObj
        I2C = I2CObj
        SPI = SPIObj

        @staticmethod
        def freq(val=None):
            return 133000000 if val is None else None

        @staticmethod
        def reset():
            mcu.time_ms = 0.0

    import random as _py_random

    def mpy_print(*args, sep=" ", end="\n"):
        mcu.serial_print(sep.join(str(a) for a in args) + end)

    env: dict[str, Any] = {
        "Pin": PinObj,
        "PWM": PWMObj,
        "ADC": ADCObj,
        "I2C": I2CObj,
        "SPI": SPIObj,
        "time": TimeMod(),
        "utime": TimeMod(),
        "print": mpy_print,
        "range": range,
        "len": len,
        "int": int,
        "float": float,
        "str": str,
        "bool": bool,
        "bytes": bytes,
        "bytearray": bytearray,
        "hex": hex,
        "abs": abs,
        "min": min,
        "max": max,
        "round": round,
        "math": math,
        "random": _py_random,
        "urandom": _py_random,
        "machine": MachineMod(),
        "SSD1306_I2C": SSD1306_I2C_Obj,
        "NeoPixel": NeoPixelObj,
        "DHT22": DHT22Obj,
        "ssd1306": type("ssd1306", (), {"SSD1306_I2C": SSD1306_I2C_Obj})(),
        "neopixel": type("neopixel", (), {"NeoPixel": NeoPixelObj})(),
        "dht": type("dht", (), {"DHT22": DHT22Obj, "DHT11": DHT22Obj})(),
        "enumerate": enumerate,
        "zip": zip,
        "list": list,
        "tuple": tuple,
        "dict": dict,
        "set": set,
        "chr": chr,
        "ord": ord,
        "True": True,
        "False": False,
        "None": None,
    }
    funcs: dict[str, ast.FunctionDef] = {}

    def eval_node(node, scopes: list[dict[str, Any]]) -> Any:
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.Name):
            for sc in reversed(scopes):
                if node.id in sc:
                    return sc[node.id]
            return 0
        if isinstance(node, ast.Tuple):
            return tuple(eval_node(e, scopes) for e in node.elts)
        if isinstance(node, ast.List):
            return [eval_node(e, scopes) for e in node.elts]
        if isinstance(node, ast.Dict):
            return {eval_node(k, scopes): eval_node(v, scopes) for k, v in zip(node.keys, node.values)}
        if isinstance(node, ast.Slice):
            return slice(
                eval_node(node.lower, scopes) if node.lower else None,
                eval_node(node.upper, scopes) if node.upper else None,
                eval_node(node.step, scopes) if node.step else None,
            )
        if isinstance(node, ast.IfExp):
            return eval_node(node.body, scopes) if eval_node(node.test, scopes) else eval_node(node.orelse, scopes)
        if isinstance(node, ast.JoinedStr):
            return "".join(str(eval_node(v, scopes)) for v in node.values)
        if isinstance(node, ast.FormattedValue):
            return eval_node(node.value, scopes)
        if isinstance(node, ast.Attribute):
            obj = eval_node(node.value, scopes)
            return getattr(obj, node.attr)
        if isinstance(node, ast.Subscript):
            obj = eval_node(node.value, scopes)
            idx = eval_node(node.slice, scopes)
            return obj[idx]
        if isinstance(node, ast.UnaryOp):
            val = eval_node(node.operand, scopes)
            if isinstance(node.op, ast.Not):
                return not val
            if isinstance(node.op, ast.USub):
                return -val
            return +val
        if isinstance(node, ast.BoolOp):
            if isinstance(node.op, ast.And):
                res = True
                for v in node.values:
                    res = eval_node(v, scopes)
                    if not res:
                        return res
                return res
            res = False
            for v in node.values:
                res = eval_node(v, scopes)
                if res:
                    return res
            return res
        if isinstance(node, ast.BinOp):
            a, b = eval_node(node.left, scopes), eval_node(node.right, scopes)
            op = node.op
            if isinstance(op, ast.Add):
                return a + b
            if isinstance(op, ast.Sub):
                return a - b
            if isinstance(op, ast.Mult):
                return a * b
            if isinstance(op, ast.Div):
                return a / b if b != 0 else 0
            if isinstance(op, ast.FloorDiv):
                return a // b if b != 0 else 0
            if isinstance(op, ast.Mod):
                return a % b if b != 0 else 0
            if isinstance(op, ast.BitAnd):
                return int(a) & int(b)
            if isinstance(op, ast.BitOr):
                return int(a) | int(b)
            if isinstance(op, ast.BitXor):
                return int(a) ^ int(b)
            if isinstance(op, ast.LShift):
                return int(a) << int(b)
            if isinstance(op, ast.RShift):
                return int(a) >> int(b)
            if isinstance(op, ast.Pow):
                return a ** b
        if isinstance(node, ast.Compare):
            left = eval_node(node.left, scopes)
            for op, comp in zip(node.ops, node.comparators):
                right = eval_node(comp, scopes)
                ok = (
                    (left == right) if isinstance(op, ast.Eq)
                    else (left != right) if isinstance(op, ast.NotEq)
                    else (left < right) if isinstance(op, ast.Lt)
                    else (left <= right) if isinstance(op, ast.LtE)
                    else (left > right) if isinstance(op, ast.Gt)
                    else (left >= right)
                )
                if not ok:
                    return False
                left = right
            return True
        if isinstance(node, ast.Call):
            args = [eval_node(a, scopes) for a in node.args]
            kwargs = {kw.arg: eval_node(kw.value, scopes) for kw in node.keywords if kw.arg}
            if isinstance(node.func, ast.Name) and node.func.id in funcs:
                fn_def = funcs[node.func.id]
                local_sc = {arg.arg: (args[i] if i < len(args) else None) for i, arg in enumerate(fn_def.args.args)}
                try:
                    for st in fn_def.body:
                        exec_stmt(st, [env, local_sc])
                except _ReturnMicroPython as ret:
                    return ret.value
                return None
            fn_obj = eval_node(node.func, scopes)
            if callable(fn_obj):
                return fn_obj(*args, **kwargs)
        return None

    def exec_stmt(stmt, scopes: list[dict[str, Any]]):
        if mcu.should_stop():
            raise _StopMicroPython()
        if isinstance(stmt, (ast.Import, ast.ImportFrom)):
            return
        if isinstance(stmt, ast.FunctionDef):
            funcs[stmt.name] = stmt
            return
        if isinstance(stmt, ast.Return):
            val = eval_node(stmt.value, scopes) if stmt.value is not None else None
            raise _ReturnMicroPython(val)
        if isinstance(stmt, ast.Assign):
            val = eval_node(stmt.value, scopes)
            for target in stmt.targets:
                if isinstance(target, ast.Name):
                    scopes[-1][target.id] = val
                elif isinstance(target, (ast.Tuple, ast.List)):
                    seq = list(val)
                    for elt, item in zip(target.elts, seq):
                        if isinstance(elt, ast.Name):
                            scopes[-1][elt.id] = item
                elif isinstance(target, ast.Subscript):
                    obj = eval_node(target.value, scopes)
                    idx = eval_node(target.slice, scopes)
                    obj[idx] = val
        elif isinstance(stmt, ast.AugAssign):
            if isinstance(stmt.target, ast.Name):
                cur = eval_node(stmt.target, scopes)
                rhs = eval_node(stmt.value, scopes)
                if isinstance(stmt.op, ast.Add):
                    scopes[-1][stmt.target.id] = cur + rhs
                elif isinstance(stmt.op, ast.Sub):
                    scopes[-1][stmt.target.id] = cur - rhs
                elif isinstance(stmt.op, ast.Mult):
                    scopes[-1][stmt.target.id] = cur * rhs
        elif isinstance(stmt, ast.Expr):
            eval_node(stmt.value, scopes)
        elif isinstance(stmt, ast.If):
            branch = stmt.body if eval_node(stmt.test, scopes) else stmt.orelse
            for sub in branch:
                exec_stmt(sub, scopes)
        elif isinstance(stmt, ast.For):
            iterable = eval_node(stmt.iter, scopes)
            for item in iterable:
                if mcu.should_stop():
                    raise _StopMicroPython()
                if isinstance(stmt.target, ast.Name):
                    scopes[-1][stmt.target.id] = item
                elif isinstance(stmt.target, (ast.Tuple, ast.List)):
                    for elt, val_item in zip(stmt.target.elts, item):
                        if isinstance(elt, ast.Name):
                            scopes[-1][elt.id] = val_item
                t0 = mcu.time_ms
                for sub in stmt.body:
                    exec_stmt(sub, scopes)
                if mcu.time_ms == t0:
                    mcu.delay_ms(0.25)
        elif isinstance(stmt, ast.While):
            guard = 0
            while eval_node(stmt.test, scopes) and not mcu.should_stop():
                t0 = mcu.time_ms
                for sub in stmt.body:
                    exec_stmt(sub, scopes)
                if mcu.time_ms == t0:
                    mcu.delay_ms(0.25)
                guard += 1
                if guard > 5000:
                    break

    def _is_forever_while(st) -> bool:
        if not isinstance(st, ast.While):
            return False
        t = st.test
        return (isinstance(t, ast.Constant) and bool(t.value)) or (isinstance(t, ast.Name) and t.id == "True")

    if persistent_state is not None and "env" in persistent_state:
        saved_env = persistent_state["env"]
        for k_v, v_obj in saved_env.items():
            if hasattr(v_obj, "_ctrl") and getattr(v_obj, "_ctrl", None) is not None:
                if hasattr(v_obj._ctrl, "mcu"):
                    v_obj._ctrl.mcu = mcu
                env[k_v] = v_obj
            elif k_v not in env:
                env[k_v] = v_obj
        persistent_state["env"] = env
        funcs = persistent_state.get("funcs", funcs)
        while_node = persistent_state.get("while_node")
        try:
            if while_node is not None:
                exec_stmt(while_node, [env])
            elif "loop" in funcs:
                fn_def = funcs["loop"]
                while not mcu.should_stop():
                    t0 = mcu.time_ms
                    for st in fn_def.body:
                        exec_stmt(st, [env, {}])
                    if mcu.time_ms == t0:
                        mcu.delay_ms(0.5)
        except _StopMicroPython:
            pass
        return

    if persistent_state is not None:
        persistent_state["env"] = env
        persistent_state["funcs"] = funcs

    try:
        for stmt in tree.body:
            if persistent_state is not None and _is_forever_while(stmt):
                persistent_state["while_node"] = stmt
            exec_stmt(stmt, [env])
    except _StopMicroPython:
        pass

import math
import re
from dataclasses import dataclass
from typing import Any


class _BreakSignal(Exception):
    pass


class _ContinueSignal(Exception):
    pass


class _ReturnSignal(Exception):
    def __init__(self, value: Any = None):
        self.value = value


@dataclass
class Token:
    kind: str
    value: Any


_KEYWORDS = {
    "if", "else", "for", "while", "return", "true", "false",
    "const", "unsigned", "signed", "static", "volatile",
    "void", "int", "long", "float", "double", "bool", "boolean", "byte", "char", "String",
    "Servo",
    "Adafruit_SSD1306", "Adafruit_NeoPixel", "TM1637Display", "LedControl", "MD_MAX72XX", "Keypad", "DHT", "MPU6050", "LiquidCrystal_I2C", "LiquidCrystal",
}

_TYPES = {"void", "int", "long", "float", "double", "bool", "boolean", "byte", "char", "String", "Servo", "Adafruit_SSD1306", "Adafruit_NeoPixel", "TM1637Display", "LedControl", "MD_MAX72XX", "Keypad", "DHT", "MPU6050", "LiquidCrystal_I2C", "LiquidCrystal"}


def _strip_comments_and_defines(code: str) -> tuple[str, dict[str, Any]]:
    defines: dict[str, Any] = {}
    cleaned_lines = []
    for line in code.splitlines():
        m = re.match(r"^\s*#define\s+([A-Za-z_][A-Za-z0-9_]*)\s+(.+?)\s*$", line)
        if m:
            name, raw_val = m.group(1), m.group(2).split("//")[0].strip()
            try:
                defines[name] = int(raw_val, 0)
            except ValueError:
                try:
                    defines[name] = float(raw_val)
                except ValueError:
                    defines[name] = raw_val.strip('"\'')
            continue
        if re.match(r"^\s*#", line):
            continue
        cleaned_lines.append(line)

    src = "\n".join(cleaned_lines)
    out = []
    i = 0
    n = len(src)
    in_str = False
    while i < n:
        ch = src[i]
        if in_str:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(src[i + 1])
                i += 2
                continue
            if ch == '"':
                in_str = False
            i += 1
            continue
        if ch == '"':
            in_str = True
            out.append(ch)
            i += 1
        elif src[i:i + 2] == "//":
            while i < n and src[i] != "\n":
                i += 1
        elif src[i:i + 2] == "/*":
            end = src.find("*/", i + 2)
            i = n if end == -1 else end + 2
        else:
            out.append(ch)
            i += 1
    return "".join(out), defines


def tokenize_cpp(code: str) -> tuple[list[Token], dict[str, Any]]:
    src, defines = _strip_comments_and_defines(code)
    tokens: list[Token] = []
    i = 0
    n = len(src)
    two_char = {"==", "!=", "<=", ">=", "&&", "||", "++", "--", "+=", "-=", "*=", "/=", "<<", ">>"}

    while i < n:
        ch = src[i]
        if ch.isspace():
            i += 1
            continue
        if ch == '"':
            i += 1
            buf = []
            while i < n and src[i] != '"':
                if src[i] == "\\" and i + 1 < n:
                    nxt = src[i + 1]
                    buf.append({"n": "\n", "t": "\t", "r": "\r"}.get(nxt, nxt))
                    i += 2
                else:
                    buf.append(src[i])
                    i += 1
            i += 1
            tokens.append(Token("STR", "".join(buf)))
            continue
        if ch == "'":
            i += 1
            val = src[i] if i < n else ""
            while i < n and src[i] != "'":
                i += 1
            i += 1
            tokens.append(Token("NUM", ord(val) if val else 0))
            continue
        if ch.isdigit():
            m = re.match(r"0[xX][0-9a-fA-F]+|0[bB][01]+|\d+(?:\.\d+)?(?:[eE][+-]?\d+)?", src[i:])
            raw = m.group(0)
            i += len(raw)
            if "." in raw or "e" in raw.lower():
                tokens.append(Token("NUM", float(raw)))
            else:
                tokens.append(Token("NUM", int(raw, 0)))
            continue
        if ch.isalpha() or ch == "_":
            m = re.match(r"[A-Za-z_][A-Za-z0-9_]*", src[i:])
            ident = m.group(0)
            i += len(ident)
            if ident in _KEYWORDS:
                tokens.append(Token("KW", ident))
            else:
                tokens.append(Token("ID", ident))
            continue
        if src[i:i + 2] in two_char:
            tokens.append(Token("OP", src[i:i + 2]))
            i += 2
            continue
        tokens.append(Token("SYM", ch))
        i += 1

    tokens.append(Token("EOF", None))
    return tokens, defines


class CppParser:
    def __init__(self, tokens: list[Token]):
        self.tokens = tokens
        self.pos = 0

    def cur(self) -> Token:
        return self.tokens[self.pos]

    def eat(self, kind: str | None = None, val: Any = None) -> Token:
        tok = self.cur()
        if kind and tok.kind != kind:
            raise SyntaxError(f"Expected {kind}, got {tok}")
        if val is not None and tok.value != val:
            raise SyntaxError(f"Expected {val!r}, got {tok.value!r}")
        self.pos += 1
        return tok

    def match(self, kind: str, val: Any = None) -> bool:
        tok = self.cur()
        if tok.kind == kind and (val is None or tok.value == val):
            self.pos += 1
            return True
        return False

    def _skip_type_qualifiers(self):
        while self.cur().kind == "KW" and self.cur().value in {"const", "unsigned", "signed", "static", "volatile"}:
            self.eat()

    def _is_type_start(self) -> bool:
        idx = self.pos
        while idx < len(self.tokens) and self.tokens[idx].kind == "KW" and self.tokens[idx].value in {
            "const", "unsigned", "signed", "static", "volatile"
        }:
            idx += 1
        return idx < len(self.tokens) and self.tokens[idx].kind == "KW" and self.tokens[idx].value in _TYPES

    def parse_program(self) -> list[tuple]:
        items = []
        while self.cur().kind != "EOF":
            if self._is_type_start():
                items.append(self.parse_decl_or_func())
            else:
                items.append(self.parse_stmt())
        return items

    def parse_decl_or_func(self) -> tuple:
        self._skip_type_qualifiers()
        dtype = self.eat("KW").value
        name = self.eat("ID").value
        if dtype in {"Adafruit_SSD1306", "Adafruit_NeoPixel", "TM1637Display", "LedControl", "MD_MAX72XX", "Keypad", "DHT", "MPU6050", "LiquidCrystal_I2C", "LiquidCrystal"} and self.match("SYM", "("):
            ctor_args = []
            if not self.match("SYM", ")"):
                while True:
                    self.match("SYM", "&")
                    ctor_args.append(self.parse_expr())
                    if not self.match("SYM", ","):
                        break
                self.eat("SYM", ")")
            self.match("SYM", ";")
            return ("obj_decl", dtype, name, ctor_args)
        if self.match("SYM", "("):
            params = []
            if not self.match("SYM", ")"):
                while True:
                    self._skip_type_qualifiers()
                    if self.cur().kind == "KW" and self.cur().value in _TYPES:
                        self.eat()
                    pname = self.eat("ID").value
                    params.append(pname)
                    if not self.match("SYM", ","):
                        break
                self.eat("SYM", ")")
            body = self.parse_block()
            return ("func", name, params, body)
        if self.match("SYM", "["):
            if not self.match("SYM", "]"):
                self.parse_expr()
                self.eat("SYM", "]")
        def _parse_init_rhs():
            if not self.match("SYM", "="):
                return None
            if self.match("SYM", "{"):
                items = []
                if not self.match("SYM", "}"):
                    while True:
                        items.append(self.parse_expr())
                        if not self.match("SYM", ","):
                            break
                    self.eat("SYM", "}")
                return ("init_list", items)
            return self.parse_expr()

        decls = []
        first_init = _parse_init_rhs()
        decls.append((name, first_init))
        while self.match("SYM", ","):
            next_name = self.eat("ID").value
            if self.match("SYM", "["):
                if not self.match("SYM", "]"):
                    self.parse_expr()
                    self.eat("SYM", "]")
            next_init = _parse_init_rhs()
            decls.append((next_name, next_init))
        self.match("SYM", ";")
        if len(decls) == 1:
            return ("var_decl", dtype, name, first_init)
        return ("multi_var_decl", dtype, decls)

    def parse_block(self) -> tuple:
        self.eat("SYM", "{")
        stmts = []
        while not self.match("SYM", "}") and self.cur().kind != "EOF":
            if self._is_type_start():
                stmts.append(self.parse_decl_or_func())
            else:
                stmts.append(self.parse_stmt())
        return ("block", stmts)

    def parse_stmt(self) -> tuple:
        if self.cur().kind == "SYM" and self.cur().value == "{":
            return self.parse_block()
        if self.match("KW", "if"):
            self.eat("SYM", "(")
            cond = self.parse_expr()
            self.eat("SYM", ")")
            then_b = self.parse_stmt()
            else_b = self.parse_stmt() if self.match("KW", "else") else None
            return ("if", cond, then_b, else_b)
        if self.match("KW", "while"):
            self.eat("SYM", "(")
            cond = self.parse_expr()
            self.eat("SYM", ")")
            body = self.parse_stmt()
            return ("while", cond, body)
        if self.match("KW", "for"):
            self.eat("SYM", "(")
            if self.match("SYM", ";"):
                init = None
            elif self._is_type_start():
                save_pos = self.pos
                self._skip_type_qualifiers()
                if self.cur().kind == "KW" and self.cur().value in _TYPES:
                    r_dtype = self.eat("KW").value
                    if self.cur().kind == "ID":
                        r_name = self.eat("ID").value
                        if self.match("SYM", ":"):
                            if self.match("SYM", "{"):
                                items = []
                                if not self.match("SYM", "}"):
                                    while True:
                                        items.append(self.parse_expr())
                                        if not self.match("SYM", ","):
                                            break
                                    self.eat("SYM", "}")
                                iterable = ("init_list", items)
                            else:
                                iterable = self.parse_expr()
                            self.eat("SYM", ")")
                            body = self.parse_stmt()
                            return ("for_range", r_dtype, r_name, iterable, body)
                self.pos = save_pos
                init = self.parse_decl_or_func()
            else:
                init = ("expr", self.parse_expr())
                self.eat("SYM", ";")
            cond = None if self.cur().value == ";" else self.parse_expr()
            self.eat("SYM", ";")
            step = None if self.cur().value == ")" else self.parse_expr()
            self.eat("SYM", ")")
            body = self.parse_stmt()
            return ("for", init, cond, step, body)
        if self.match("KW", "break"):
            self.match("SYM", ";")
            return ("break",)
        if self.match("KW", "continue"):
            self.match("SYM", ";")
            return ("continue",)
        if self.match("KW", "return"):
            val = None if self.cur().value == ";" else self.parse_expr()
            self.match("SYM", ";")
            return ("return", val)
        if self.match("SYM", ";"):
            return ("noop",)
        expr = self.parse_expr()
        self.match("SYM", ";")
        return ("expr", expr)

    def parse_expr(self) -> tuple:
        return self.parse_assign()

    def parse_assign(self) -> tuple:
        left = self.parse_ternary()
        if (self.cur().kind == "SYM" and self.cur().value == "=") or (
            self.cur().kind == "OP" and self.cur().value in {"+=", "-=", "*=", "/="}
        ):
            op = self.eat().value
            right = self.parse_assign()
            return ("assign", op, left, right)
        return left

    def parse_ternary(self) -> tuple:
        cond = self.parse_or()
        if self.match("SYM", "?"):
            then_expr = self.parse_expr()
            self.eat("SYM", ":")
            else_expr = self.parse_assign()
            return ("ternary", cond, then_expr, else_expr)
        return cond

    def parse_or(self) -> tuple:
        node = self.parse_and()
        while self.match("OP", "||"):
            node = ("bin", "||", node, self.parse_and())
        return node

    def parse_and(self) -> tuple:
        node = self.parse_bit_or()
        while self.match("OP", "&&"):
            node = ("bin", "&&", node, self.parse_bit_or())
        return node

    def parse_bit_or(self) -> tuple:
        node = self.parse_bit_and()
        while self.cur().kind == "SYM" and self.cur().value == "|":
            self.eat()
            node = ("bin", "|", node, self.parse_bit_and())
        return node

    def parse_bit_and(self) -> tuple:
        node = self.parse_eq()
        while self.cur().kind == "SYM" and self.cur().value == "&":
            self.eat()
            node = ("bin", "&", node, self.parse_eq())
        return node

    def parse_eq(self) -> tuple:
        node = self.parse_rel()
        while self.cur().kind == "OP" and self.cur().value in {"==", "!="}:
            op = self.eat().value
            node = ("bin", op, node, self.parse_rel())
        return node

    def parse_rel(self) -> tuple:
        node = self.parse_shift()
        while (self.cur().kind == "SYM" and self.cur().value in {"<", ">"}) or (
            self.cur().kind == "OP" and self.cur().value in {"<=", ">="}
        ):
            op = self.eat().value
            node = ("bin", op, node, self.parse_shift())
        return node

    def parse_shift(self) -> tuple:
        node = self.parse_add()
        while self.cur().kind == "OP" and self.cur().value in {"<<", ">>"}:
            op = self.eat().value
            node = ("bin", op, node, self.parse_add())
        return node

    def parse_add(self) -> tuple:
        node = self.parse_mul()
        while self.cur().kind == "SYM" and self.cur().value in {"+", "-"}:
            op = self.eat().value
            node = ("bin", op, node, self.parse_mul())
        return node

    def parse_mul(self) -> tuple:
        node = self.parse_unary()
        while self.cur().kind == "SYM" and self.cur().value in {"*", "/", "%"}:
            op = self.eat().value
            node = ("bin", op, node, self.parse_unary())
        return node

    def parse_unary(self) -> tuple:
        if self.cur().kind == "SYM" and self.cur().value in {"!", "-", "+", "~"}:
            op = self.eat().value
            return ("unary", op, self.parse_unary())
        if self.cur().kind == "OP" and self.cur().value in {"++", "--"}:
            op = self.eat().value
            return ("pre", op, self.parse_unary())
        return self.parse_postfix()

    def parse_postfix(self) -> tuple:
        node = self.parse_primary()
        while True:
            if self.match("SYM", "("):
                args = []
                if not self.match("SYM", ")"):
                    while True:
                        args.append(self.parse_expr())
                        if not self.match("SYM", ","):
                            break
                    self.eat("SYM", ")")
                node = ("call", node, args)
            elif self.match("SYM", "["):
                idx_expr = self.parse_expr()
                self.eat("SYM", "]")
                node = ("index", node, idx_expr)
            elif self.match("SYM", "."):
                member = self.eat("ID").value
                node = ("attr", node, member)
            elif self.cur().kind == "OP" and self.cur().value in {"++", "--"}:
                op = self.eat().value
                node = ("post", op, node)
            else:
                break
        return node

    def parse_primary(self) -> tuple:
        tok = self.cur()
        if tok.kind == "NUM":
            self.eat()
            return ("lit", tok.value)
        if tok.kind == "STR":
            self.eat()
            return ("lit", tok.value)
        if tok.kind == "KW" and tok.value in {"true", "false"}:
            self.eat()
            return ("lit", 1 if tok.value == "true" else 0)
        if tok.kind == "KW" and tok.value == "String":
            self.eat()
            return ("var", "String")
        if tok.kind == "ID":
            self.eat()
            return ("var", tok.value)
        if self.match("SYM", "("):
            expr = self.parse_expr()
            self.eat("SYM", ")")
            return expr
        raise SyntaxError(f"Unexpected token in expression: {tok}")



def _try_parse_c_array_decl(stmt: str, env: dict) -> bool:
    m = re.match(
        r"^(?:const\s+|static\s+|volatile\s+)*"
        r"(?:unsigned\s+|signed\s+)?"
        r"(?:int|uint8_t|int8_t|uint16_t|int16_t|uint32_t|int32_t|long|short|byte|char|float|double|bool|boolean)\s+"
        r"([A-Za-z_][A-Za-z0-9_]*)\s*\[[^\]]*\]\s*=\s*\{(.*)\}\s*;?$",
        stmt.strip(),
        re.DOTALL,
    )
    if not m:
        return False
    var_name, inner = m.group(1), m.group(2).strip()
    if not inner:
        env[var_name] = []
        return True
    items = []
    for tok in inner.split(","):
        t = tok.strip()
        if not t:
            continue
        try:
            if t.lower().startswith("0x"):
                items.append(int(t, 16))
            elif "." in t or "e" in t.lower():
                items.append(float(t))
            elif t in ("true", "HIGH"):
                items.append(1)
            elif t in ("false", "LOW"):
                items.append(0)
            else:
                items.append(int(t))
        except Exception:
            items.append(t.strip('"\''))
    env[var_name] = items
    return True


_PARSED_CPP_CACHE: dict[str, tuple[list[Any], dict[str, Any]]] = {}


def _get_parsed_cpp(code: str) -> tuple[list[Any], dict[str, Any]]:
    cached = _PARSED_CPP_CACHE.get(code)
    if cached is not None:
        return cached
    tokens, defines = tokenize_cpp(code)
    program = CppParser(tokens).parse_program()
    if len(_PARSED_CPP_CACHE) >= 256:
        _PARSED_CPP_CACHE.clear()
    _PARSED_CPP_CACHE[code] = (program, defines)
    return program, defines


def execute_cpp_firmware(code: str, mcu, persistent_state: dict[str, Any] | None = None) -> None:
    _sc = code.strip()
    _m_sk = re.match(r"^sketch\s*\{", _sc)
    if _m_sk and _sc.endswith("}"):
        code = _sc[_m_sk.end():-1]
    program, defines = _get_parsed_cpp(code)

    global_env: dict[str, Any] = {
        "HIGH": 1,
        "SSD1306_WHITE": 1, "WHITE": 1, "SSD1306_RED": 2, "RED": 2, "SSD1306_GREEN": 3, "GREEN": 3, "SSD1306_CYAN": 4, "CYAN": 4, "SSD1306_YELLOW": 5, "YELLOW": 5, "SSD1306_ORANGE": 6, "ORANGE": 6, "SSD1306_PURPLE": 7, "PURPLE": 7, "SSD1306_MAGENTA": 8, "MAGENTA": 8, "SSD1306_BLUE": 9, "BLUE": 9,
        "SSD1306_BLACK": 0, "BLACK": 0,
        "SSD1306_INVERSE": 2, "INVERSE": 2,
        "SSD1306_SWITCHCAPVCC": 2, "SSD1306_EXTERNALVCC": 1,
        "LOW": 0,
        "INPUT": "INPUT",
        "OUTPUT": "OUTPUT",
        "INPUT_PULLUP": "INPUT_PULLUP",
        "LED_BUILTIN": "LED_BUILTIN",
        "RISING": "RISING",
        "FALLING": "FALLING",
        "CHANGE": "CHANGE",
        "MSBFIRST": 1,
        "LSBFIRST": 0,
        "SPI_MODE0": 0,
        "DEC": 10,
        "HEX": 16,
        "OCT": 8,
        "BIN": 2,
        "Wire": mcu.wire,
        "SPI": mcu.spi,
        "FC16_HW": 3, "PAROLA_HW": 0, "GENERIC_HW": 1, "ICSTATION_HW": 2,
        "makeKeymap": lambda m: m,
        "shiftOut": lambda d, c, order, val: [(mcu.digital_write(d, ((int(val) >> (7 - i if order else i)) & 1)), mcu.digital_write(c, 1), mcu.digital_write(c, 0)) for i in range(8)],
        "SSD1306_SWITCHCAPVCC": 2, "WHITE": 1, "BLACK": 0,
        "DHT22": 22, "DHT11": 11, "NEO_GRB": 6, "NEO_KHZ800": 800,
        **{f"A{i}": f"A{i}" for i in range(16)},
        **defines,
    }
    functions: dict[str, tuple[list[str], tuple]] = {}

    def lookup(env_stack: list[dict[str, Any]], name: str) -> Any:
        for scope in reversed(env_stack):
            if name in scope:
                return scope[name]
        if re.match(r"^(?:PA|PB|PC|GPIO|GP|D|A)\d+$", name, re.I):
            return name
        return 0

    def assign_var(env_stack: list[dict[str, Any]], name: str, value: Any):
        for scope in reversed(env_stack):
            if name in scope:
                scope[name] = value
                return
        env_stack[-1][name] = value

    def eval_expr(node: tuple, env_stack: list[dict[str, Any]]) -> Any:
        kind = node[0]
        if kind == "lit":
            return node[1]
        if kind == "init_list":
            return [eval_expr(it, env_stack) for it in node[1]]
        if kind == "ternary":
            return eval_expr(node[2], env_stack) if eval_expr(node[1], env_stack) else eval_expr(node[3], env_stack)
        if kind == "var":
            return lookup(env_stack, node[1])
        if kind == "index":
            arr = eval_expr(node[1], env_stack)
            idx = int(eval_expr(node[2], env_stack))
            if isinstance(arr, (list, tuple, str)) and 0 <= idx < len(arr):
                return arr[idx]
            return 0
        if kind == "attr":
            obj = eval_expr(node[1], env_stack)
            return getattr(obj, node[2], 0)
        if kind == "unary":
            op, sub = node[1], eval_expr(node[2], env_stack)
            if op == "!":
                return 0 if sub else 1
            if op == "-":
                return -sub
            if op == "~":
                return ~int(sub)
            return +sub
        if kind == "pre":
            op, target = node[1], node[2]
            if target[0] == "var":
                cur_val = lookup(env_stack, target[1])
                nxt_val = cur_val + (1 if op == "++" else -1)
                assign_var(env_stack, target[1], nxt_val)
                return nxt_val
            return 0
        if kind == "post":
            op, target = node[1], node[2]
            if target[0] == "var":
                cur_val = lookup(env_stack, target[1])
                assign_var(env_stack, target[1], cur_val + (1 if op == "++" else -1))
                return cur_val
            return 0
        if kind == "assign":
            op, target, rhs_node = node[1], node[2], node[3]
            rhs = eval_expr(rhs_node, env_stack)
            if target[0] == "var":
                name = target[1]
                cur_val = lookup(env_stack, name)
                if op == "=":
                    new_val = rhs
                elif op == "+=":
                    new_val = str(cur_val) + str(rhs) if isinstance(cur_val, str) else cur_val + rhs
                elif op == "-=":
                    new_val = cur_val - rhs
                elif op == "*=":
                    new_val = cur_val * rhs
                else:
                    new_val = cur_val / rhs if rhs != 0 else 0
                assign_var(env_stack, name, new_val)
                return new_val
            if target[0] == "index":
                arr = eval_expr(target[1], env_stack)
                idx = int(eval_expr(target[2], env_stack))
                if isinstance(arr, list) and 0 <= idx < len(arr):
                    arr[idx] = rhs
                return rhs
            return rhs
        if kind == "bin":
            op = node[1]
            if op == "&&":
                return 1 if (eval_expr(node[2], env_stack) and eval_expr(node[3], env_stack)) else 0
            if op == "||":
                return 1 if (eval_expr(node[2], env_stack) or eval_expr(node[3], env_stack)) else 0
            a = eval_expr(node[2], env_stack)
            b = eval_expr(node[3], env_stack)
            if op == "+":
                if isinstance(a, str) or isinstance(b, str):
                    return f"{a}{b}"
                return a + b
            if op == "-":
                return a - b
            if op == "*":
                return a * b
            if op == "/":
                if b == 0:
                    return 0
                return int(a / b) if isinstance(a, int) and isinstance(b, int) else a / b
            if op == "%":
                return a % b if b != 0 else 0
            if op == "&":
                return int(a) & int(b)
            if op == "|":
                return int(a) | int(b)
            if op == "<<":
                return int(a) << int(b)
            if op == ">>":
                return int(a) >> int(b)
            if op == "==":
                return 1 if a == b else 0
            if op == "!=":
                return 1 if a != b else 0
            if op == "<":
                return 1 if a < b else 0
            if op == "<=":
                return 1 if a <= b else 0
            if op == ">":
                return 1 if a > b else 0
            if op == ">=":
                return 1 if a >= b else 0
        if kind == "call":
            args = [eval_expr(a, env_stack) for a in node[2]]
            return call_builtin(node[1], args, env_stack, raw_args=node[2])
        return 0

    def call_builtin(target, args: list[Any], env_stack: list[dict[str, Any]], raw_args: list[tuple] | None = None) -> Any:
        if target[0] == "var":
            fn = target[1]
            if fn == "pinMode" and len(args) >= 2:
                mcu.pin_mode(args[0], args[1])
            elif fn == "digitalWrite" and len(args) >= 2:
                mcu.digital_write(args[0], args[1])
            elif fn == "digitalRead" and len(args) >= 1:
                return mcu.digital_read(args[0])
            elif fn == "analogWrite" and len(args) >= 2:
                mcu.analog_write(args[0], args[1])
            elif fn == "analogRead" and len(args) >= 1:
                return mcu.analog_read(args[0])
            elif fn == "pulseIn" and len(args) >= 2:
                tout = float(args[2]) if len(args) >= 3 else 30000.0
                return mcu.pulse_in(args[0], args[1], tout)
            elif fn == "tone" and len(args) >= 2:
                dur = float(args[2]) if len(args) >= 3 else None
                mcu.tone(args[0], float(args[1]), dur)
            elif fn == "noTone" and len(args) >= 1:
                mcu.no_tone(args[0])
            elif fn == "digitalPinToInterrupt" and len(args) >= 1:
                return args[0]
            elif fn == "attachInterrupt" and len(args) >= 3:
                isr_target = raw_args[1] if (raw_args and len(raw_args) >= 2) else None
                isr_name = isr_target[1] if isinstance(isr_target, tuple) and isr_target[0] == "var" else None
                if isr_name and isr_name in functions:
                    def _run_isr(_fn=isr_name):
                        p_names, f_body = functions[_fn]
                        l_scope = {p: 0 for p in p_names}
                        try:
                            exec_stmt(f_body, [global_env, l_scope])
                        except _ReturnSignal:
                            pass
                    mcu.attach_interrupt(args[0], _run_isr, args[2])
                mcu.diagnostics.append(f"Interrupt attached on pin {args[0]} ({args[2]})")
            elif fn == "delay" and len(args) >= 1:
                mcu.delay_ms(float(args[0]))
            elif fn == "delayMicroseconds" and len(args) >= 1:
                mcu.delay_ms(float(args[0]) / 1000.0)
            elif fn == "millis":
                return int(mcu.time_ms)
            elif fn == "micros":
                return int(mcu.time_ms * 1000.0)
            elif fn == "String" and len(args) >= 1:
                if len(args) >= 2 and args[1] == 16:
                    return hex(int(args[0]))[2:].upper()
                return str(args[0])
            elif fn == "map" and len(args) >= 5:
                x, in_min, in_max, out_min, out_max = [float(a) for a in args[:5]]
                if in_max == in_min:
                    return int(out_min)
                return int((x - in_min) * (out_max - out_min) / (in_max - in_min) + out_min)
            elif fn == "constrain" and len(args) >= 3:
                return max(args[1], min(args[2], args[0]))
            elif fn == "abs" and len(args) >= 1:
                return abs(args[0])
            elif fn == "min" and len(args) >= 2:
                return min(args[0], args[1])
            elif fn == "max" and len(args) >= 2:
                return max(args[0], args[1])
            elif fn == "sqrt" and len(args) >= 1:
                return math.sqrt(max(0.0, float(args[0])))
            elif fn == "sin" and len(args) >= 1:
                return math.sin(float(args[0]))
            elif fn == "cos" and len(args) >= 1:
                return math.cos(float(args[0]))
            elif fn == "tan" and len(args) >= 1:
                return math.tan(float(args[0]))
            elif fn == "pow" and len(args) >= 2:
                return math.pow(float(args[0]), float(args[1]))
            elif fn == "sq" and len(args) >= 1:
                return args[0] * args[0]
            elif fn == "round" and len(args) >= 1:
                return int(round(float(args[0])))
            elif fn == "floor" and len(args) >= 1:
                return int(math.floor(float(args[0])))
            elif fn == "ceil" and len(args) >= 1:
                return int(math.ceil(float(args[0])))
            elif fn == "radians" and len(args) >= 1:
                return math.radians(float(args[0]))
            elif fn == "degrees" and len(args) >= 1:
                return math.degrees(float(args[0]))
            elif fn == "bitRead" and len(args) >= 2:
                return (int(args[0]) >> int(args[1])) & 1
            elif fn == "bitSet" and len(args) >= 2:
                return int(args[0]) | (1 << int(args[1]))
            elif fn == "bitClear" and len(args) >= 2:
                return int(args[0]) & ~(1 << int(args[1]))
            elif fn == "bitWrite" and len(args) >= 3:
                v, b, bitv = int(args[0]), int(args[1]), int(args[2])
                return (v | (1 << b)) if bitv else (v & ~(1 << b))
            elif fn == "bit" and len(args) >= 1:
                return 1 << int(args[0])
            elif fn == "lowByte" and len(args) >= 1:
                return int(args[0]) & 0xFF
            elif fn == "highByte" and len(args) >= 1:
                return (int(args[0]) >> 8) & 0xFF
            elif fn == "random" and len(args) >= 1:
                import random as _rnd
                return _rnd.randrange(0, max(1, int(args[0]))) if len(args) == 1 else _rnd.randrange(int(args[0]), max(int(args[0]) + 1, int(args[1])))
            elif fn == "randomSeed":
                import random as _rnd
                if args:
                    _rnd.seed(int(args[0]))
            elif fn in functions:
                params, body = functions[fn]
                local_scope = {p: (args[i] if i < len(args) else 0) for i, p in enumerate(params)}
                try:
                    exec_stmt(body, [global_env, local_scope])
                except _ReturnSignal as ret:
                    return ret.value
            return 0

        if target[0] == "attr":
            if target[1] == ("var", "Serial"):
                method = target[2]
                if method == "begin":
                    mcu.serial_baud = int(args[0]) if args else 9600
                elif method in {"print", "println"}:
                    if not args:
                        formatted = ""
                    elif len(args) >= 2 and isinstance(args[0], float) and isinstance(args[1], int):
                        formatted = f"{args[0]:.{max(0, args[1])}f}"
                    elif len(args) >= 2 and isinstance(args[0], int) and args[1] in {2, 8, 16}:
                        val_i = int(args[0])
                        formatted = bin(val_i)[2:] if args[1] == 2 else (oct(val_i)[2:] if args[1] == 8 else hex(val_i)[2:].upper())
                    else:
                        formatted = "".join(str(a) for a in args)
                    if method == "print":
                        mcu.serial_print(formatted)
                    else:
                        mcu.serial_println(formatted)
                return 0
            obj = eval_expr(target[1], env_stack)
            method_fn = getattr(obj, target[2], None)
            if callable(method_fn):
                return method_fn(*args)
        return 0

    def exec_stmt(node: tuple, env_stack: list[dict[str, Any]]):
        if mcu.should_stop():
            return
        kind = node[0]
        if kind == "noop":
            return
        if kind == "obj_decl":
            _, dtype, name, ctor_nodes = node
            cargs = [eval_expr(a, env_stack) for a in ctor_nodes]
            from mgixlab.engines.embedded.runtime import (
                OledDisplayController, NeoPixelController, Tm1637DisplayController, Max7219Controller, KeypadController, DhtSensorController, Mpu6050Controller, LcdController,
            )
            if dtype == "Adafruit_SSD1306":
                env_stack[-1][name] = OledDisplayController(mcu)
            elif dtype == "Adafruit_NeoPixel":
                env_stack[-1][name] = NeoPixelController(mcu, count=(cargs[0] if len(cargs) >= 1 else 12), pin=(cargs[1] if len(cargs) >= 2 else 6))
            elif dtype == "TM1637Display":
                env_stack[-1][name] = Tm1637DisplayController(mcu, clk_pin=(cargs[0] if len(cargs) >= 1 else 2), dio_pin=(cargs[1] if len(cargs) >= 2 else 3))
            elif dtype == "LedControl":
                env_stack[-1][name] = Max7219Controller(mcu, din_pin=(cargs[0] if len(cargs) >= 1 else 11), clk_pin=(cargs[1] if len(cargs) >= 2 else 13), cs_pin=(cargs[2] if len(cargs) >= 3 else 10), num_devices=(cargs[3] if len(cargs) >= 4 else 1))
            elif dtype == "MD_MAX72XX":
                if len(cargs) >= 4:
                    env_stack[-1][name] = Max7219Controller(mcu, din_pin=cargs[1], clk_pin=cargs[2], cs_pin=cargs[3])
                else:
                    env_stack[-1][name] = Max7219Controller(mcu, din_pin=11, clk_pin=13, cs_pin=(cargs[1] if len(cargs) >= 2 else 10))
            elif dtype == "Keypad":
                env_stack[-1][name] = KeypadController(mcu, keymap=(cargs[0] if len(cargs) >= 1 else []), row_pins=(cargs[1] if len(cargs) >= 2 else []), col_pins=(cargs[2] if len(cargs) >= 3 else []), rows=(cargs[3] if len(cargs) >= 4 else 4), cols=(cargs[4] if len(cargs) >= 5 else 4))
            elif dtype == "DHT":
                env_stack[-1][name] = DhtSensorController(mcu, pin=(cargs[0] if len(cargs) >= 1 else 2), dtype=(cargs[1] if len(cargs) >= 2 else 22))
            elif dtype == "MPU6050":
                env_stack[-1][name] = Mpu6050Controller(mcu)
            elif dtype in {"LiquidCrystal_I2C", "LiquidCrystal"}:
                env_stack[-1][name] = LcdController(mcu, is_i2c=(dtype == "LiquidCrystal_I2C"))
            return
        if kind == "multi_var_decl":
            _, dtype, decls = node
            for vname, vinit in decls:
                exec_stmt(("var_decl", dtype, vname, vinit), env_stack)
            return
        if kind == "var_decl":
            _, dtype, name, init = node
            if dtype == "Servo":
                env_stack[-1][name] = mcu.create_servo(name)
                return
            if dtype == "MPU6050":
                from mgixlab.engines.embedded.runtime import Mpu6050Controller
                env_stack[-1][name] = Mpu6050Controller(mcu)
                return
            if dtype in {"Adafruit_SSD1306", "Adafruit_NeoPixel", "TM1637Display", "LedControl", "MD_MAX72XX", "Keypad", "DHT", "LiquidCrystal_I2C", "LiquidCrystal"}:
                from mgixlab.engines.embedded.runtime import (
                    OledDisplayController, NeoPixelController, Tm1637DisplayController, Max7219Controller, KeypadController, DhtSensorController, LcdController,
                )
                if dtype == "Adafruit_SSD1306":
                    env_stack[-1][name] = OledDisplayController(mcu)
                elif dtype == "Adafruit_NeoPixel":
                    env_stack[-1][name] = NeoPixelController(mcu)
                elif dtype == "TM1637Display":
                    env_stack[-1][name] = Tm1637DisplayController(mcu)
                elif dtype in {"LedControl", "MD_MAX72XX"}:
                    env_stack[-1][name] = Max7219Controller(mcu)
                elif dtype == "Keypad":
                    env_stack[-1][name] = KeypadController(mcu, [], [], [])
                elif dtype == "DHT":
                    env_stack[-1][name] = DhtSensorController(mcu)
                else:
                    env_stack[-1][name] = LcdController(mcu, is_i2c=(dtype == "LiquidCrystal_I2C"))
                return
            default_val = "" if dtype == "String" else (0.0 if dtype in {"float", "double"} else 0)
            env_stack[-1][name] = eval_expr(init, env_stack) if init is not None else default_val
        elif kind == "expr":
            eval_expr(node[1], env_stack)
        elif kind == "block":
            local_env: dict[str, Any] = {}
            env_stack.append(local_env)
            for st in node[1]:
                if mcu.should_stop():
                    break
                exec_stmt(st, env_stack)
            env_stack.pop()
        elif kind == "if":
            if eval_expr(node[1], env_stack):
                exec_stmt(node[2], env_stack)
            elif node[3] is not None:
                exec_stmt(node[3], env_stack)
        elif kind == "break":
            raise _BreakSignal()
        elif kind == "continue":
            raise _ContinueSignal()
        elif kind == "while":
            guard = 0
            while eval_expr(node[1], env_stack) and not mcu.should_stop():
                t_before = mcu.time_ms
                try:
                    exec_stmt(node[2], env_stack)
                except _ContinueSignal:
                    pass
                except _BreakSignal:
                    break
                if mcu.time_ms == t_before:
                    mcu.delay_ms(0.25)
                guard += 1
                if guard > 5000:
                    break
        elif kind == "for":
            _, init, cond, step, body = node
            loop_scope: dict[str, Any] = {}
            env_stack.append(loop_scope)
            if init is not None:
                exec_stmt(init, env_stack)
            guard = 0
            while (cond is None or eval_expr(cond, env_stack)) and not mcu.should_stop():
                t_before = mcu.time_ms
                try:
                    exec_stmt(body, env_stack)
                except _ContinueSignal:
                    pass
                except _BreakSignal:
                    break
                if step is not None:
                    eval_expr(step, env_stack)
                if mcu.time_ms == t_before:
                    mcu.delay_ms(0.25)
                guard += 1
                if guard > 5000:
                    break
            env_stack.pop()
        elif kind == "return":
            val = eval_expr(node[1], env_stack) if node[1] is not None else None
            raise _ReturnSignal(val)

    if persistent_state is not None and "global_env" in persistent_state:
        global_env = persistent_state["global_env"]
        functions = persistent_state["functions"]
        global_env["Wire"] = mcu.wire
        global_env["SPI"] = mcu.spi
        for _gv in global_env.values():
            if hasattr(_gv, "mcu"):
                _gv.mcu = mcu
            if hasattr(_gv, "name") and hasattr(mcu, "servos") and _gv.name in mcu.servos:
                mcu.servos[_gv.name] = _gv
    else:
        for item in program:
            if item[0] == "func":
                functions[item[1]] = (item[2], item[3])
            else:
                exec_stmt(item, [global_env])

        if "setup" in functions:
            params, body = functions["setup"]
            exec_stmt(body, [global_env, {}])

        if persistent_state is not None:
            persistent_state["global_env"] = global_env
            persistent_state["functions"] = functions

    if "loop" in functions:
        params, body = functions["loop"]
        loop_count = 0
        while not mcu.should_stop() and loop_count < mcu.max_loops:
            t_start = mcu.time_ms
            if hasattr(mcu, "poll_interrupts"):
                mcu.poll_interrupts()
            exec_stmt(body, [global_env, {}])
            loop_count += 1
            if mcu.time_ms == t_start:
                mcu.delay_ms(0.5)

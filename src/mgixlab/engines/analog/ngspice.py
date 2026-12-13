from mgixlab.engines.multiphysics.visual_state import compute_component_visual_states
import math
import os
import re
import numpy as np

_SHM_DIR = "/dev/shm" if os.path.isdir("/dev/shm") and os.access("/dev/shm", os.W_OK) else None
import shutil
import subprocess
import tempfile
from pathlib import Path

from mgixlab.diagnostics.models import Diagnostic
from mgixlab.engines.base import SimulationEngine
from mgixlab.engines.contracts import (
    EngineCapability,
    Measurement,
    MeasurementSeries,
    SimulationRequest,
    SimulationResult,
)
from mgixlab.engines.analog.compiler import compile_analog_ir
from mgixlab.engines.analog.netlist import generate_spice_netlist
from mgixlab.experiments.schema import Experiment




import ctypes
import ctypes.util
import threading

class _NgVecInfo(ctypes.Structure):
    _fields_ = [
        ("v_name", ctypes.c_char_p),
        ("v_type", ctypes.c_int),
        ("v_flags", ctypes.c_short),
        ("v_realdata", ctypes.POINTER(ctypes.c_double)),
        ("v_compdata", ctypes.c_void_p),
        ("v_length", ctypes.c_int),
    ]

_NG_SEND_CHAR = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
_NG_SEND_STAT = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
_NG_CTRL_EXIT = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_int, ctypes.c_bool, ctypes.c_bool, ctypes.c_int, ctypes.c_void_p)

class _InProcessNgspice:
    def __init__(self):
        self.lock = threading.Lock()
        self.lib = None
        self.logs: list[str] = []
        try:
            lib_name = ctypes.util.find_library("ngspice") or "libngspice.so.0"
            lib = ctypes.CDLL(lib_name)

            @_NG_SEND_CHAR
            def _cb_char(msg, ident, ud):
                if msg:
                    self.logs.append(msg.decode("utf-8", errors="replace"))
                return 0

            @_NG_SEND_STAT
            def _cb_stat(msg, ident, ud):
                return 0

            @_NG_CTRL_EXIT
            def _cb_exit(status, imm, quit_exit, ident, ud):
                return 0

            self._cbs = (_cb_char, _cb_stat, _cb_exit)
            lib.ngSpice_Init(_cb_char, _cb_stat, _cb_exit, None, None, None, None)
            lib.ngGet_Vec_Info.restype = ctypes.POINTER(_NgVecInfo)
            lib.ngGet_Vec_Info.argtypes = [ctypes.c_char_p]
            lib.ngSpice_Circ.argtypes = [ctypes.POINTER(ctypes.c_char_p)]
            lib.ngSpice_Circ.restype = ctypes.c_int
            lib.ngSpice_Command.argtypes = [ctypes.c_char_p]
            lib.ngSpice_Command.restype = ctypes.c_int
            self.lib = lib
        except Exception:
            self.lib = None

    def _get_vec(self, candidates: list[bytes], expected_len: int | None = None) -> np.ndarray | None:
        for cand in candidates:
            vi = self.lib.ngGet_Vec_Info(cand)
            if vi and vi.contents.v_length > 0 and vi.contents.v_realdata:
                if expected_len is not None and vi.contents.v_length != expected_len:
                    continue
                return np.array(
                    np.ctypeslib.as_array(vi.contents.v_realdata, shape=(vi.contents.v_length,)),
                    copy=True,
                )
        return None

    def run_transient(self, netlist: str, ir) -> tuple[bool, str, list[MeasurementSeries]]:
        if self.lib is None:
            return False, "", []
        with self.lock:
            self.lib.ngSpice_Command(b"destroy all")
            self.lib.ngSpice_Command(b"remcirc")
            self.logs.clear()

            circ_lines: list[bytes] = []
            in_ctrl = False
            tran_dot: bytes | None = None
            num_threads = 6 if len(ir.elements) >= 250 else 1
            for ln in netlist.splitlines():
                s = ln.strip()
                if s == ".control":
                    in_ctrl = True
                    continue
                if s == ".endc":
                    in_ctrl = False
                    continue
                if in_ctrl:
                    if s.lower().startswith("tran "):
                        tran_dot = f".{s}".encode("utf-8")
                    continue
                if s == ".end":
                    continue
                circ_lines.append(ln.encode("utf-8"))
            if tran_dot is not None:
                circ_lines.append(tran_dot)
            circ_lines.append(b".end")

            self.lib.ngSpice_Command(f"set num_threads={num_threads}".encode("ascii"))
            c_arr = (ctypes.c_char_p * (len(circ_lines) + 1))(*circ_lines, None)
            if self.lib.ngSpice_Circ(c_arr) != 0:
                return False, "\n".join(self.logs), []

            rc_run = self.lib.ngSpice_Command(b"run")
            raw_out = "\n".join(self.logs)
            if rc_run != 0:
                return False, raw_out, []

            self.lib.ngSpice_CurPlot.restype = ctypes.c_char_p
            cur_plot = self.lib.ngSpice_CurPlot() or b"tran1"
            plot_prefix = cur_plot.decode("utf-8", errors="replace").lower()

            t_arr = self._get_vec([b"time", f"{plot_prefix}.time".encode("ascii")])
            if t_arr is None or t_arr.size == 0:
                return False, raw_out, []

            n_pts = int(t_arr.size)
            finite_mask = np.isfinite(t_arr)

            vec_map: dict[str, bytes] | None = None

            def _ensure_vec_map() -> dict[str, bytes]:
                nonlocal vec_map
                if vec_map is not None:
                    return vec_map
                self.lib.ngSpice_AllVecs.restype = ctypes.POINTER(ctypes.c_char_p)
                self.lib.ngSpice_AllVecs.argtypes = [ctypes.c_char_p]
                vm: dict[str, bytes] = {}
                vp = self.lib.ngSpice_AllVecs(cur_plot)
                vi_idx = 0
                while vp and vp[vi_idx]:
                    v_bytes = vp[vi_idx]
                    v_str = v_bytes.decode("utf-8", errors="replace").lower()
                    vm[v_str] = v_bytes
                    vm[f"{plot_prefix}.{v_str}"] = f"{plot_prefix}.{v_str}".encode("ascii")
                    if v_str.startswith("v(") and v_str.endswith(")"):
                        bare = v_str[2:-1]
                        vm.setdefault(bare, v_bytes)
                        vm.setdefault(f"{plot_prefix}.{bare}", f"{plot_prefix}.{bare}".encode("ascii"))
                    vi_idx += 1
                vec_map = vm
                return vm

            vec_specs = list(getattr(ir, "transient_vectors", None) or [])
            if not vec_specs:
                vec_specs = [
                    (f"v({node.id})", f"node_voltage:{node.id}", "V")
                    for node in ir.nodes
                    if not node.reference
                ]

            raw_vecs: list[np.ndarray] = []
            for vec_expr, _, _ in vec_specs:
                ve = vec_expr.strip().lower()
                if ve.startswith("v(") and ve.endswith(")"):
                    nd = ve[2:-1].strip()
                    arr = self._get_vec([nd.encode("ascii"), f"{plot_prefix}.{nd}".encode("ascii")], expected_len=n_pts)
                    if arr is None:
                        vm = _ensure_vec_map()
                        cands = [vm[k] for k in (nd, f"{plot_prefix}.{nd}", f"v({nd})", f"{plot_prefix}.v({nd})") if k in vm]
                        arr = self._get_vec(cands, expected_len=n_pts)
                elif ve.startswith("i(") and ve.endswith(")"):
                    dev = ve[2:-1].strip()
                    arr = self._get_vec([f"{dev}#branch".encode("ascii"), f"{plot_prefix}.{dev}#branch".encode("ascii")], expected_len=n_pts)
                    if arr is None:
                        vm = _ensure_vec_map()
                        cands = [vm[k] for k in (f"{dev}#branch", f"{plot_prefix}.{dev}#branch", f"v_{dev}#branch", f"i({dev})") if k in vm]
                        arr = self._get_vec(cands, expected_len=n_pts)
                else:
                    arr = self._get_vec([ve.encode("ascii")], expected_len=n_pts)
                    if arr is None:
                        vm = _ensure_vec_map()
                        arr = self._get_vec([vm[ve]] if ve in vm else [], expected_len=n_pts)
                if arr is None:
                    return False, raw_out, []
                finite_mask &= np.isfinite(arr)
                raw_vecs.append(arr)

            if not np.any(finite_mask):
                return False, raw_out, []

            t_valid = t_arr[finite_mask]
            keep_idx = np.unique(np.linspace(0, t_valid.size - 1, 600, dtype=np.int64)) if t_valid.size > 600 else None
            times = (t_valid[keep_idx] if keep_idx is not None else t_valid).tolist()
            series_list: list[MeasurementSeries] = []
            for (_, s_name, unit), arr in zip(vec_specs, raw_vecs):
                target_id = s_name.split(":", 1)[1] if ":" in s_name else s_name
                loc = {"node_id": target_id} if s_name.startswith("node_voltage:") else {"component_id": target_id}
                v_valid = arr[finite_mask]
                if keep_idx is not None:
                    v_valid = v_valid[keep_idx]
                series_list.append(
                    MeasurementSeries(
                        name=s_name,
                        unit=unit,
                        x_name="time",
                        x_unit="s",
                        x=times,
                        y=v_valid.tolist(),
                        location=loc,
                    )
                )
            return True, raw_out, series_list

_INPROC_NGSPICE = _InProcessNgspice()


class NgspiceEngine(SimulationEngine):
    engine_id = "ngspice"

    def __init__(
        self,
        executable: str = "ngspice",
        timeout_seconds: float = 15.0,
        registry=None,
    ):
        if timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be positive.")

        self.executable = shutil.which(executable) or executable
        self.timeout_seconds = timeout_seconds
        self.registry = registry
        self.engine_version = self._detect_version()

    def _detect_version(self) -> str:
        if not shutil.which(self.executable):
            return "unavailable"

        try:
            completed = subprocess.run(
                [self.executable, "--version"],
                capture_output=True,
                text=True,
                timeout=3,
                check=False,
            )
            output = completed.stdout + completed.stderr
            match = re.search(r"ngspice[- ]([0-9][\w.-]*)", output, re.I)
            return match.group(1) if match else "unknown"
        except (OSError, subprocess.SubprocessError):
            return "unknown"

    def capabilities(self) -> list[EngineCapability]:
        return [
            EngineCapability(
                domain="electrical.analog",
                analyses=["dc_operating_point", "transient"],
                features=[
                    "resistors",
                    "capacitors",
                    "inductors",
                    "ideal_voltage_sources",
                    "electrical_reference",
                    "node_voltages",
                    "branch_currents",
                    "transient_waveforms",
                ],
            )
        ]

    @staticmethod
    def _diagnostic(code: str, message: str, severity: str = "error"):
        return Diagnostic(
            code=code,
            severity=severity,
            message=message,
        )

    def _result(
        self,
        request: SimulationRequest,
        status: str,
        diagnostics=None,
        raw_output=None,
        measurements=None,
        series=None,
        metadata=None,
    ) -> SimulationResult:
        return SimulationResult(
            status=status,
            engine_id=self.engine_id,
            engine_version=self.engine_version,
            analysis_type=request.analysis_type,
            diagnostics=diagnostics or [],
            raw_output=raw_output,
            measurements=measurements or [],
            series=series or [],
            metadata=metadata or {},
        )

    @staticmethod
    def _parse_output(output: str) -> dict[str, float]:
        values = {}
        pattern = re.compile(
            r"^\s*([@A-Za-z][A-Za-z0-9_.$#\[\]()]*?)\s*=\s*"
            r"([-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?)",
            re.MULTILINE,
        )

        for match in pattern.finditer(output):
            name = match.group(1).casefold()
            value = float(match.group(2))
            if math.isfinite(value):
                values[name] = value

        return values

    @staticmethod
    def _parse_transient_data(data_text: str, ir) -> list[MeasurementSeries]:
        vec_specs = list(getattr(ir, "transient_vectors", None) or [])
        if not vec_specs:
            vec_specs = [
                (f"v({node.id})", f"node_voltage:{node.id}", "V")
                for node in ir.nodes
                if not node.reference
            ]
        n_vecs = len(vec_specs)
        try:
            arr = np.fromstring(data_text, dtype=np.float64, sep=" ")
            expected_cols = 1 + n_vecs
            if arr.size >= expected_cols and arr.size % expected_cols == 0:
                mat = arr.reshape(-1, expected_cols)
                finite_mask = np.all(np.isfinite(mat), axis=1)
                mat = mat[finite_mask]
                if mat.shape[0] > 0:
                    times = mat[:, 0].tolist()
                    series_list = []
                    for idx, (_, s_name, unit) in enumerate(vec_specs):
                        target_id = s_name.split(":", 1)[1] if ":" in s_name else s_name
                        loc = {"node_id": target_id} if s_name.startswith("node_voltage:") else {"component_id": target_id}
                        series_list.append(
                            MeasurementSeries(
                                name=s_name,
                                unit=unit,
                                x_name="time",
                                x_unit="s",
                                x=times,
                                y=mat[:, idx + 1].tolist(),
                                location=loc,
                            )
                        )
                    return series_list
        except Exception:
            pass

        times: list[float] = []
        columns: list[list[float]] = [[] for _ in vec_specs]

        for line in data_text.splitlines():
            stripped = line.strip()
            if not stripped:
                continue
            parts = stripped.split()
            n_parts = len(parts)
            if n_parts < 1 + n_vecs:
                continue
            try:
                if n_parts == 2 * n_vecs and n_vecs > 1:
                    t_val = float(parts[0])
                    vals = [float(parts[2 * idx + 1]) for idx in range(n_vecs)]
                else:
                    t_val = float(parts[0])
                    vals = [float(parts[idx + 1]) for idx in range(n_vecs)]
            except ValueError:
                continue
            if not math.isfinite(t_val) or not all(math.isfinite(v) for v in vals):
                continue
            times.append(t_val)
            for idx, val in enumerate(vals):
                columns[idx].append(val)

        series_list = []
        for (_, s_name, unit), y_vals in zip(vec_specs, columns):
            target_id = s_name.split(":", 1)[1] if ":" in s_name else s_name
            loc = {"node_id": target_id} if s_name.startswith("node_voltage:") else {"component_id": target_id}
            series_list.append(
                MeasurementSeries(
                    name=s_name,
                    unit=unit,
                    x_name="time",
                    x_unit="s",
                    x=times,
                    y=y_vals,
                    location=loc,
                )
            )
        return series_list

    @staticmethod
    def _spice_name(element) -> str:
        prefix = element.element_type.upper()
        instance_id = element.instance_id
        if instance_id.upper().startswith(prefix):
            return instance_id
        return prefix + instance_id

    def _map_measurements(self, ir, parsed):
        measurements = []
        node_voltages = {}

        for node in ir.nodes:
            if node.reference:
                voltage = 0.0
            else:
                voltage = parsed.get(node.id.casefold())
                if voltage is None:
                    voltage = parsed.get(f"v({node.id})".casefold())
                if voltage is None:
                    continue

            node_voltages[node.id] = voltage
            measurements.append(
                Measurement(
                    name=f"node_voltage:{node.id}",
                    value=voltage,
                    unit="V",
                    location={"node_id": node.id},
                )
            )

        for element in ir.elements:
            positive = node_voltages.get(element.positive_node)
            negative = node_voltages.get(element.negative_node)

            if positive is None or negative is None:
                continue

            voltage = positive - negative
            location = {
                "component_id": element.instance_id,
                "model_id": element.model_id,
                "positive_node": element.positive_node,
                "negative_node": element.negative_node,
            }
            prefix = element.element_type.upper()

            model_prefixes = {
                "source.voltage_ideal": "V",
                "source.current_ideal": "I",
                "passive.resistor": "R",
                "passive.capacitor": "C",
                "passive.inductor": "L",
                "semiconductor.diode": "D",
            }
            prefix = model_prefixes.get(element.model_id, prefix)

            spice_name = self._spice_name(element)
            current = None

            if prefix == "R":
                resistance = float(element.parameters["resistance"])
                if resistance > 0 and math.isfinite(resistance):
                    current = voltage / resistance

            elif prefix == "V":
                current = parsed.get(f"{spice_name}#branch".casefold())

            elif prefix == "I":
                current = float(element.parameters["current"])

            elif prefix == "C":
                current = 0.0

            elif prefix == "L":
                current = parsed.get(f"{spice_name}#branch".casefold())

            elif prefix == "D":
                current = parsed.get(f"@{spice_name}[id]".casefold())

            measurements.append(
                Measurement(
                    name=f"component_voltage:{element.instance_id}",
                    value=voltage,
                    unit="V",
                    location=location,
                )
            )

            if current is None or not math.isfinite(current):
                continue

            power_absorbed = voltage * current

            measurements.append(
                Measurement(
                    name=f"component_current:{element.instance_id}",
                    value=current,
                    unit="A",
                    location=location,
                )
            )
            measurements.append(
                Measurement(
                    name=f"component_power:{element.instance_id}",
                    value=power_absorbed,
                    unit="W",
                    location=location,
                )
            )

            if prefix in {"V", "I"}:
                measurements.append(
                    Measurement(
                        name=f"component_delivered_power:{element.instance_id}",
                        value=-power_absorbed,
                        unit="W",
                        location=location,
                    )
                )

        return measurements

    def execute(self, request: SimulationRequest) -> SimulationResult:
        res = self._execute_raw(request)
        if res.metadata:
            for mcu_id, tel in (res.metadata.get("mcu_telemetry") or {}).items():
                for al in tel.get("electrical_alerts") or []:
                    if str(al.get("pin", "")).lower() in {'rst', 'agnd', '5v', 'aref', 'gnd2', 'vbat', 'en', 'gnd1', 'dgnd', 'reset', 'gnd3', 'gnd', 'vsys', 'gnd4', '3v3', '3v3_2', 'ioref', 'vbus', 'raw', 'vin'}:
                        continue
                    res.diagnostics.append(
                        Diagnostic(
                            code=al["code"],
                            severity="warning",
                            message=f"{mcu_id}: {al['message']}",
                            location={"component_id": mcu_id, "pin": al["pin"]},
                        )
                    )
        return res

    def _execute_raw(self, request: SimulationRequest) -> SimulationResult:
        if request.analysis_type not in {"dc_operating_point", "transient"}:
            return self._result(
                request,
                "UNSUPPORTED",
                [self._diagnostic(
                    "ANALYSIS_UNSUPPORTED",
                    f"ngspice adapter does not currently support "
                    f"'{request.analysis_type}'.",
                )],
            )

        if not shutil.which(self.executable):
            return self._result(
                request,
                "UNSUPPORTED",
                [self._diagnostic(
                    "ENGINE_NOT_FOUND",
                    f"Could not find ngspice executable: {self.executable}",
                )],
            )

        if request.experiment is None:
            return self._result(
                request,
                "INVALID_CIRCUIT",
                [self._diagnostic(
                    "EXPERIMENT_MISSING",
                    "SimulationRequest must contain an experiment.",
                )],
            )

        data_filename = "mgixlab_transient.dat"

        try:
            experiment = (
                request.experiment
                if isinstance(request.experiment, Experiment)
                else Experiment.model_validate(request.experiment)
            )
            ir = compile_analog_ir(
                experiment,
                registry=self.registry,
                analysis_type=request.analysis_type,
                analysis_settings=request.parameters,
            )
            input_nodes = ir.analysis_settings.get("_mcu_input_nodes") or {}
            if input_nodes and not ir.analysis_settings.get("_skip_probe"):
                probe_type = "transient" if request.analysis_type == "transient" else "dc_operating_point"
                probe_params = dict(request.parameters or {}) if probe_type == "transient" else {}
                if probe_type == "transient":
                    probe_params["_is_probe"] = True
                    probe_params["_probe_target_nodes"] = sorted({nid for pm in input_nodes.values() for nid in pm.values() if nid != "0"})
                    _p_stop = float(probe_params.get("stop_time", 0.12))
                    _p_step = max(float(probe_params.get("time_step", 1e-4)), _p_stop / 32.0)
                    probe_params["time_step"] = round(_p_step, 6)
                    probe_params["max_time_step"] = round(max(_p_step, _p_stop / 24.0), 6)
                probe_ir = compile_analog_ir(
                    experiment,
                    registry=self.registry,
                    analysis_type=probe_type,
                    analysis_settings=probe_params,
                )
                sense_map = {}
                sense_wf = {}
                inproc_probe_series = None
                if probe_type == "transient" and _INPROC_NGSPICE.lib is not None:
                    _p_net = generate_spice_netlist(probe_ir, data_path="probe.dat")
                    _ok_p, _p_out, _p_ser = _INPROC_NGSPICE.run_transient(_p_net, probe_ir)
                    if _ok_p and _p_ser and not any(tok in _p_out.casefold() for tok in ("error:", "fatal error", "singular matrix", "timestep too small")):
                        inproc_probe_series = _p_ser
                if inproc_probe_series is not None:
                    node_wf = {}
                    for s in inproc_probe_series:
                        if ":" in s.name:
                            nid = s.name.split(":", 1)[1].lower()
                            node_wf[nid] = list(zip(s.x, s.y))
                    for mcu_id, pin_map in input_nodes.items():
                        sense_wf[mcu_id] = {}
                        sense_map[mcu_id] = {}
                        for pin_id, node_id in pin_map.items():
                            if node_id == "0":
                                sense_wf[mcu_id][pin_id] = [(0.0, 0.0)]
                                sense_map[mcu_id][pin_id] = 0.0
                            elif node_id.lower() in node_wf:
                                pts = node_wf[node_id.lower()]
                                sense_wf[mcu_id][pin_id] = pts
                                sense_map[mcu_id][pin_id] = pts[-1][1] if pts else 0.0
                else:
                  with tempfile.TemporaryDirectory(prefix="mgixlab-probe-", dir=_SHM_DIR) as ptmp:
                    pdata = Path(ptmp) / "probe.dat" if probe_type == "transient" else None
                    probe_netlist = generate_spice_netlist(probe_ir, data_path=pdata.name if pdata else None)
                    pfile = Path(ptmp) / "probe.cir"
                    pfile.write_text(probe_netlist, encoding="utf-8")
                    pcomp = subprocess.run(
                        [self.executable, "-b", str(pfile)],
                        capture_output=True,
                        text=True,
                        timeout=self.timeout_seconds,
                        check=False,
                        cwd=ptmp,
                    )
                    if probe_type == "transient" and pdata and pdata.exists():
                        probe_series = self._parse_transient_data(pdata.read_text(encoding="utf-8", errors="ignore"), probe_ir)
                        node_wf = {}
                        for s in probe_series:
                            if ":" in s.name:
                                nid = s.name.split(":", 1)[1].lower()
                                node_wf[nid] = list(zip(s.x, s.y))
                        for mcu_id, pin_map in input_nodes.items():
                            sense_wf[mcu_id] = {}
                            sense_map[mcu_id] = {}
                            for pin_id, node_id in pin_map.items():
                                if node_id == "0":
                                    sense_wf[mcu_id][pin_id] = [(0.0, 0.0)]
                                    sense_map[mcu_id][pin_id] = 0.0
                                elif node_id.lower() in node_wf:
                                    pts = node_wf[node_id.lower()]
                                    sense_wf[mcu_id][pin_id] = pts
                                    sense_map[mcu_id][pin_id] = pts[-1][1] if pts else 0.0
                    else:
                        parsed_probe = self._parse_output(pcomp.stdout + pcomp.stderr)
                        for mcu_id, pin_map in input_nodes.items():
                            sense_map[mcu_id] = {}
                            for pin_id, node_id in pin_map.items():
                                if node_id == "0":
                                    sense_map[mcu_id][pin_id] = 0.0
                                else:
                                    v_val = parsed_probe.get(node_id.casefold())
                                    if v_val is None:
                                        v_val = parsed_probe.get(f"v({node_id})".casefold())
                                    if v_val is not None:
                                        sense_map[mcu_id][pin_id] = v_val
                ir = compile_analog_ir(
                    experiment,
                    registry=self.registry,
                    analysis_type=request.analysis_type,
                    analysis_settings=request.parameters,
                    sense_voltages=sense_map,
                    sense_waveforms=sense_wf,
                )
            netlist = generate_spice_netlist(
                ir,
                data_path=data_filename if request.analysis_type == "transient" else None,
            )

        except Exception as exc:
            message = str(exc)
            lowered = message.casefold()
            unsupported = any(
                token in lowered
                for token in (
                    "unsupported",
                    "does not yet support",
                    "no analog compiler mapping",
                )
            )
            return self._result(
                request,
                "UNSUPPORTED" if unsupported else "INVALID_CIRCUIT",
                [self._diagnostic(
                    "ANALOG_COMPILATION_FAILED",
                    message,
                )],
            )

        c_series_override: list[MeasurementSeries] | None = None
        if request.analysis_type == "transient" and _INPROC_NGSPICE.lib is not None:
            ok_c, c_out, c_series = _INPROC_NGSPICE.run_transient(netlist, ir)
            lowered_c = c_out.casefold()
            if ok_c and c_series and not any(p in lowered_c for p in ("error:", "fatal error", "singular matrix", "timestep too small")):
                c_series_override = c_series

        if c_series_override is not None:
            raw_output = c_out
            transient_data = "__INPROC_C_API__"
            metadata = {
                "netlist": netlist,
                "return_code": 0,
                "timeout_seconds": self.timeout_seconds,
                "in_process_c_api": True,
            }
        else:
            try:
                with tempfile.TemporaryDirectory(prefix="mgixlab-ngspice-", dir=_SHM_DIR) as temp:
                    temp_dir = Path(temp)
                    netlist_path = temp_dir / "experiment.cir"
                    netlist_path.write_text(netlist, encoding="utf-8")

                    try:
                        completed = subprocess.run(
                            [self.executable, "-b", str(netlist_path)],
                            capture_output=True,
                            text=True,
                            timeout=self.timeout_seconds,
                            check=False,
                            cwd=temp,
                        )
                    except subprocess.TimeoutExpired as exc:
                        raw = (exc.stdout or "") + (exc.stderr or "")
                        if isinstance(raw, bytes):
                            raw = raw.decode(errors="replace")
                        return self._result(
                            request,
                            "NUMERICAL_FAILURE",
                            [self._diagnostic(
                                "ENGINE_TIMEOUT",
                                f"ngspice exceeded the "
                                f"{self.timeout_seconds}-second timeout.",
                            )],
                            raw_output=raw,
                            metadata={"netlist": netlist},
                        )

                    raw_output = completed.stdout + completed.stderr
                    transient_data = ""
                    if request.analysis_type == "transient":
                        data_file = temp_dir / data_filename
                        if data_file.is_file():
                            transient_data = data_file.read_text(encoding="utf-8")

            except OSError as exc:
                return self._result(
                    request,
                    "NUMERICAL_FAILURE",
                    [self._diagnostic(
                        "ENGINE_EXECUTION_FAILED",
                        str(exc),
                    )],
                    metadata={"netlist": netlist},
                )

            metadata = {
                "netlist": netlist,
                "return_code": completed.returncode,
                "timeout_seconds": self.timeout_seconds,
            }

            lowered = raw_output.casefold()
            failure_patterns = (
                "error:",
                "fatal error",
                "singular matrix",
                "timestep too small",
            )

            if completed.returncode != 0 or any(
                pattern in lowered for pattern in failure_patterns
            ):
                err_lines = [
                    ln.strip()
                    for ln in raw_output.splitlines()
                    if any(p in ln.casefold() for p in (*failure_patterns, "doanalyses", "abort", "no convergence"))
                ]
                detail = " | ".join(dict.fromkeys(err_lines[:6]))
                msg = (
                    f"ngspice failed: {detail}"
                    if detail
                    else "ngspice reported an execution or numerical failure."
                )
                return self._result(
                    request,
                    "NUMERICAL_FAILURE",
                    [self._diagnostic(
                        "ENGINE_SIMULATION_FAILED",
                        msg,
                    )],
                    raw_output=raw_output,
                    metadata=metadata,
                )

        if request.analysis_type == "transient":
            if not transient_data.strip():
                return self._result(
                    request,
                    "NUMERICAL_FAILURE",
                    [self._diagnostic(
                        "ENGINE_OUTPUT_INCOMPLETE",
                        "ngspice did not produce transient waveform data.",
                    )],
                    raw_output=raw_output,
                    metadata=metadata,
                )
            series = c_series_override if c_series_override is not None else self._parse_transient_data(transient_data, ir)
            if not series or not series[0].x:
                return self._result(
                    request,
                    "NUMERICAL_FAILURE",
                    [self._diagnostic(
                        "MEASUREMENTS_MISSING",
                        "ngspice completed but transient waveform points could not be parsed.",
                    )],
                    raw_output=raw_output,
                    metadata=metadata,
                )
            final_measurements = []
            for s in series:
                if not s.y:
                    continue
                final_measurements.append(
                    Measurement(
                        name=s.name,
                        value=s.y[-1],
                        unit=s.unit,
                        location=s.location,
                    )
                )
                y_arr = np.asarray(s.y, dtype=np.float64)
                if len(s.x) == len(s.y) and len(s.x) >= 2 and s.x[-1] > s.x[0]:
                    x_arr = np.asarray(s.x, dtype=np.float64)
                    dt_arr = np.maximum(0.0, np.diff(x_arr))
                    y_sq = y_arr * y_arr
                    sq_area = float(np.sum(0.5 * (y_sq[:-1] + y_sq[1:]) * dt_arr))
                    v_rms = math.sqrt(sq_area / float(x_arr[-1] - x_arr[0]))
                else:
                    v_rms = float(np.sqrt(np.mean(y_arr * y_arr)))
                rms_name = (
                    s.name.replace("node_voltage:", "node_voltage_rms:")
                    if s.name.startswith("node_voltage:")
                    else s.name.replace("branch_current:", "branch_current_rms:")
                )
                final_measurements.append(
                    Measurement(
                        name=rms_name,
                        value=round(v_rms, 6),
                        unit=s.unit,
                        location=s.location,
                    )
                )
            return self._result(
                request,
                "VALID",
                [self._diagnostic(
                    "SIMULATION_COMPLETED",
                    "Transient simulation completed successfully.",
                    severity="info",
                )],
                raw_output=raw_output,
                measurements=final_measurements,
                series=series,
                metadata={
                    **metadata,
                    "mcu_telemetry": ir.analysis_settings.get("_mcu_telemetry", {}),
                    "_mcu_input_nodes": ir.analysis_settings.get("_mcu_input_nodes", {}),
                    "component_states": (comp_states := compute_component_visual_states(ir, "transient", series=series)),
                    "simulation_times": comp_states.pop("__simulation_times__", []),
                    "sample_count": len(series[0].x),
                    "component_count": len(ir.elements),
                    "node_count": len(ir.nodes),
                },
            )

        if "no. of data rows" not in lowered:
            return self._result(
                request,
                "NUMERICAL_FAILURE",
                [self._diagnostic(
                    "ENGINE_OUTPUT_INCOMPLETE",
                    "ngspice did not report a completed analysis.",
                )],
                raw_output=raw_output,
                metadata=metadata,
            )

        parsed = self._parse_output(raw_output)
        measurements = self._map_measurements(ir, parsed)

        expected_nodes = sum(not node.reference for node in ir.nodes)
        measured_nodes = sum(
            measurement.name.startswith("node_voltage:")
            for measurement in measurements
        )

        if measured_nodes < expected_nodes:
            return self._result(
                request,
                "NUMERICAL_FAILURE",
                [self._diagnostic(
                    "MEASUREMENTS_MISSING",
                    "ngspice completed but some node voltages could not be parsed.",
                )],
                raw_output=raw_output,
                metadata=metadata,
            )

        return self._result(
            request,
            "VALID",
            [self._diagnostic(
                "SIMULATION_COMPLETED",
                "DC operating-point simulation completed successfully.",
                severity="info",
            )],
            raw_output=raw_output,
            measurements=measurements,
            metadata={
                **metadata,
                "mcu_telemetry": ir.analysis_settings.get("_mcu_telemetry", {}),
                "component_states": compute_component_visual_states(ir, "dc_operating_point", measurements=measurements, parsed_values=parsed),
                "parsed_values": parsed,
                "component_count": len(ir.elements),
                "node_count": len(ir.nodes),
            },
        )

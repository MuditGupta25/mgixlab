from __future__ import annotations

import copy
import hashlib
import json
import math
import threading
import time
from dataclasses import dataclass, field
from typing import Any

from fastapi import APIRouter, Response
from pydantic import BaseModel

from mgixlab.engines.embedded.runtime import _ACTIVE_MCU_STORE, _ACTIVE_SIM_NONCE

router = APIRouter(prefix="/api/sim", tags=["stateful-simulation"])


def _compute_structural_sig(experiment: dict[str, Any]) -> str:
    """Hash structural wiring/parts/code only—interactive switch/pot changes do NOT reset clock."""
    comps = experiment.get("components") or []
    wires = experiment.get("wires") or experiment.get("connections") or []
    sig_obj = {
        "components": [
            {
                "id": c.get("id"),
                "model_id": c.get("model_id") or c.get("type"),
                "firmware": (c.get("parameters") or {}).get("firmware")
                or c.get("firmware")
                or c.get("code")
                or "",
            }
            for c in comps
        ],
        "wires": wires,
    }
    raw = json.dumps(sig_obj, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


import concurrent.futures as _cf

_LOOKAHEAD_POOL = _cf.ThreadPoolExecutor(max_workers=4, thread_name_prefix="mgix-sim-lookahead")


@dataclass
class StatefulSimSession:
    session_id: str
    structural_sig: str = ""
    sim_time_s: float = 0.0
    paused: bool = False
    last_accessed: float = field(default_factory=time.time)
    node_voltages: dict[str, float] = field(default_factory=dict)
    branch_currents: dict[str, float] = field(default_factory=dict)
    mcu_store: dict[str, dict[str, Any]] = field(default_factory=dict)
    waveforms: dict[str, list[float]] = field(default_factory=dict)
    waveform_times: dict[str, list[float]] = field(default_factory=dict)
    stepper_steps: dict[str, int] = field(default_factory=dict)
    stepper_angles: dict[str, float] = field(default_factory=dict)
    last_sense_voltages: dict[str, dict[str, float]] = field(default_factory=dict)
    last_sense_waveforms: dict[str, dict[str, list[tuple[float, float]]]] = field(default_factory=dict)
    last_experiment: dict[str, Any] | None = None
    exec_lock: threading.Lock = field(default_factory=threading.Lock, repr=False)
    generation: int = 0
    lookahead_gen: int = -1
    lookahead_dt: float = 0.12
    lookahead_future: _cf.Future[bytes | None] | None = field(default=None, repr=False)

    def invalidate_lookahead(self) -> None:
        self.generation += 1
        self.lookahead_future = None
        self.lookahead_gen = -1

    def reset(self, new_sig: str = "") -> None:
        self.invalidate_lookahead()
        self.structural_sig = new_sig
        self.sim_time_s = 0.0
        self.paused = False
        self.node_voltages.clear()
        self.branch_currents.clear()
        self.mcu_store.clear()
        self.waveforms.clear()
        self.waveform_times.clear()
        self.stepper_steps.clear()
        self.stepper_angles.clear()
        self.last_sense_voltages.clear()
        self.last_sense_waveforms.clear()


_SESSIONS: dict[str, StatefulSimSession] = {}
_LOCK = threading.Lock()


def _get_or_create_session(session_id: str) -> StatefulSimSession:
    with _LOCK:
        now = time.time()
        stale = [k for k, v in _SESSIONS.items() if now - v.last_accessed > 7200]
        for k in stale:
            del _SESSIONS[k]
        sess = _SESSIONS.get(session_id)
        if sess is None:
            sess = StatefulSimSession(session_id=session_id)
            _SESSIONS[session_id] = sess
        sess.last_accessed = now
        return sess


class SimStepRequest(BaseModel):
    session_id: str = "default"
    experiment: dict[str, Any] | None = None
    dt: float = 0.08
    reset: bool = False

    epoch: int | None = None
    seq: int | None = None

class SimControlRequest(BaseModel):
    session_id: str = "default"


@router.post("/pause")
def pause_simulation(body: SimControlRequest) -> dict[str, Any]:
    sess = _get_or_create_session(body.session_id)
    sess.paused = True
    sess.invalidate_lookahead()
    with sess.exec_lock:
        t_cur = round(sess.sim_time_s, 9)
    return {
        "ok": True,
        "session_id": sess.session_id,
        "paused": True,
        "sim_time": t_cur,
    }


@router.post("/reset")
def reset_simulation(body: SimControlRequest) -> dict[str, Any]:
    sess = _get_or_create_session(body.session_id)
    sess.invalidate_lookahead()
    with sess.exec_lock:
        sess.reset()
    return {
        "ok": True,
        "session_id": sess.session_id,
        "sim_time": 0.0,
    }


def _sync_exact_servo_telemetry(
    experiment: dict[str, Any],
    meta: dict[str, Any],
) -> None:
    """Sync exact ServoController angle & pulse_us onto servo component_states (avoids coarse SPICE PWM quantization)."""
    mcu_tel = meta.get("mcu_telemetry")
    cstates_raw = meta.get("component_states")
    if not isinstance(mcu_tel, dict) or not isinstance(cstates_raw, dict):
        return

    comp_map = (
        cstates_raw["components"]
        if isinstance(cstates_raw.get("components"), dict)
        else cstates_raw
    )
    servo_ids = [
        cid for cid, st in comp_map.items()
        if isinstance(st, dict) and st.get("kind") == "servo"
    ]
    if not servo_ids:
        return

    # Map (mcu_id, pin_lower) -> connected servo_id from experiment connections
    pin_to_servo: dict[tuple[str, str], str] = {}
    for conn in experiment.get("connections") or []:
        if not isinstance(conn, dict):
            continue
        endpoints: list[tuple[str, str]] = []
        if isinstance(conn.get("endpoints"), list):
            raw_eps = conn["endpoints"]
        else:
            raw_eps = [conn.get("source") or conn.get("from"), conn.get("target") or conn.get("to")]
        for ep in raw_eps:
            if isinstance(ep, dict) and ep.get("component_id") and ep.get("port_id"):
                endpoints.append((str(ep["component_id"]), str(ep["port_id"]).lower()))
            elif isinstance(ep, str) and "." in ep:
                cid, pid = ep.split(".", 1)
                endpoints.append((cid, pid.lower()))
        if len(endpoints) >= 2:
            for i_ep, (c1, p1) in enumerate(endpoints):
                if c1 in servo_ids:
                    for j_ep, (c2, p2) in enumerate(endpoints):
                        if i_ep != j_ep and c2 != c1:
                            pin_to_servo[(c2, p2)] = c1

    unassigned = list(servo_ids)
    for mcu_id, tel in mcu_tel.items():
        if not isinstance(tel, dict):
            continue
        for srv in tel.get("servos") or []:
            if not isinstance(srv, dict) or "angle" not in srv:
                continue
            pin = str(srv.get("pin") or "").lower()
            target_sid = pin_to_servo.get((str(mcu_id), pin))
            if target_sid is None and unassigned:
                target_sid = unassigned[0]
            if target_sid and target_sid in comp_map:
                if target_sid in unassigned:
                    unassigned.remove(target_sid)
                ang = int(round(float(srv["angle"])))
                pus = int(round(float(srv.get("pulse_us") or (544 + (ang / 180.0) * 1856))))
                comp_map[target_sid]["angle"] = ang
                comp_map[target_sid]["pulse_us"] = pus
                hist = [float(h.get("angle", ang)) for h in (srv.get("history") or []) if isinstance(h, dict)]
                comp_map[target_sid]["timeline"] = hist if hist else [float(ang)]


def _sync_exact_stepper_telemetry(
    experiment: dict[str, Any],
    meta: dict[str, Any],
    sess: StatefulSimSession,
    dt: float,
) -> None:
    """Accumulate stepper motor steps & shaft angle across simulation frames from MCU step/dir pulses."""
    mcu_tel = meta.get("mcu_telemetry")
    cstates_raw = meta.get("component_states")
    if not isinstance(cstates_raw, dict):
        return
    comp_map = (
        cstates_raw["components"]
        if isinstance(cstates_raw.get("components"), dict)
        else cstates_raw
    )
    stepper_ids = [
        cid for cid, st in comp_map.items()
        if isinstance(st, dict) and st.get("kind") == "stepper_motor"
    ]
    if not stepper_ids:
        return

    adj: dict[tuple[str, str], list[tuple[str, str]]] = {}
    for conn in experiment.get("connections") or []:
        if not isinstance(conn, dict):
            continue
        eps: list[tuple[str, str]] = []
        if isinstance(conn.get("endpoints"), list):
            for ep in conn["endpoints"]:
                if isinstance(ep, dict) and ep.get("component_id") and ep.get("port_id"):
                    eps.append((str(ep["component_id"]), str(ep["port_id"]).lower()))
        else:
            for ep in (conn.get("source") or conn.get("from"), conn.get("target") or conn.get("to")):
                if isinstance(ep, dict) and ep.get("component_id") and ep.get("port_id"):
                    eps.append((str(ep["component_id"]), str(ep["port_id"]).lower()))
        if len(eps) >= 2:
            for a in eps:
                for b in eps:
                    if a != b:
                        adj.setdefault(a, []).append(b)

    def _pin_trace(mcu_id: str, pin: str) -> list[float]:
        if not isinstance(mcu_tel, dict):
            return []
        tel = mcu_tel.get(mcu_id) or {}
        for drv in tel.get("pin_drives") or []:
            if str(drv.get("port_id") or "").lower() == pin:
                tl = drv.get("timeline") or []
                if tl:
                    return [float(pt[1] if isinstance(pt, (list, tuple)) else pt.get("voltage", 0.0)) for pt in tl]
                if "voltage" in drv:
                    return [float(drv["voltage"])]
        pstates = tel.get("pin_states") or {}
        if pin in pstates:
            val = pstates[pin]
            return [float(val.get("voltage", 0.0) if isinstance(val, dict) else val)]
        return []

    for sid in stepper_ids:
        st = comp_map[sid]
        step_deg = float(st.get("step_angle_deg") or 1.8)
        driver_id = None
        for coil_p in ("a1", "a2", "b1", "b2", "in1", "in2"):
            for cid, _ in adj.get((sid, coil_p), []):
                if cid in comp_map and comp_map[cid].get("kind") == "driver_ic":
                    driver_id = cid
                    break
            if driver_id:
                break

        edges = 0
        dir_sign = 1
        enabled = True
        if driver_id:
            step_links = adj.get((driver_id, "step"), [])
            dir_links = adj.get((driver_id, "dir"), [])
            en_links = adj.get((driver_id, "en"), [])
            for m_id, p_id in en_links:
                tr = _pin_trace(m_id, p_id)
                if tr and tr[-1] >= 2.0:
                    enabled = False
            for m_id, p_id in dir_links:
                tr = _pin_trace(m_id, p_id)
                if tr:
                    dir_sign = 1 if tr[-1] >= 2.0 else -1
            for m_id, p_id in step_links:
                tr = _pin_trace(m_id, p_id)
                if len(tr) >= 2:
                    for v0, v1 in zip(tr, tr[1:]):
                        if v0 < 2.0 <= v1:
                            edges += 1
                elif len(tr) == 1 and tr[0] >= 2.0:
                    edges = 1

        if enabled and edges > 0:
            delta_steps = edges * dir_sign
            cur_steps = sess.stepper_steps.get(sid, 0) + delta_steps
            sess.stepper_steps[sid] = cur_steps
            cur_ang = round((cur_steps * step_deg) % 360.0, 1)
            sess.stepper_angles[sid] = cur_ang
            rpm = round((edges / max(dt, 1e-6)) * (step_deg / 360.0) * 60.0, 1)
            st["steps"] = cur_steps
            st["angle"] = cur_ang
            st["rpm"] = rpm
            st["energized"] = True
            st["active"] = True
        elif enabled and st.get("energized"):
            rpm = float(st.get("rpm") or 15.0)
            prev_ang = sess.stepper_angles.get(sid, float(st.get("angle") or 0.0))
            cur_ang = round((prev_ang + dir_sign * rpm * dt * 6.0) % 360.0, 1)
            sess.stepper_angles[sid] = cur_ang
            st["angle"] = cur_ang


import concurrent.futures
import multiprocessing
import os


_SESSION_LOCKS: dict[str, threading.Lock] = {}
_SESSION_LOCKS_GUARD = threading.Lock()
_SIM_POOL_LOCK = threading.Lock()
_SIM_SHARDS: list[concurrent.futures.ProcessPoolExecutor] = []


def get_session_lock(session_id: str) -> threading.Lock:
    with _SESSION_LOCKS_GUARD:
        lk = _SESSION_LOCKS.get(session_id)
        if lk is None:
            lk = threading.Lock()
            _SESSION_LOCKS[session_id] = lk
        return lk


def _get_sim_shard(session_id: str, max_workers: int | None = None) -> concurrent.futures.ProcessPoolExecutor:
    import zlib

    with _SIM_POOL_LOCK:
        if not _SIM_SHARDS:
            cpu_cnt = os.cpu_count() or 4
            workers = max_workers if max_workers is not None else max(2, min(8, cpu_cnt // 2))
            ctx = multiprocessing.get_context("fork")
            for _ in range(workers):
                _SIM_SHARDS.append(concurrent.futures.ProcessPoolExecutor(max_workers=1, mp_context=ctx))
        idx = zlib.crc32(session_id.encode("utf-8")) % len(_SIM_SHARDS)
        return _SIM_SHARDS[idx]


def _step_in_worker(payload: dict[str, Any]) -> dict[str, Any]:
    req = SimStepRequest(**payload)
    with get_session_lock(req.session_id):
        return step_simulation(req)


async def step_simulation_concurrent(body: SimStepRequest) -> dict[str, Any]:
    """Execute a simulation step in a sticky worker process with a per-session lock."""
    import asyncio

    loop = asyncio.get_running_loop()
    shard = _get_sim_shard(body.session_id)
    return await loop.run_in_executor(shard, _step_in_worker, body.model_dump())


def shutdown_sim_executor(wait: bool = True) -> None:
    with _SIM_POOL_LOCK:
        while _SIM_SHARDS:
            sh = _SIM_SHARDS.pop()
            sh.shutdown(wait=wait, cancel_futures=not wait)



def _execute_step_unlocked(
    sess: StatefulSimSession,
    exp_src: dict[str, Any],
    sig: str,
    dt: float,
) -> bytes:
    from mgixlab.api import app as api_app

    n_comps = len(exp_src.get("components") or [])
    base_dt = max(1e-9, float(f"{dt / (16.0 if n_comps >= 25 else 24.0):.6g}"))

    exp_copy = dict(exp_src)
    exp_copy["id"] = f"{exp_src.get('id', 'exp')}_t{int(round(sess.sim_time_s * 1_000_000))}"
    exp_copy["_sim_tick_nonce"] = f"{sess.session_id}:{sess.sim_time_s:.9f}"
    if sess.node_voltages:
        exp_copy["initial_node_voltages"] = dict(sess.node_voltages)

    step_settings: dict[str, Any] = {
        "stop_time": dt,
        "time_step": base_dt,
        "max_time_step": base_dt,
        "window_start_time": round(sess.sim_time_s, 9),
        "_sim_tick": round(sess.sim_time_s, 9),
    }
    if sess.node_voltages:
        step_settings["initial_node_voltages"] = dict(sess.node_voltages)
    if sess.branch_currents:
        step_settings["initial_branch_currents"] = dict(sess.branch_currents)
    if sess.sim_time_s > 0.0 and (sess.node_voltages or sess.branch_currents):
        step_settings["_use_uic"] = True
    if sess.sim_time_s > 0.0 and sess.last_sense_voltages:
        step_settings["_prefilled_sense_voltages"] = dict(sess.last_sense_voltages)
        step_settings["_prefilled_sense_waveforms"] = sess.last_sense_waveforms
        step_settings["_skip_probe"] = True

    token = _ACTIVE_MCU_STORE.set(sess.mcu_store)
    nonce_token = _ACTIVE_SIM_NONCE.set(str(exp_copy["_sim_tick_nonce"]))
    try:
        raw_resp = api_app.simulate(
            {
                "experiment": exp_copy,
                "_structural_sig": sig,
                "analysis_type": "transient",
                "analysis_settings": step_settings,
            }
        )
    finally:
        _ACTIVE_SIM_NONCE.reset(nonce_token)
        _ACTIVE_MCU_STORE.reset(token)

    result = raw_resp.get("result") or {}
    meta = result.get("metadata") or {}
    _sync_exact_servo_telemetry(exp_copy, meta)
    _sync_exact_stepper_telemetry(exp_copy, meta, sess, dt)
    _mcu_tel_out = meta.get("mcu_telemetry")
    if isinstance(_mcu_tel_out, dict):
        for _mt in _mcu_tel_out.values():
            if isinstance(_mt, dict) and "pin_drives" in _mt:
                _mt.pop("pin_drives", None)

    _in_nodes = meta.get("_mcu_input_nodes") or {}
    if _in_nodes and result.get("status") == "VALID":
        _node_wf_full: dict[str, list[tuple[float, float]]] = {}
        for _s in result.get("series") or []:
            _sn = _s.get("name") or ""
            if _sn.startswith("node_voltage:") and _s.get("y"):
                _nid = _sn.split(":", 1)[1].lower()
                _xs = _s.get("x") or []
                _ys = _s.get("y") or []
                _pts = [
                    (float(_xs[i]) if i < len(_xs) else (dt * i / max(len(_ys) - 1, 1)), float(_ys[i]))
                    for i in range(len(_ys))
                ]
                _node_wf_full[_nid] = _pts
        _next_sv: dict[str, dict[str, float]] = {}
        _next_swf: dict[str, dict[str, list[tuple[float, float]]]] = {}
        for _mid, _pmap in _in_nodes.items():
            _next_sv[_mid] = {}
            _next_swf[_mid] = {}
            for _pid, _nid in _pmap.items():
                if _nid == "0":
                    _next_sv[_mid][_pid] = 0.0
                    _next_swf[_mid][_pid] = [(0.0, 0.0)]
                elif _nid.lower() in _node_wf_full:
                    _pts = _node_wf_full[_nid.lower()]
                    _next_swf[_mid][_pid] = _pts
                    _next_sv[_mid][_pid] = _pts[-1][1] if _pts else 0.0
        sess.last_sense_voltages = _next_sv
        sess.last_sense_waveforms = _next_swf

    t_base = float(sess.sim_time_s)
    delta_x: dict[str, list[float]] = {}
    delta_y: dict[str, list[float]] = {}
    for s in result.get("series") or []:
        name = s.get("name")
        ys = s.get("y") or []
        xs = s.get("x") or []
        if name and ys:
            last_val = float(ys[-1])
            if math.isfinite(last_val):
                if name.startswith("branch_current:"):
                    sess.branch_currents[name] = last_val
                elif name.startswith("node_voltage:") and "__" not in name:
                    sess.node_voltages[name] = last_val
            if "__" in name:
                continue
            buf = sess.waveforms.setdefault(name, [])
            tbuf = sess.waveform_times.setdefault(name, [])
            n_pts = len(ys)
            if n_pts <= 8:
                idxs = list(range(n_pts))
            else:
                idxs = [int(round(i * (n_pts - 1) / 7.0)) for i in range(8)]
            step_x: list[float] = []
            step_y: list[float] = []
            for idx_s in idxs:
                yv = round(float(ys[idx_s]), 4)
                t_rel = float(xs[idx_s]) if idx_s < len(xs) else (dt * idx_s / max(n_pts - 1, 1))
                tv = round(t_base + t_rel, 9)
                buf.append(yv)
                tbuf.append(tv)
                step_y.append(yv)
                step_x.append(tv)
            delta_x[name] = step_x
            delta_y[name] = step_y
            if len(buf) > 240:
                del buf[:-240]
                del tbuf[:-240]

    def _norm_status(val):
        raw = getattr(val, "value", val)
        return str(raw).strip().upper() if raw not in (None, "") else ""

    top_status = raw_resp.get("status", "VALID")
    top_norm = _norm_status(top_status) or "VALID"
    res_raw = result.get("status")
    res_norm = _norm_status(res_raw) or top_norm
    if top_norm != "VALID" and res_norm == "VALID":
        res_norm = top_norm
    res_status = res_norm if res_raw in (None, "") or top_norm != "VALID" else res_raw
    res_diags = result.get("diagnostics") or raw_resp.get("diagnostics") or []
    _bad_statuses = {"INVALID_CIRCUIT", "UNSUPPORTED", "ERROR", "FAILED", "COMPILE_ERROR"}
    if top_norm not in _bad_statuses and res_norm not in _bad_statuses:
        sess.sim_time_s = round(sess.sim_time_s + dt, 9)

    payload_out = {
        "status": top_status,
        "session_id": sess.session_id,
        "sim_time": sess.sim_time_s,
        "result": {
            "status": res_status,
            "delta_series": True,
            "measurements": result.get("measurements") or [],
            "diagnostics": res_diags,
            "series": [
                {
                    "name": k,
                    "unit": "A" if k.startswith("branch_current:") else "V",
                    "x_name": "time",
                    "x_unit": "s",
                    "x": delta_x.get(k, []),
                    "y": v,
                }
                for k, v in delta_y.items()
            ],
            "metadata": {
                **{k: v for k, v in meta.items() if k not in {"netlist", "_mcu_input_nodes"}},
                "sim_time": sess.sim_time_s,
            },
        },
    }
    return json.dumps(
        payload_out,
        default=lambda o: float(o) if hasattr(o, "__float__") else str(o),
    ).encode("utf-8")


def _get_seq_cond(sess: StatefulSimSession) -> threading.Condition:
    cond = getattr(sess, "_seq_cond", None)
    if cond is None:
        cond = threading.Condition(sess.exec_lock)
        setattr(sess, "_seq_cond", cond)
    return cond


def _bump_session_epoch(sess: StatefulSimSession, new_epoch: int | None = None) -> int:
    cur = int(getattr(sess, "epoch", 0))
    nxt = int(new_epoch) if new_epoch is not None else (cur + 1)
    setattr(sess, "epoch", nxt)
    setattr(sess, "last_seq", 0)
    cond = getattr(sess, "_seq_cond", None)
    if cond is not None:
        cond.notify_all()
    return nxt


@router.post("/step")
def step_simulation(body: SimStepRequest) -> Response:
    sess = _get_or_create_session(body.session_id)
    raw_dt = float(body.dt) if body.dt is not None else 0.1
    if not math.isfinite(raw_dt) or raw_dt <= 0.0:
        raw_dt = 0.1
    dt = max(1e-6, min(1.0, raw_dt))
    req_epoch = int(body.epoch) if body.epoch is not None else None
    req_seq = int(body.seq) if body.seq is not None else None

    with sess.exec_lock:
        cond = _get_seq_cond(sess)
        if req_epoch is not None:
            cur_epoch = int(getattr(sess, "epoch", 0))
            if body.reset and (req_seq is None or req_seq == 1):
                if req_epoch != cur_epoch:
                    _bump_session_epoch(sess, req_epoch)
            elif req_epoch < cur_epoch:
                return Response(
                    content=json.dumps({"stale_epoch": True, "epoch": cur_epoch}).encode("utf-8"),
                    media_type="application/json",
                )
            elif req_epoch > cur_epoch:
                _bump_session_epoch(sess, req_epoch)

        if req_seq is not None:
            deadline = time.monotonic() + 12.0
            while True:
                if req_epoch is not None and req_epoch < int(getattr(sess, "epoch", 0)):
                    return Response(
                        content=json.dumps({"stale_epoch": True, "epoch": int(getattr(sess, "epoch", 0))}).encode("utf-8"),
                        media_type="application/json",
                    )
                expected_seq = int(getattr(sess, "last_seq", 0)) + 1
                if req_seq == expected_seq:
                    break
                if req_seq < expected_seq:
                    return Response(
                        content=json.dumps({"out_of_order": True, "expected_seq": expected_seq, "epoch": int(getattr(sess, "epoch", 0))}).encode("utf-8"),
                        media_type="application/json",
                    )
                rem = deadline - time.monotonic()
                if rem <= 0:
                    return Response(
                        content=json.dumps({"out_of_order": True, "expected_seq": expected_seq, "epoch": int(getattr(sess, "epoch", 0))}).encode("utf-8"),
                        media_type="application/json",
                    )
                cond.wait(timeout=min(rem, 0.25))

        if body.experiment is not None:
            sess.last_experiment = body.experiment
            sig = _compute_structural_sig(body.experiment)
            if body.reset or (sess.structural_sig and sess.structural_sig != sig):
                sess.reset(sig)
            elif not sess.structural_sig:
                sess.structural_sig = sig
            exp_src = body.experiment
        else:
            if sess.last_experiment is None:
                return Response(
                    content=b'{"need_experiment": true}',
                    media_type="application/json",
                )
            if body.reset:
                sess.reset(sess.structural_sig)
            sig = sess.structural_sig
            exp_src = sess.last_experiment

        sess.paused = False
        raw_bytes = _execute_step_unlocked(sess, exp_src, sig, dt)
        if req_seq is not None:
            setattr(sess, "last_seq", req_seq)
            cond.notify_all()

    if req_epoch is not None or req_seq is not None:
        meta_prefix = b"{"
        if req_epoch is not None:
            meta_prefix += f'"epoch": {req_epoch}, '.encode("utf-8")
        if req_seq is not None:
            meta_prefix += f'"seq": {req_seq}, '.encode("utf-8")
        if raw_bytes.startswith(b"{"):
            raw_bytes = meta_prefix + raw_bytes[1:]

    return Response(content=raw_bytes, media_type="application/json")

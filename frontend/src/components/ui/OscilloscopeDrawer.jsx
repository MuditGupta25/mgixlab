import React, { useEffect, useMemo, useRef } from "react";

function computeScopeMetrics(values, times) {
  if (!Array.isArray(values) || values.length === 0) {
    return { vMin: "0.00", vMax: "0.00", vpp: "0.00", vrms: "0.00", freqLabel: "--" };
  }
  let minV = Infinity;
  let maxV = -Infinity;
  for (const v of values) {
    if (v < minV) minV = v;
    if (v > maxV) maxV = v;
  }
  const vpp = maxV - minV;

  let vrms = 0;
  const hasTimes = Array.isArray(times) && times.length === values.length && times.length >= 2 && times[times.length - 1] > times[0];
  if (hasTimes) {
    let area = 0;
    for (let i = 1; i < values.length; i++) {
      const dt = Math.max(0, times[i] - times[i - 1]);
      area += 0.5 * (values[i - 1] * values[i - 1] + values[i] * values[i]) * dt;
    }
    vrms = Math.sqrt(area / (times[times.length - 1] - times[0]));
  } else {
    const sumSq = values.reduce((acc, v) => acc + v * v, 0);
    vrms = Math.sqrt(sumSq / values.length);
  }

  let freqLabel = "--";
  if (hasTimes && vpp > 0.25 && values.length >= 4) {
    const mid = 0.5 * (minV + maxV);
    const risingTimes = [];
    for (let i = 1; i < values.length; i++) {
      if (values[i - 1] <= mid && values[i] > mid) {
        const dv = values[i] - values[i - 1];
        const frac = dv > 1e-9 ? (mid - values[i - 1]) / dv : 0;
        risingTimes.push(times[i - 1] + frac * (times[i] - times[i - 1]));
      }
    }
    if (risingTimes.length >= 2) {
      const span = risingTimes[risingTimes.length - 1] - risingTimes[0];
      if (span > 1e-9) {
        const hz = (risingTimes.length - 1) / span;
        freqLabel = hz >= 1e6 ? `${(hz / 1e6).toFixed(2)} MHz` : hz >= 1000 ? `${(hz / 1000).toFixed(2)} kHz` : `${hz.toFixed(1)} Hz`;
      }
    }
  }

  return {
    vMin: minV.toFixed(2),
    vMax: maxV.toFixed(2),
    vpp: vpp.toFixed(2),
    vrms: vrms.toFixed(2),
    freqLabel,
  };
}

function sliceWindow(values, times, timeDivMs) {
  if (!Array.isArray(values) || values.length === 0) return { ys: [], xs: [] };
  const hasTimes = Array.isArray(times) && times.length === values.length && times.length >= 2;
  if (!hasTimes) {
    const tail = values.slice(-160);
    return { ys: tail, xs: [] };
  }
  const windowSec = Math.max(1e-6, (timeDivMs * 10) / 1000);
  const tEnd = times[times.length - 1];
  const tStart = Math.max(times[0], tEnd - windowSec);
  let startIdx = 0;
  while (startIdx < times.length - 2 && times[startIdx + 1] < tStart) {
    startIdx++;
  }
  return {
    ys: values.slice(startIdx),
    xs: times.slice(startIdx),
    tStart,
    tEnd,
    windowSec,
  };
}

const SCOPE_DRAWER_CSS = `
        #mgix-scope-drawer {
          background: #0f172a;
          border-top: 1px solid #1e293b;
          font-size: 12px;
          color: #e2e8f0;
          flex-shrink: 0;
        }
        #mgix-scope-drawer .scope-bar {
          height: 36px;
          padding: 0 16px;
          display: flex;
          justify-content: space-between;
          align-items: center;
          gap: 10px;
        }
        #mgix-scope-drawer .scope-toggle {
          display: inline-flex;
          align-items: center;
          gap: 8px;
          font-size: 12px;
          font-weight: 600;
          color: #cbd5e1;
          background: transparent;
          border: none;
          padding: 0;
          height: auto;
          cursor: pointer;
        }
        #mgix-scope-drawer .scope-select {
          height: 24px;
          background: #020617;
          border: 1px solid #334155;
          border-radius: 4px;
          padding: 0 6px;
          color: #e2e8f0;
          font-size: 11px;
        }
      `;

const OscilloscopeDrawer = React.memo(function OscilloscopeDrawer({
  isOpen,
  onToggle,
  isRunning,
  samples = [],
  waveforms = {},
  waveformTimes = {},
  selectedChannel = "",
  onChangeChannel,
  selectedChannel2 = "",
  onChangeChannel2,
  timeDivMs = 10,
  voltsDiv = 1.0,
  onChangeTimeDiv,
  onChangeVoltsDiv,
}) {
  const canvasRef = useRef(null);
  const channelKeys = Object.keys(waveforms || {}).filter(
    (k) => k !== "time" && Array.isArray(waveforms[k]) && waveforms[k].length > 0
  );

  const ch1Raw = selectedChannel && Array.isArray(waveforms[selectedChannel]) ? waveforms[selectedChannel] : samples;
  const ch1TimesRaw = selectedChannel && Array.isArray(waveformTimes[selectedChannel]) ? waveformTimes[selectedChannel] : [];
  const ch2Raw = selectedChannel2 && Array.isArray(waveforms[selectedChannel2]) ? waveforms[selectedChannel2] : [];
  const ch2TimesRaw = selectedChannel2 && Array.isArray(waveformTimes[selectedChannel2]) ? waveformTimes[selectedChannel2] : [];

  const ch1Win = useMemo(() => sliceWindow(ch1Raw, ch1TimesRaw, timeDivMs), [ch1Raw, ch1TimesRaw, timeDivMs]);
  const ch2Win = useMemo(() => sliceWindow(ch2Raw, ch2TimesRaw, timeDivMs), [ch2Raw, ch2TimesRaw, timeDivMs]);
  const metrics = useMemo(() => computeScopeMetrics(ch1Win.ys, ch1Win.xs), [ch1Win]);

  const lastDrawMsRef = useRef(0);
  useEffect(() => {
    if (!isOpen || !canvasRef.current) return;
    const now = performance.now();
    if (isRunning && now - lastDrawMsRef.current < 50) return;
    lastDrawMsRef.current = now;
    const canvas = canvasRef.current;
    const ctx = canvas.getContext("2d");
    const w = canvas.width;
    const h = canvas.height;

    ctx.fillStyle = "#020617";
    ctx.fillRect(0, 0, w, h);

    // 10 horizontal divisions (Time/Div) and 6 vertical divisions (Volts/Div)
    const cols = 10;
    const rows = 6;
    const colW = w / cols;
    const rowH = h / rows;

    ctx.strokeStyle = "#1e293b";
    ctx.lineWidth = 1;
    for (let c = 0; c <= cols; c++) {
      const x = Math.round(c * colW) + 0.5;
      ctx.beginPath();
      ctx.moveTo(x, 0);
      ctx.lineTo(x, h);
      ctx.stroke();
    }
    for (let r = 0; r <= rows; r++) {
      const y = Math.round(r * rowH) + 0.5;
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(w, y);
      ctx.stroke();
    }

    // Ground (0V) reference line at row 5 (1 division above bottom)
    const zeroY = rowH * 5;
    ctx.strokeStyle = "#334155";
    ctx.lineWidth = 1.2;
    ctx.beginPath();
    ctx.moveTo(0, zeroY);
    ctx.lineTo(w, zeroY);
    ctx.stroke();

    ctx.fillStyle = "#64748b";
    ctx.font = "10px monospace";
    ctx.textAlign = "left";
    ctx.fillText("0V", 6, zeroY - 3);
    ctx.fillText(`+${(voltsDiv * 5).toFixed(1)}V`, 6, 11);

    const drawTrace = (win, color, lineWidth) => {
      const ys = win.ys;
      const xs = win.xs;
      if (!ys || ys.length < 2) return;

      ctx.strokeStyle = color;
      ctx.lineWidth = lineWidth;
      ctx.beginPath();

      const useTimeAxis = xs && xs.length === ys.length && win.windowSec > 0;
      const tEnd = useTimeAxis ? xs[xs.length - 1] : 0;
      const tOrigin = useTimeAxis ? tEnd - win.windowSec : 0;

      for (let i = 0; i < ys.length; i++) {
        const px = useTimeAxis
          ? ((xs[i] - tOrigin) / win.windowSec) * w
          : (i / Math.max(1, ys.length - 1)) * w;
        const py = zeroY - (ys[i] / Math.max(0.05, voltsDiv)) * rowH;
        const clampedY = Math.max(2, Math.min(h - 2, py));
        if (i === 0) ctx.moveTo(px, clampedY);
        else ctx.lineTo(px, clampedY);
      }
      ctx.stroke();
    };

    if (ch1Win.ys.length > 1) {
      if (ch2Win.ys.length > 1) {
        drawTrace(ch2Win, "#f59e0b", 1.75);
      }
      drawTrace(ch1Win, "#38bdf8", 2.1);

      if (ch1Win.xs && ch1Win.xs.length >= 2) {
        ctx.fillStyle = "#64748b";
        ctx.textAlign = "right";
        ctx.fillText(`t = ${ch1Win.xs[ch1Win.xs.length - 1].toFixed(3)}s`, w - 8, h - 5);
      }
    } else {
      ctx.fillStyle = "#64748b";
      ctx.font = "12px monospace";
      ctx.textAlign = "center";
      ctx.fillText(
        isRunning
          ? "No active node waveform captured yet (check ground & component connections)"
          : "Simulation stopped — click Start Simulation to capture live circuit waveforms",
        w / 2,
        h / 2
      );
    }
  }, [isOpen, isRunning, ch1Win, ch2Win, timeDivMs, voltsDiv]);

  const formatNodeLabel = (k) => k.replace(/^node_voltage:/, "");

  return (
    <div id="mgix-scope-drawer">
      <style>{SCOPE_DRAWER_CSS}</style>

      <div className="scope-bar">
        <button type="button" className="scope-toggle" onClick={onToggle}>
          <span
            style={{
              width: 8,
              height: 8,
              borderRadius: "50%",
              backgroundColor: isRunning ? "#10b981" : ch1Win.ys.length > 1 ? "#f59e0b" : "#64748b",
            }}
          />
          <span>Oscilloscope & Logic Probe</span>
          {!isRunning && ch1Win.ys.length > 1 && (
            <span
              style={{
                fontSize: 10,
                padding: "1px 5px",
                borderRadius: 3,
                background: "#451a03",
                border: "1px solid #b45309",
                color: "#fbbf24",
                fontFamily: "monospace",
              }}
            >
              HOLD
            </span>
          )}
          <span style={{ color: "#64748b" }}>{isOpen ? "▼" : "▲"}</span>
        </button>

        {isOpen && (
          <div style={{ display: "flex", alignItems: "center", gap: 10, fontSize: 11, flexWrap: "wrap" }}>
            <label style={{ display: "flex", alignItems: "center", gap: 5, color: "#38bdf8", fontWeight: 600 }}>
              CH1:
              <select
                className="scope-select"
                style={{ borderColor: "#0284c7" }}
                value={selectedChannel}
                onChange={(e) => onChangeChannel?.(e.target.value)}
              >
                {channelKeys.length === 0 ? (
                  <option value="">No nodes</option>
                ) : (
                  channelKeys.map((k) => (
                    <option key={k} value={k}>{formatNodeLabel(k)}</option>
                  ))
                )}
              </select>
            </label>

            <label style={{ display: "flex", alignItems: "center", gap: 5, color: "#f59e0b", fontWeight: 600 }}>
              CH2:
              <select
                className="scope-select"
                style={{ borderColor: selectedChannel2 ? "#b45309" : "#334155" }}
                value={selectedChannel2}
                onChange={(e) => onChangeChannel2?.(e.target.value)}
              >
                <option value="">Off</option>
                {channelKeys.map((k) => (
                  <option key={k} value={k}>{formatNodeLabel(k)}</option>
                ))}
              </select>
            </label>

            <span style={{ fontFamily: "monospace", color: "#38bdf8" }}>
              Min {metrics.vMin}V · Max {metrics.vMax}V · Vpp {metrics.vpp}V · RMS {metrics.vrms}V · {metrics.freqLabel}
            </span>

            <label style={{ display: "flex", alignItems: "center", gap: 5, color: "#94a3b8" }}>
              Time/Div:
              <select
                className="scope-select"
                value={timeDivMs}
                onChange={(e) => onChangeTimeDiv?.(Number(e.target.value))}
              >
                {[0.001, 0.002, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10, 25, 50, 100].map((v) => (
                  <option key={v} value={v}>{v < 1 ? `${Math.round(v * 1000)} µs` : `${v} ms`}</option>
                ))}
              </select>
            </label>

            <label style={{ display: "flex", alignItems: "center", gap: 5, color: "#94a3b8" }}>
              Volts/Div:
              <select
                className="scope-select"
                value={voltsDiv}
                onChange={(e) => onChangeVoltsDiv?.(Number(e.target.value))}
              >
                {[0.5, 1.0, 2.0, 5.0].map((v) => (
                  <option key={v} value={v}>{v.toFixed(1)} V</option>
                ))}
              </select>
            </label>
          </div>
        )}
      </div>

      {isOpen && (
        <div style={{ padding: "0 16px 10px" }}>
          <canvas
            ref={canvasRef}
            width={960}
            height={136}
            style={{ width: "100%", height: 136, borderRadius: 6, border: "1px solid #1e293b", display: "block" }}
          />
        </div>
      )}
    </div>
  );
});

export default OscilloscopeDrawer;

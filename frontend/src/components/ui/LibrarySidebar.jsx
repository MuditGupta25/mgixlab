import React, { useMemo, useState } from "react";
import { COMPONENT_MODULES } from "../index.js";

const CATEGORY_LABELS = {
  all: "All Parts",
  passive: "Passives",
  semiconductor: "Diodes & Transistors",
  ic: "ICs & Timers",
  mcu: "Microcontrollers",
  sensor: "Sensors",
  actuator: "Motors & Buzzers",
  display: "Displays & LEDs",
  switch: "Switches & Buttons",
  source: "Power & Sources",
  instrument: "Meters & Probes",
  physical: "Breadboards",
  communication: "Wireless & Comm",
  driver: "Drivers",
  reference: "References",
};

export default function LibrarySidebar({ onAddComponent }) {
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("all");

  const visibleItems = useMemo(() => {
    const q = query.trim().toLowerCase();
    return COMPONENT_MODULES.filter((item) => {
      if (item.id !== item.canonicalId && item.category !== "ic") return false;
      if (category !== "all" && item.category !== category) return false;
      if (!q) return true;
      return (
        item.id.toLowerCase().includes(q) ||
        (item.label && item.label.toLowerCase().includes(q)) ||
        item.category.toLowerCase().includes(q)
      );
    });
  }, [query, category]);

  const categories = useMemo(() => {
    const present = new Set(COMPONENT_MODULES.map((m) => m.category));
    return ["all", ...Object.keys(CATEGORY_LABELS).filter((k) => k !== "all" && present.has(k))];
  }, []);

  return (
    <aside id="mgix-library-sidebar">
      <style>{`
        #mgix-library-sidebar {
          width: 280px;
          min-width: 280px;
          max-width: 280px;
          height: 100%;
          background: #0f172a;
          border-right: 1px solid #1e293b;
          display: flex;
          flex-direction: column;
          box-sizing: border-box;
          user-select: none;
          overflow: hidden;
        }
        #mgix-library-sidebar * {
          box-sizing: border-box;
        }
        #mgix-library-sidebar .lib-header {
          padding: 12px;
          border-bottom: 1px solid #1e293b;
          display: flex;
          flex-direction: column;
          gap: 8px;
          flex-shrink: 0;
        }
        #mgix-library-sidebar .lib-title-row {
          display: flex;
          justify-content: space-between;
          align-items: center;
          font-size: 11px;
          font-weight: 700;
          letter-spacing: 0.06em;
          text-transform: uppercase;
          color: #cbd5e1;
        }
        #mgix-library-sidebar .lib-input,
        #mgix-library-sidebar .lib-select {
          width: 100%;
          height: 32px;
          padding: 0 10px;
          font-size: 12px;
          background: #020617;
          border: 1px solid #334155;
          border-radius: 6px;
          color: #f8fafc;
          outline: none;
        }
        #mgix-library-sidebar .lib-input:focus,
        #mgix-library-sidebar .lib-select:focus {
          border-color: #38bdf8;
        }
        #mgix-library-sidebar .lib-grid {
          flex: 1;
          min-height: 0;
          overflow-y: auto;
          padding: 10px;
          display: grid;
          grid-template-columns: repeat(2, minmax(0, 1fr));
          gap: 8px;
          align-content: start;
        }
        #mgix-library-sidebar .lib-card {
          display: flex;
          flex-direction: column;
          align-items: stretch;
          min-height: 98px;
          height: auto;
          padding: 8px;
          border-radius: 8px;
          background: #1e293b;
          border: 1px solid #334155;
          color: #f1f5f9;
          cursor: pointer;
          transition: border-color 0.15s, background 0.15s, transform 0.1s;
        }
        #mgix-library-sidebar .lib-card:hover {
          border-color: #38bdf8;
          background: #26354d;
        }
        #mgix-library-sidebar .lib-thumb {
          width: 100%;
          height: 50px;
          min-height: 50px;
          border-radius: 6px;
          background: #020617;
          display: flex;
          align-items: center;
          justify-content: center;
          margin-bottom: 6px;
          overflow: hidden;
        }
        #mgix-library-sidebar .lib-thumb img {
          width: 42px !important;
          height: 42px !important;
          max-width: 42px !important;
          max-height: 42px !important;
          object-fit: contain !important;
          display: block !important;
          pointer-events: none;
        }
        #mgix-library-sidebar .lib-name {
          font-size: 11px;
          font-weight: 600;
          line-height: 1.25;
          color: #f8fafc;
          white-space: nowrap;
          overflow: hidden;
          text-overflow: ellipsis;
        }
        #mgix-library-sidebar .lib-meta {
          margin-top: 3px;
          display: flex;
          justify-content: space-between;
          font-size: 10px;
          color: #94a3b8;
          font-family: monospace;
        }
      `}</style>

      <div className="lib-header">
        <div className="lib-title-row">
          <span>Component Library</span>
          <span style={{ color: "#38bdf8", fontFamily: "monospace" }}>{visibleItems.length}</span>
        </div>
        <input
          type="text"
          className="lib-input"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search resistor, NE555, ESP32..."
        />
        <select
          className="lib-select"
          value={category}
          onChange={(e) => setCategory(e.target.value)}
        >
          {categories.map((cat) => (
            <option key={cat} value={cat}>
              {CATEGORY_LABELS[cat] || cat}
            </option>
          ))}
        </select>
      </div>

      <div className="lib-grid">
        {visibleItems.map((spec) => {
          const pinCount = Object.keys(spec.ports || {}).length;
          return (
            <div
              key={spec.id}
              role="button"
              tabIndex={0}
              draggable
              className="lib-card"
              onDragStart={(e) => {
                e.dataTransfer.setData("application/x-circuit-model", spec.id);
              }}
              onClick={() => onAddComponent(spec.id)}
              onKeyDown={(e) => {
                if (e.key === "Enter" || e.key === " ") {
                  e.preventDefault();
                  onAddComponent(spec.id);
                }
              }}
              title={`Click or drag to place ${spec.label || spec.id}`}
            >
              <div className="lib-thumb">
                {spec.imageUrl ? (
                  <img loading="lazy" decoding="async" src={spec.imageUrl} alt={spec.label || spec.id} />
                ) : (
                  <span
                    style={{
                      padding: "3px 6px",
                      borderRadius: 4,
                      background: "#1e293b",
                      border: "1px solid #475569",
                      fontSize: 10,
                      fontFamily: "monospace",
                      color: "#38bdf8",
                    }}
                  >
                    {spec.id.split(".")[1].toUpperCase()}
                  </span>
                )}
              </div>
              <div className="lib-name">{spec.label || spec.id}</div>
              <div className="lib-meta">
                <span>{pinCount > 0 ? `${pinCount}p` : "Board"}</span>
                <span>{spec.width}×{spec.height}</span>
              </div>
            </div>
          );
        })}
      </div>
    </aside>
  );
}


import { useState, useEffect, useRef } from "react";
import axios from "axios";

import HexapodViewer from "./HexapodViewer.jsx";

import "./HexapodViewer.css";
import "./App.css";

const BRIDGE_URL = `http://${window.location.hostname}:3001/send`;

// Base modes
const BASE_STATES = [
  { value: "SLEEP" },
  { value: "WAIT" },
  { value: "LEG" },
  { value: "HEIGHT" },
  { value: "TOUCHING" },
  { value: "WALK" },
  { value: "CORRECT_ORIENTATION" },
  { value: "CONTINUOUS" },
];

const SMOOTH_STATES = new Set([
  "SMOOTH_TURN_LEFT",
  "SMOOTH_TURN_RIGHT",
  "SMOOTH_MOVE_FORWARD",
  "SMOOTH_MOVE_BACKWARDS",
]);

const HEIGHT_LABELS = ["out", "side", "height"];

const OPTIONS = [
  { value: 0, label: "Leg 1" },
  { value: 1, label: "Leg 2" },
  { value: 2, label: "Leg 3" },
  { value: 3, label: "Leg 4" },
  { value: 4, label: "Leg 5" },
  { value: 5, label: "Leg 6" },
];

// Standing pose: [out, side, height]
const STAND = [160, 0, -100];

const getDefaultSliders = (mode) => {
  if (mode === "LEG") {
    return Array.from({ length: 6 }, () => STAND).flat();
  }

  if (mode === "HEIGHT") {
    return [...STAND];
  }

  if (mode === "WALK") {
    return [1000];
  }

  return Array.from(
    { length: 18 },
    (_, i) => (i % 3 === 1 ? 0 : 90)
  );
};

// Number box + range slider
function SliderInput({
  label,
  value,
  min,
  max,
  step = 1,
  onChange,
}) {
  const [draft, setDraft] = useState(String(value));

  useEffect(() => {
    setDraft(String(value));
  }, [value]);

  const handleText = (text) => {
    setDraft(text);

    const n = Number(text);

    if (text.trim() !== "" && !Number.isNaN(n)) {
      const clamped = Math.min(max, Math.max(min, n));

      const normalized =
        step >= 1
          ? Math.round(clamped)
          : Number(clamped.toFixed(4));

      onChange(normalized);
    }
  };

  return (
    <div className="slider-input">
      <div>
        {label}:{" "}
        <input
          type="number"
          min={min}
          max={max}
          step={step}
          value={draft}
          onChange={(e) => handleText(e.target.value)}
          onBlur={() => setDraft(String(value))}
        />
      </div>

      <input
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(e) => onChange(Number(e.target.value))}
      />
    </div>
  );
}

export default function App() {
  const [baseState, setBaseState] = useState(
    BASE_STATES[0].value
  );

  const [activeArrow, setActiveArrow] = useState(null);

  const [choice, setChoice] = useState(OPTIONS[0].value);

  // General movement parameters
  const [sliderA, setSliderA] = useState(200);
  const [sliderX, setSliderX] = useState(80);
  const [sliderY, setSliderY] = useState(0);
  const [sliderZ, setSliderZ] = useState(-20);

  // PID parameters
  const [sliderP, setSliderP] = useState(0.1);
  const [sliderI, setSliderI] = useState(0.0001);
  const [sliderD, setSliderD] = useState(0.1);

  // Mode-specific sliders
  const [sliders, setSliders] = useState(
    () => getDefaultSliders(BASE_STATES[0].value)
  );

  const [status, setStatus] = useState("idle");

  const timer = useRef(null);

  // Arrow controls override the selected base state
  const state = activeArrow || baseState;

  // Change base mode
  const handleBaseStateChange = (newState) => {
    setBaseState(newState);

    if (newState === "SLEEP") {
      setChoice(OPTIONS[0].value);
    }

    if (newState === "LEG") {
      setSliderA(2);
      setSliderX(160);
      setSliderY(0);
      setSliderZ(-100);
    }

    setSliders(getDefaultSliders(newState));
  };

  // Keyboard controls
  useEffect(() => {
    const keyMap = {
      ArrowUp: "SMOOTH_MOVE_FORWARD",
      w: "SMOOTH_MOVE_FORWARD",
      W: "SMOOTH_MOVE_FORWARD",

      ArrowDown: "SMOOTH_MOVE_BACKWARDS",
      s: "SMOOTH_MOVE_BACKWARDS",
      S: "SMOOTH_MOVE_BACKWARDS",

      ArrowLeft: "SMOOTH_TURN_LEFT",
      a: "SMOOTH_TURN_LEFT",
      A: "SMOOTH_TURN_LEFT",

      ArrowRight: "SMOOTH_TURN_RIGHT",
      d: "SMOOTH_TURN_RIGHT",
      D: "SMOOTH_TURN_RIGHT",
    };

    const onKeyDown = (e) => {
      if (
        e.target.tagName === "INPUT" ||
        e.target.tagName === "SELECT" ||
        e.target.tagName === "TEXTAREA"
      ) {
        return;
      }

      const mapped = keyMap[e.key];

      if (mapped) {
        e.preventDefault();
        setActiveArrow(mapped);
      }
    };

    const onKeyUp = (e) => {
      const mapped = keyMap[e.key];

      if (mapped) {
        setActiveArrow((prev) =>
          prev === mapped ? null : prev
        );
      }
    };

    const onBlur = () => setActiveArrow(null);

    window.addEventListener("keydown", onKeyDown);
    window.addEventListener("keyup", onKeyUp);
    window.addEventListener("blur", onBlur);

    return () => {
      window.removeEventListener("keydown", onKeyDown);
      window.removeEventListener("keyup", onKeyUp);
      window.removeEventListener("blur", onBlur);
    };
  }, []);

  // Send data to the robot whenever controls change
  useEffect(() => {
    clearTimeout(timer.current);

    timer.current = setTimeout(async () => {
      try {
        let payloadSliders = sliders;

        if (state === "LEG") {
          payloadSliders = [sliderA, ...sliders];
        } else if (SMOOTH_STATES.has(state)) {
          payloadSliders = [
            sliderP,
            sliderI,
            sliderD,
            sliderA,
            sliderX,
            sliderY,
            sliderZ,
          ];
        }

        await axios.post(BRIDGE_URL, {
          state,
          choice,
          sliders: payloadSliders,
        });

        setStatus("sent");
      } catch (e) {
        setStatus("error: " + e.message);
      }
    }, 1);

    return () => clearTimeout(timer.current);
  }, [
    state,
    choice,
    sliderP,
    sliderI,
    sliderD,
    sliderA,
    sliderX,
    sliderY,
    sliderZ,
    sliders,
  ]);

  // Update individual mode slider
  const setSlider = (i, v) => {
    setSliders((prev) =>
      prev.map((x, idx) => (idx === i ? v : x))
    );
  };

  const isLegMode = baseState === "LEG";
  const isHeightMode = baseState === "HEIGHT";

  const minVal =
    isLegMode || isHeightMode ? -400 : 0;

  const maxVal =
    isLegMode || isHeightMode ? 400 : 180;

  // Arrow button styling
  const arrowBtnStyle = (targetState) => ({
    width: 84,
    height: 84,
    fontSize: 28,
    fontWeight: "bold",
    borderRadius: 16,
    border: "2px solid #444",

    background:
      activeArrow === targetState
        ? "#1a9c5b"
        : "#f2f2f2",

    color:
      activeArrow === targetState
        ? "#fff"
        : "#222",

    cursor: "pointer",
    userSelect: "none",
    touchAction: "none",
  });

  // Pointer events for directional controls
  const bindArrow = (targetState) => ({
    onPointerDown: (e) => {
      e.currentTarget.setPointerCapture(e.pointerId);
      setActiveArrow(targetState);
    },

    onPointerUp: () => setActiveArrow(null),

    onPointerCancel: () => setActiveArrow(null),

    onLostPointerCapture: () => setActiveArrow(null),
  });

  return (
    <div className="app-layout">

      {/* LEFT: Remote controls */}
      <div className="remote-panel">

        {/* Directional Remote Pad */}
        <div
          style={{
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            gap: 12,
            padding: 20,
            borderRadius: 16,
            background: "#fafafa",
            border: "1px solid #ddd",
          }}
        >
          <div style={{ fontSize: 13, color: "#666" }}>
            Active State: <strong>{state}</strong>
          </div>

          {/* Forward */}
          <button
            type="button"
            aria-label="Move Forward"
            style={arrowBtnStyle("SMOOTH_MOVE_FORWARD")}
            {...bindArrow("SMOOTH_MOVE_FORWARD")}
          >
            ▲
          </button>

          <div style={{ display: "flex", gap: 12 }}>

            {/* Left */}
            <button
              type="button"
              aria-label="Turn Left"
              style={arrowBtnStyle("SMOOTH_TURN_LEFT")}
              {...bindArrow("SMOOTH_TURN_LEFT")}
            >
              ◄
            </button>

            {/* Backwards */}
            <button
              type="button"
              aria-label="Move Backwards"
              style={arrowBtnStyle("SMOOTH_MOVE_BACKWARDS")}
              {...bindArrow("SMOOTH_MOVE_BACKWARDS")}
            >
              ▼
            </button>

            {/* Right */}
            <button
              type="button"
              aria-label="Turn Right"
              style={arrowBtnStyle("SMOOTH_TURN_RIGHT")}
              {...bindArrow("SMOOTH_TURN_RIGHT")}
            >
              ►
            </button>

          </div>

          <div style={{ fontSize: 12, color: "#888" }}>
            Hold arrow button (or W / A / S / D) to move
          </div>
        </div>

        {/* Base Mode Selector */}
        <div
          style={{
            display: "flex",
            flexDirection: "column",
            gap: 8,
          }}
        >
          <label>
            <strong>Idle / Base Mode:</strong>&nbsp;

            <select
              value={baseState}
              onChange={(e) =>
                handleBaseStateChange(e.target.value)
              }
              style={{
                padding: "6px 10px",
                fontSize: 15,
              }}
            >
              {BASE_STATES.map((s) => (
                <option key={s.value} value={s.value}>
                  {s.value}
                </option>
              ))}
            </select>
          </label>
        </div>

        {/* Sliders Section */}
        <div
          style={{
            display: "flex",
            flexDirection: "column",
            gap: 16,
          }}
        >

          {/* Smooth Movement Settings */}
          <details open>
            <summary
              style={{
                cursor: "pointer",
                fontWeight: "bold",
              }}
            >
              Drive &amp; Smooth Gait Settings
            </summary>

            <div className="slider-row">

              <SliderInput
                label="SPEED"
                value={sliderA}
                min={50}
                max={10000}
                onChange={setSliderA}
              />

              <SliderInput
                label="P"
                value={sliderP}
                min={0}
                step={0.0001}
                max={50}
                onChange={setSliderP}
              />

              <SliderInput
                label="I"
                value={sliderI}
                min={0}
                step={0.0001}
                max={1}
                onChange={setSliderI}
              />

              <SliderInput
                label="D"
                value={sliderD}
                min={0}
                step={0.0001}
                max={50}
                onChange={setSliderD}
              />

              <SliderInput
                label="X"
                value={sliderX}
                min={-1000}
                max={1000}
                onChange={setSliderX}
              />

            </div>
          </details>

          {/* HEIGHT Mode */}
          {baseState === "HEIGHT" && (
            <div className="single">
              <h4>Height Controls</h4>

              <div className="slider-row">
                {HEIGHT_LABELS.map((label, i) => (
                  <SliderInput
                    key={label}
                    label={label}
                    value={sliders[i]}
                    min={minVal}
                    max={maxVal}
                    onChange={(v) => setSlider(i, v)}
                  />
                ))}
              </div>
            </div>
          )}

          {/* WALK Mode */}
          {baseState === "WALK" && (
            <div className="single">
              <h4>Walk Controls</h4>

              <div className="slider-row">
                <SliderInput
                  label="Move Time (ms)"
                  value={sliders[0]}
                  min={100}
                  max={3000}
                  onChange={(v) => setSlider(0, v)}
                />
              </div>
            </div>
          )}

          {/* LEG Mode */}
          {baseState === "LEG" && (
            <>
              <SliderInput
                label="A"
                value={sliderA}
                min={-1000}
                max={1000}
                onChange={setSliderA}
              />

              {OPTIONS.map((leg) => {
                const baseIndex = leg.value * 3;

                return (
                  <div
                    key={leg.value}
                    className="single"
                  >
                    <h4>{leg.label}</h4>

                    <div className="slider-row">
                      {[0, 1, 2].map((joint) => {
                        const sliderIndex =
                          baseIndex + joint;

                        return (
                          <SliderInput
                            key={joint}
                            label={`Slider ${joint + 1}`}
                            value={sliders[sliderIndex]}
                            min={minVal}
                            max={maxVal}
                            onChange={(v) =>
                              setSlider(sliderIndex, v)
                            }
                          />
                        );
                      })}
                    </div>
                  </div>
                );
              })}
            </>
          )}

        </div>

        {/* Communication Status */}
        <p
          className={`status${
            status.startsWith("error") ? " error" : ""
          }`}
        >
          Status: {status}
        </p>

      </div>

      {/* RIGHT: 3D Robot Visualization */}
      <div className="visual-panel">
        <HexapodViewer />
      </div>

    </div>
  );
}

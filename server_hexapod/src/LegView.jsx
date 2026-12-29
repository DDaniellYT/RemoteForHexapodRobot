import { useState, useEffect } from "react";

// Top-down view of the positions the robot reports (front of the robot = top).
// These are commanded positions: the servos give no feedback.

const L1 = 70, L2 = 150, L3 = 160; // same as kinematics.py
const STAND = [160, 0, -100];
const Y_OFFSET = [100, 0, -100, 100, 0, -100]; // same as leg_Ctrl.py

// Leg order matches robot.py. front: +1 front, 0 middle, -1 back
const LEGS = [
  { name: "back right", side: -1, front: -1 },
  { name: "middle right", side: -1, front: 0 },
  { name: "front right", side: -1, front: 1 },
  { name: "back left", side: 1, front: -1 },
  { name: "middle left", side: 1, front: 0 },
  { name: "front left", side: 1, front: 1 },
];

const reachable = ([x, y, z], i) => {
  const r = Math.hypot(x, y + Y_OFFSET[i]) - L1;
  const d = Math.hypot(r, z);
  return d >= L3 - L2 && d <= L2 + L3;
};

const POSITIONS_URL = `http://${window.location.hostname}:3001/positions`;

export default function LegView({ state }) {
  const [report, setReport] = useState({ positions: null, age: null });

  useEffect(() => {
    let timer;
    let stopped = false;
    const poll = async () => {
      try {
        const res = await fetch(POSITIONS_URL);
        const data = await res.json();
        if (!stopped) setReport(data);
      } catch {
        if (!stopped) setReport({ positions: null, age: null });
      }
      if (!stopped) timer = setTimeout(poll, 200);
    };
    poll();
    return () => {
      stopped = true;
      clearTimeout(timer);
    };
  }, []);

  const { positions, age } = report;
  const live = positions !== null && age < 1000;
  const shown = LEGS.map((_, i) => (positions ? positions.slice(i * 3, i * 3 + 3) : STAND));

  return (
    <div>
      <svg viewBox="-500 -430 1000 860" role="img"
        aria-label="Top view of the robot's legs" fill="currentColor" stroke="currentColor">
        <rect x="-60" y="-140" width="120" height="280" rx="30" fillOpacity="0.1" strokeWidth="4" />
        <text y="-165" textAnchor="middle" fontSize="30" stroke="none">front</text>
        {LEGS.map((leg, i) => {
          const [out, side, height] = shown[i];
          const mx = leg.side * 60;
          const my = -leg.front * 110;
          const fx = mx + leg.side * out;
          const fy = my - side - Y_OFFSET[i]; // +side now points towards the front
          const ok = reachable(shown[i], i);
          const color = !ok ? "#d93025" : height > -50 ? "#e08a00" : "#1a9c5b";
          return (
            <g key={leg.name} opacity={live ? 1 : 0.3}>
              <line x1={mx} y1={my} x2={fx} y2={fy} stroke={color} strokeWidth="12" strokeLinecap="round" />
              <circle cx={mx} cy={my} r="10" />
              <circle cx={fx} cy={fy} r="24" fill={color} stroke="none" />
              <text x={fx} y={fy + 58} textAnchor="middle" fontSize="28" stroke="none">
                {i + 1}: z {height}{ok ? "" : " (out of reach)"}
              </text>
            </g>
          );
        })}
      </svg>
      <p>
        {!live
          ? "Not receiving positions from the robot."
          : state === "SLEEP"
            ? "Servos released: these are the last positions sent to them."
            : "Green: foot low. Orange: foot raised. Red: out of reach."}
      </p>
    </div>
  );
}

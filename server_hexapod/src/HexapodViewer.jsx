
import React, { useEffect, useState } from "react";
import { Canvas } from "@react-three/fiber";
import { OrbitControls, Grid } from "@react-three/drei";
import HexapodModel from "./HexapodModel";

const POSITIONS_URL =
  `http://${window.location.hostname}:3001/positions`;

export default function HexapodViewer() {
  const [report, setReport] = useState({
    positions: null,
    age: null
  });

  useEffect(() => {
    let timer;
    let stopped = false;

    const poll = async () => {
      try {
        const response = await fetch(POSITIONS_URL);
        const data = await response.json();

        if (!stopped) setReport(data);
      } catch {
        if (!stopped) {
          setReport({ positions: null, age: null });
        }
      }

      if (!stopped) timer = setTimeout(poll, 200);
    };

    poll();

    return () => {
      stopped = true;
      clearTimeout(timer);
    };
  }, []);

  const live =
    report.positions !== null && report.age < 1000;

  return (
    <div className="hexapod-viewer">
      <div className="viewer-header">
        <strong>3D Hexapod</strong>
        <span className={live ? "live" : "offline"}>
          {live ? "● LIVE" : "● OFFLINE"}
        </span>
      </div>

      <Canvas
        camera={{
          position: [500, -650, 550],
          up: [0, 0, 1],
          fov: 45,
          near: 1,
          far: 3000
        }}
      >
        <color attach="background" args={["#181c24"]} />

        <ambientLight intensity={1.2} />
        <directionalLight
          position={[300, 400, 500]}
          intensity={2}
        />

        <Grid
          position={[0, 0, -80]}
          rotation={[Math.PI / 2, 0, 0]}
          args={[1200, 1200]}
          cellSize={50}
          sectionSize={200}
          fadeDistance={1200}
          infiniteGrid
          cellColor="#454b55"
          sectionColor="#777f8b"
        />

        <HexapodModel positions={report.positions} />

        <OrbitControls
          makeDefault
          enableDamping
          minDistance={300}
          maxDistance={1500}
          target={[0, 0, 0]}
          object={{}}
        />
      </Canvas>

      <div className="viewer-footer">
        Drag to rotate · Scroll to zoom · Right-click to pan
      </div>
    </div>
  );
}


import React from "react";
import * as THREE from "three";

const L1 = 70;
const L2 = 150;
const L3 = 160;

function Link({ start, end, color, thickness = 16 }) {
  const a = new THREE.Vector3(...start);
  const b = new THREE.Vector3(...end);

  const direction = new THREE.Vector3().subVectors(b, a);
  const length = direction.length();

  const midpoint = new THREE.Vector3().addVectors(a, b).multiplyScalar(0.5);

  return (
    <mesh
      position={midpoint.toArray()}
      quaternion={new THREE.Quaternion().setFromUnitVectors(
        new THREE.Vector3(0, 1, 0),
        direction.normalize()
      )}
    >
      <boxGeometry args={[thickness, length, thickness]} />
      <meshStandardMaterial color={color} roughness={0.65} />
    </mesh>
  );
}

function Joint({ position, radius = 11 }) {
  return (
    <mesh position={position}>
      <sphereGeometry args={[radius, 16, 16]} />
      <meshStandardMaterial color="#252525" />
    </mesh>
  );
}

export default function HexapodLeg({ position, side, front, xyz }) {
  const [x, y, z] = xyz;

  // Coxa rotates towards the target.
  const theta1 = Math.atan2(y, x);

  // Convert Cartesian target to planar coordinates.
  const r = Math.hypot(x, y) - L1;
  const d = Math.hypot(r, z);

  const cosKnee = THREE.MathUtils.clamp(
    (L2 * L2 + L3 * L3 - d * d) / (2 * L2 * L3),
    -1, 1
  );

  const theta3 = -(Math.PI - Math.acos(cosKnee));

  const cosAlpha = THREE.MathUtils.clamp(
    (L2 * L2 + d * d - L3 * L3) / (2 * L2 * d),
    -1, 1
  );

  const alpha = Math.acos(cosAlpha);
  const theta2 = Math.atan2(z, r) + alpha;

  // Body attachment point.
  const root = position;

  // Coxa endpoint.
  const coxaEnd = [
    root[0] + side * L1 * Math.cos(theta1),
    root[1] + front * L1 * Math.sin(theta1),
    root[2]
  ];

  // Femur endpoint.
  const femurR = L2 * Math.cos(theta2);
  const femurZ = L2 * Math.sin(theta2);

  const knee = [
    coxaEnd[0] + side * femurR * Math.cos(theta1),
    coxaEnd[1] + front * femurR * Math.sin(theta1),
    coxaEnd[2] + femurZ
  ];

  // Tibia endpoint.
  const tibiaR = L3 * Math.cos(theta2 + theta3);
  const tibiaZ = L3 * Math.sin(theta2 + theta3);

  const foot = [
    knee[0] + side * tibiaR * Math.cos(theta1),
    knee[1] + front * tibiaR * Math.sin(theta1),
    knee[2] + tibiaZ
  ];

  return (
    <group>
      <Link start={root} end={coxaEnd} color="black" />
      <Link start={coxaEnd} end={knee} color="#888888" />
      <Link start={knee} end={foot} color="white" />

      <Joint position={root} />
      <Joint position={coxaEnd} />
      <Joint position={knee} />
      <Joint position={foot} radius={8} />
    </group>
  );
}

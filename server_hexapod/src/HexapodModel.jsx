import HexapodLeg from "./HexapodLeg";

const STAND = [160, 0, -100];
const Y_OFFSET = [100, 0, 100, 100, 0, 100];
const Y_MULTIPLIER = {
  [-1]: 1.0,  // Back
  [0]: 1.0,   // Middle
  [1]: 1.0    // Front
};
const LEGS = [
  { name: "Back right", side: -1, front: -1 },
  { name: "Middle right", side: -1, front: 0 },
  { name: "Front right", side: -1, front: 1 },
  { name: "Back left", side: 1, front: -1 },
  { name: "Middle left", side: 1, front: 0 },
  { name: "Front left", side: 1, front: 1 },
];

export default function HexapodModel({ positions }) {
  return (
    <group>
      {/* Central body */}
      <mesh position={[0, 0, 30]}>
        <boxGeometry args={[180, 300, 60]} />
        <meshStandardMaterial color="#e5b900" />
      </mesh>

      {LEGS.map((leg, i) => {
        const rawXYZ = positions?.slice(i * 3, i * 3 + 3) ?? STAND;

        const direction = leg.front === -1 ? -1 : 1;
        const multiplier = Y_MULTIPLIER[leg.front];

        const xyz = [
          rawXYZ[0],
          rawXYZ[1] * direction * multiplier + Y_OFFSET[i],
          rawXYZ[2]
        ];
        const root = [
          leg.side * 90,
          leg.front * 115,
          30
        ];

        return (
          <HexapodLeg
            key={leg.name}
            position={root}
            side={leg.side}
            front={leg.front}
            xyz={xyz}
          />
        );
      })}
    </group>
  );
}

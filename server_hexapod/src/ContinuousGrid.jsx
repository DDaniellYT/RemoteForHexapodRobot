import React, { useState } from 'react';

export default function ContinuousGrid({ width = 400, height = 400, gridSize = 20 }) {
  const [coords, setCoords] = useState(null);
  const [isDragging, setIsDragging] = useState(false);

  const updateCoords = (e) => {
    const rect = e.currentTarget.getBoundingClientRect();

    // Clamp values so dragging outside the grid stays within bounds
    const rawX = Math.max(0, Math.min(width - 1, Math.floor(e.clientX - rect.left)));
    const rawY = Math.max(0, Math.min(height - 1, Math.floor(e.clientY - rect.top)));

    const cellX = Math.floor(rawX / gridSize);
    const cellY = Math.floor(rawY / gridSize);

    setCoords({ rawX, rawY, cellX, cellY });
  };

  const handlePointerDown = (e) => {
    // Capture the pointer so move/up events continue firing even outside the grid
    e.currentTarget.setPointerCapture(e.pointerId);
    setIsDragging(true);
    updateCoords(e);
  };

  const handlePointerMove = (e) => {
    if (!isDragging) return;
    updateCoords(e);
  };

  const handlePointerUp = (e) => {
    if (!isDragging) return;
    e.currentTarget.releasePointerCapture(e.pointerId);
    setIsDragging(false);
  };

  return (
    <div style={{ fontFamily: 'sans-serif', userSelect: 'none' }}>
      <p>
        {coords ? (
          <>
            Pixel: <strong>({coords.rawX}, {coords.rawY})</strong> | Cell:{' '}
            <strong>({coords.cellX}, {coords.cellY})</strong>
          </>
        ) : (
          'Click and hold anywhere on the grid'
        )}
      </p>

      <div
        onPointerDown={handlePointerDown}
        onPointerMove={handlePointerMove}
        onPointerUp={handlePointerUp}
        style={{
          position: 'relative',
          width: `${width}px`,
          height: `${height}px`,
          border: '1px solid #333',
          cursor: 'crosshair',
          touchAction: 'none', // Prevents mobile/touchpad scrolling while dragging
          backgroundSize: `${gridSize}px ${gridSize}px`,
          backgroundImage:
            'linear-gradient(to right, #e5e7eb 1px, transparent 1px), linear-gradient(to bottom, #e5e7eb 1px, transparent 1px)',
        }}
      >
        {coords && (
          <div
            style={{
              position: 'absolute',
              left: coords.rawX - 4,
              top: coords.rawY - 4,
              width: 8,
              height: 8,
              borderRadius: '50%',
              backgroundColor: '#ef4444',
              pointerEvents: 'none',
            }}
          />
        )}
      </div>
    </div>
  );
}

import React from 'react';
import {AbsoluteFill, interpolate, useCurrentFrame} from 'remotion';
export const Test: React.FC = () => {
  const f = useCurrentFrame();
  const o = interpolate(f, [0, 20], [0, 1], {extrapolateRight: 'clamp'});
  const s = interpolate(f, [0, 90], [0.8, 1.1]);
  return (
    <AbsoluteFill style={{background: 'linear-gradient(160deg,#1e1b4b,#7c3aed)', justifyContent: 'center', alignItems: 'center'}}>
      <h1 style={{color: 'white', fontSize: 120, fontFamily: 'sans-serif', opacity: o, transform: `scale(${s})`}}>ai-reeler</h1>
    </AbsoluteFill>
  );
};

import React from 'react';
import {
  AbsoluteFill,
  Audio,
  Img,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';

export type SceneProps = {startFrame: number; durationFrames: number; text: string; image: string | null};
export type CaptionToken = {text: string; startMs: number; endMs: number};
export type ReelProps = {
  title: string;
  totalFrames: number;
  audio: string;
  scenes: SceneProps[];
  captions: CaptionToken[];
};

const PALETTES = [
  ['#1e1b4b', '#7c3aed'],
  ['#0c4a6e', '#06b6d4'],
  ['#7c2d12', '#f59e0b'],
  ['#14532d', '#22c55e'],
  ['#831843', '#ec4899'],
];

const Scene: React.FC<{scene: SceneProps; index: number}> = ({scene, index}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const d = scene.durationFrames;
  const zoomIn = index % 2 === 0;
  const scale = interpolate(frame, [0, d], zoomIn ? [1.05, 1.25] : [1.25, 1.05]);
  const panX = interpolate(frame, [0, d], [index % 3 === 0 ? -30 : 30, index % 3 === 0 ? 30 : -30]);
  const fade = interpolate(frame, [0, 8, d - 6, d], [0, 1, 1, 0.9], {extrapolateRight: 'clamp'});
  const [c1, c2] = PALETTES[index % PALETTES.length];
  const pop = spring({frame: frame - 4, fps, config: {damping: 12}});

  return (
    <AbsoluteFill style={{opacity: fade}}>
      {scene.image ? (
        <AbsoluteFill style={{transform: `translateX(${panX}px) scale(${scale})`}}>
          <Img src={staticFile(scene.image)} style={{width: '100%', height: '100%', objectFit: 'cover'}} />
        </AbsoluteFill>
      ) : (
        <AbsoluteFill style={{background: `linear-gradient(${160 + frame * 0.3}deg, ${c1}, ${c2})`}} />
      )}
      <AbsoluteFill style={{background: 'linear-gradient(to bottom, rgba(0,0,0,0.45), rgba(0,0,0,0) 30%, rgba(0,0,0,0) 55%, rgba(0,0,0,0.55))'}} />
      {scene.text ? (
        <div
          style={{
            position: 'absolute',
            top: 200,
            left: 60,
            right: 60,
            textAlign: 'center',
            fontFamily: 'Impact, Arial Black, sans-serif',
            fontSize: 112,
            lineHeight: 1.05,
            color: '#fff',
            textTransform: 'uppercase',
            textShadow: '0 6px 0 rgba(0,0,0,0.55), 0 0 30px rgba(0,0,0,0.5)',
            transform: `scale(${0.6 + 0.4 * pop})`,
            opacity: pop,
          }}
        >
          {scene.text}
        </div>
      ) : null}
    </AbsoluteFill>
  );
};

// whisper tokens: a token starting with a space begins a new word; merge fragments.
const toWords = (tokens: CaptionToken[]): CaptionToken[] => {
  const words: CaptionToken[] = [];
  for (const t of tokens) {
    const startsNew = /^\s/.test(t.text) || words.length === 0;
    if (startsNew) words.push({text: t.text.trim(), startMs: t.startMs, endMs: t.endMs});
    else {
      const w = words[words.length - 1];
      w.text += t.text;
      w.endMs = t.endMs;
    }
  }
  return words.filter((w) => w.text.length > 0);
};

const Captions: React.FC<{tokens: CaptionToken[]}> = ({tokens}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const ms = (frame / fps) * 1000;
  const words = React.useMemo(() => toWords(tokens), [tokens]);
  const idx = words.findIndex((w) => ms >= w.startMs && ms < w.endMs + 120);
  const active = idx === -1 ? Math.max(0, words.findIndex((w) => w.startMs > ms) - 1) : idx;
  // groups of up to 3 words that never cross a sentence end
  const groups = React.useMemo(() => {
    const g: number[][] = [];
    let cur: number[] = [];
    words.forEach((w, i) => {
      cur.push(i);
      if (cur.length === 3 || /[.!?]$/.test(w.text)) {
        g.push(cur);
        cur = [];
      }
    });
    if (cur.length) g.push(cur);
    return g;
  }, [words]);
  const group = groups.find((g) => g.includes(active)) ?? [];
  const chunkStart = group[0] ?? 0;
  const chunk = group.map((i) => words[i]);

  return (
    <div
      style={{
        position: 'absolute',
        left: 40,
        right: 40,
        top: 1180,
        display: 'flex',
        justifyContent: 'center',
        flexWrap: 'wrap',
        columnGap: 26,
        rowGap: 4,
        fontFamily: 'Impact, Arial Black, sans-serif',
        fontSize: 72,
        textTransform: 'uppercase',
      }}
    >
      {chunk.map((w, i) => {
        const on = chunkStart + i === active;
        return (
          <span
            key={chunkStart + i}
            style={{
              color: on ? '#facc15' : '#fff',
              display: 'inline-block',
              transform: `scale(${on ? 1.08 : 1})`,
              textShadow: '0 4px 0 #000, 0 0 18px rgba(0,0,0,0.8)',
              WebkitTextStroke: '3px #000',
              paintOrder: 'stroke fill',
            }}
          >
            {w.text}
          </span>
        );
      })}
    </div>
  );
};

// Simple 2D mascot: bobs, blinks, mouth opens while a word is being spoken.
const Character: React.FC<{tokens: CaptionToken[]}> = ({tokens}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const ms = (frame / fps) * 1000;
  const speaking = tokens.some((t) => ms >= t.startMs && ms <= t.endMs);
  const mouth = speaking ? 6 + 16 * Math.abs(Math.sin(frame * 0.9)) : 3;
  const bob = Math.sin(frame / 6) * 10;
  const blink = frame % 90 > 84 ? 1 : 14;
  return (
    <svg width={340} height={340} viewBox="0 0 200 200" style={{position: 'absolute', right: 40, bottom: 190, transform: `translateY(${bob}px)`}}>
      <ellipse cx="100" cy="185" rx="55" ry="8" fill="rgba(0,0,0,0.3)" />
      <circle cx="100" cy="100" r="80" fill="#fbbf24" stroke="#000" strokeWidth="6" />
      <ellipse cx="70" cy="85" rx="12" ry={blink} fill="#000" />
      <ellipse cx="130" cy="85" rx="12" ry={blink} fill="#000" />
      <ellipse cx="100" cy="135" rx="22" ry={mouth} fill="#7f1d1d" stroke="#000" strokeWidth="5" />
      <circle cx="52" cy="115" r="10" fill="#fb7185" opacity="0.6" />
      <circle cx="148" cy="115" r="10" fill="#fb7185" opacity="0.6" />
    </svg>
  );
};

export const Reel: React.FC<ReelProps> = ({scenes, captions, audio}) => (
  <AbsoluteFill style={{backgroundColor: '#000'}}>
    {scenes.map((s, i) => (
      <Sequence key={i} from={s.startFrame} durationInFrames={s.durationFrames}>
        <Scene scene={s} index={i} />
      </Sequence>
    ))}
    <Captions tokens={captions} />
    <Character tokens={captions} />
    <Audio src={staticFile(audio)} />
  </AbsoluteFill>
);


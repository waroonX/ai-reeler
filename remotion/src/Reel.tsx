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
import {font} from './fonts';

export type SceneProps = {startFrame: number; durationFrames: number; text: string; image: string | null};
export type CaptionToken = {text: string; startMs: number; endMs: number};

/** Everything a template can control. All fields optional; DEFAULT_STYLE fills the gaps. */
export type ReelStyle = {
  captions?: {
    enabled?: boolean;
    font?: string;
    fontSize?: number;
    color?: string;
    highlightColor?: string;
    highlightBg?: string | null; // box behind the active word, e.g. '#7c3aed'
    strokeColor?: string;
    strokeWidth?: number;
    top?: number; // px from top (frame is 1920 tall)
    wordsPerGroup?: number;
    uppercase?: boolean;
  };
  headline?: {
    enabled?: boolean;
    font?: string;
    fontSize?: number;
    color?: string;
    top?: number;
    uppercase?: boolean;
    animation?: 'pop' | 'slide' | 'fade';
    bg?: string | null; // banner behind the headline
  };
  motion?: {
    zoom?: number; // Ken Burns zoom amount, 0 = static, 0.2 = default
    pan?: number; // px of horizontal drift
    transition?: 'fade' | 'cut' | 'flash';
  };
  overlay?: {top?: number; bottom?: number}; // 0-1 darkness of top/bottom shading
  mascot?: {enabled?: boolean; color?: string; position?: 'left' | 'right'};
  progressBar?: {enabled?: boolean; color?: string};
  background?: string[][]; // gradient pairs for scenes without an image
};

export const DEFAULT_STYLE: Required<{[K in keyof ReelStyle]-?: Required<NonNullable<ReelStyle[K]>>}> = {
  captions: {
    enabled: true,
    font: 'Impact',
    fontSize: 72,
    color: '#ffffff',
    highlightColor: '#facc15',
    highlightBg: null,
    strokeColor: '#000000',
    strokeWidth: 3,
    top: 1180,
    wordsPerGroup: 3,
    uppercase: true,
  },
  headline: {enabled: true, font: 'Impact', fontSize: 112, color: '#ffffff', top: 200, uppercase: true, animation: 'pop', bg: null},
  motion: {zoom: 0.2, pan: 30, transition: 'fade'},
  overlay: {top: 0.45, bottom: 0.55},
  mascot: {enabled: true, color: '#fbbf24', position: 'right'},
  progressBar: {enabled: false, color: '#facc15'},
  background: [
    ['#1e1b4b', '#7c3aed'],
    ['#0c4a6e', '#06b6d4'],
    ['#7c2d12', '#f59e0b'],
    ['#14532d', '#22c55e'],
    ['#831843', '#ec4899'],
  ],
};

export type ReelProps = {
  title: string;
  totalFrames: number;
  audio: string;
  scenes: SceneProps[];
  captions: CaptionToken[];
  style?: ReelStyle;
};

type S = typeof DEFAULT_STYLE;
const merge = (s?: ReelStyle): S => {
  const d = DEFAULT_STYLE;
  return {
    captions: {...d.captions, ...s?.captions},
    headline: {...d.headline, ...s?.headline},
    motion: {...d.motion, ...s?.motion},
    overlay: {...d.overlay, ...s?.overlay},
    mascot: {...d.mascot, ...s?.mascot},
    progressBar: {...d.progressBar, ...s?.progressBar},
    background: s?.background?.length ? s.background : d.background,
  };
};

const Scene: React.FC<{scene: SceneProps; index: number; st: S}> = ({scene, index, st}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const d = scene.durationFrames;
  const z = st.motion.zoom;
  const zoomIn = index % 2 === 0;
  const scale = interpolate(frame, [0, d], zoomIn ? [1.05, 1.05 + z] : [1.05 + z, 1.05]);
  const dir = index % 3 === 0 ? 1 : -1;
  const panX = interpolate(frame, [0, d], [-st.motion.pan * dir, st.motion.pan * dir]);
  const t = st.motion.transition;
  const fade = t === 'fade' ? interpolate(frame, [0, 8, d - 6, d], [0, 1, 1, 0.9], {extrapolateRight: 'clamp'}) : 1;
  const flash = t === 'flash' ? interpolate(frame, [0, 5], [0.9, 0], {extrapolateRight: 'clamp'}) : 0;
  const [c1, c2] = st.background[index % st.background.length];
  const h = st.headline;
  const pop = spring({frame: frame - 4, fps, config: {damping: 12}});
  const headTransform =
    h.animation === 'pop' ? `scale(${0.6 + 0.4 * pop})` : h.animation === 'slide' ? `translateY(${(1 - pop) * -120}px)` : 'none';

  return (
    <AbsoluteFill style={{opacity: fade}}>
      {scene.image ? (
        <AbsoluteFill style={{transform: `translateX(${panX}px) scale(${scale})`}}>
          <Img src={staticFile(scene.image)} style={{width: '100%', height: '100%', objectFit: 'cover'}} />
        </AbsoluteFill>
      ) : (
        <AbsoluteFill style={{background: `linear-gradient(${160 + frame * 0.3}deg, ${c1}, ${c2})`}} />
      )}
      <AbsoluteFill
        style={{
          background: `linear-gradient(to bottom, rgba(0,0,0,${st.overlay.top}), rgba(0,0,0,0) 30%, rgba(0,0,0,0) 55%, rgba(0,0,0,${st.overlay.bottom}))`,
        }}
      />
      {h.enabled && scene.text ? (
        <div style={{position: 'absolute', top: h.top, left: 60, right: 60, display: 'flex', justifyContent: 'center'}}>
          <div
            style={{
              textAlign: 'center',
              fontFamily: font(h.font),
              fontSize: h.fontSize,
              lineHeight: 1.05,
              color: h.color,
              textTransform: h.uppercase ? 'uppercase' : 'none',
              textShadow: h.bg ? 'none' : '0 6px 0 rgba(0,0,0,0.55), 0 0 30px rgba(0,0,0,0.5)',
              background: h.bg ?? undefined,
              padding: h.bg ? '12px 28px' : 0,
              borderRadius: h.bg ? 18 : 0,
              transform: headTransform,
              opacity: h.animation === 'fade' ? pop : Math.min(1, pop * 1.5),
            }}
          >
            {scene.text}
          </div>
        </div>
      ) : null}
      {flash > 0 ? <AbsoluteFill style={{backgroundColor: '#fff', opacity: flash}} /> : null}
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

const Captions: React.FC<{tokens: CaptionToken[]; st: S}> = ({tokens, st}) => {
  const c = st.captions;
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const ms = (frame / fps) * 1000;
  const words = React.useMemo(() => toWords(tokens), [tokens]);
  const idx = words.findIndex((w) => ms >= w.startMs && ms < w.endMs + 120);
  const active = idx === -1 ? Math.max(0, words.findIndex((w) => w.startMs > ms) - 1) : idx;
  // groups of up to N words that never cross a sentence end
  const groups = React.useMemo(() => {
    const g: number[][] = [];
    let cur: number[] = [];
    words.forEach((w, i) => {
      cur.push(i);
      if (cur.length === c.wordsPerGroup || /[.!?]$/.test(w.text)) {
        g.push(cur);
        cur = [];
      }
    });
    if (cur.length) g.push(cur);
    return g;
  }, [words, c.wordsPerGroup]);
  const group = groups.find((g) => g.includes(active)) ?? [];

  return (
    <div
      style={{
        position: 'absolute',
        left: 40,
        right: 40,
        top: c.top,
        display: 'flex',
        justifyContent: 'center',
        flexWrap: 'wrap',
        columnGap: 26,
        rowGap: 4,
        fontFamily: font(c.font),
        fontSize: c.fontSize,
        textTransform: c.uppercase ? 'uppercase' : 'none',
      }}
    >
      {group.map((i) => {
        const on = i === active;
        const boxed = on && c.highlightBg;
        return (
          <span
            key={i}
            style={{
              display: 'inline-block',
              color: on ? c.highlightColor : c.color,
              background: boxed ? c.highlightBg! : undefined,
              padding: boxed ? '0 14px' : 0,
              borderRadius: boxed ? 12 : 0,
              transform: `scale(${on ? 1.08 : 1})`,
              textShadow: boxed ? 'none' : `0 4px 0 ${c.strokeColor}, 0 0 18px rgba(0,0,0,0.8)`,
              WebkitTextStroke: c.strokeWidth > 0 && !boxed ? `${c.strokeWidth}px ${c.strokeColor}` : undefined,
              paintOrder: 'stroke fill',
            }}
          >
            {words[i].text}
          </span>
        );
      })}
    </div>
  );
};

// Simple 2D mascot: bobs, blinks, mouth opens while a word is being spoken.
const Character: React.FC<{tokens: CaptionToken[]; st: S}> = ({tokens, st}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const ms = (frame / fps) * 1000;
  const speaking = tokens.some((t) => ms >= t.startMs && ms <= t.endMs);
  const mouth = speaking ? 6 + 16 * Math.abs(Math.sin(frame * 0.9)) : 3;
  const bob = Math.sin(frame / 6) * 10;
  const blink = frame % 90 > 84 ? 1 : 14;
  const side = st.mascot.position === 'left' ? {left: 40} : {right: 40};
  return (
    <svg width={340} height={340} viewBox="0 0 200 200" style={{position: 'absolute', ...side, bottom: 190, transform: `translateY(${bob}px)`}}>
      <ellipse cx="100" cy="185" rx="55" ry="8" fill="rgba(0,0,0,0.3)" />
      <circle cx="100" cy="100" r="80" fill={st.mascot.color} stroke="#000" strokeWidth="6" />
      <ellipse cx="70" cy="85" rx="12" ry={blink} fill="#000" />
      <ellipse cx="130" cy="85" rx="12" ry={blink} fill="#000" />
      <ellipse cx="100" cy="135" rx="22" ry={mouth} fill="#7f1d1d" stroke="#000" strokeWidth="5" />
      <circle cx="52" cy="115" r="10" fill="#fb7185" opacity="0.6" />
      <circle cx="148" cy="115" r="10" fill="#fb7185" opacity="0.6" />
    </svg>
  );
};

const Progress: React.FC<{st: S}> = ({st}) => {
  const frame = useCurrentFrame();
  const {durationInFrames} = useVideoConfig();
  return (
    <div style={{position: 'absolute', left: 0, bottom: 0, height: 12, width: `${(frame / durationInFrames) * 100}%`, background: st.progressBar.color}} />
  );
};

export const Reel: React.FC<ReelProps> = ({scenes, captions, audio, style}) => {
  const st = merge(style);
  return (
    <AbsoluteFill style={{backgroundColor: '#000'}}>
      {scenes.map((s, i) => (
        <Sequence key={i} from={s.startFrame} durationInFrames={s.durationFrames}>
          <Scene scene={s} index={i} st={st} />
        </Sequence>
      ))}
      {st.captions.enabled ? <Captions tokens={captions} st={st} /> : null}
      {st.mascot.enabled ? <Character tokens={captions} st={st} /> : null}
      {st.progressBar.enabled ? <Progress st={st} /> : null}
      {audio ? <Audio src={staticFile(audio)} /> : null}
    </AbsoluteFill>
  );
};

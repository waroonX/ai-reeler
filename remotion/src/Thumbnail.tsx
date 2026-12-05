import React from 'react';
import {AbsoluteFill, Img, staticFile} from 'remotion';
import {font} from './fonts';
import type {ReelStyle} from './Reel';

export type ThumbProps = {
  title: string; // 2-5 punchy words
  highlight?: string; // the word that gets the colored box
  image: string | null; // path inside the public dir
  style?: ReelStyle;
  layout?: 'bold' | 'spotlight'; // bold = big boxed title over the image; spotlight = subject in the light, serif title below
  kicker?: string; // spotlight: small spaced line above the subject
  subtitle?: string; // spotlight: one-line insight under the title
  focus?: [number, number]; // spotlight: where the subject is in the image, in % (x, y)
};

const clean = (w: string) => w.toLowerCase().replace(/[^a-z0-9]/g, '');

/** The cover: scene image, dark shading, big title with one boxed word. Text sits in the middle 3:4 area. */
export const ThumbnailView: React.FC<ThumbProps> = (p) => (p.layout === 'spotlight' ? <SpotlightThumb {...p} /> : <BoldThumb {...p} />);

/** Calm/quote cover: the subject sits in an oval of light and is never covered; small kicker on top,
 * serif title (one word in amber italics), a thin rule and a one-line insight in the lower third. */
const SpotlightThumb: React.FC<ThumbProps> = ({title, highlight, image, style, kicker, subtitle, focus}) => {
  const [fx, fy] = focus ?? [50, 40];
  const serif = font(style?.headline?.font ?? 'Cormorant Garamond');
  const small = font(style?.watermark?.font ?? 'Lora');
  const amber = '#e8b26a';
  const hl = highlight ? clean(highlight) : '';
  const words = title.trim().split(/\s+/);
  const wm = style?.watermark;
  return (
    <AbsoluteFill style={{backgroundColor: '#05080a'}}>
      {image ? (
        <Img src={staticFile(image)} style={{position: 'absolute', width: '100%', height: '78%', top: 0, objectFit: 'cover', objectPosition: `${fx}% ${fy}%`}} />
      ) : null}
      {/* spotlight: darken everything except an oval of light around the subject */}
      <AbsoluteFill style={{background: `radial-gradient(ellipse 62% 34% at 50% 38%, rgba(0,0,0,0) 0%, rgba(0,0,0,0.15) 45%, rgba(0,0,0,0.72) 100%)`}} />
      {/* fade the image into the dark title area */}
      <AbsoluteFill style={{background: 'linear-gradient(rgba(5,8,10,0.55) 0%, rgba(5,8,10,0) 14%, rgba(5,8,10,0) 56%, rgba(5,8,10,0.92) 74%, #05080a 82%)'}} />
      {kicker ? (
        <div style={{position: 'absolute', top: 120, left: 0, right: 0, textAlign: 'center', fontFamily: small, fontSize: 34,
          letterSpacing: 12, color: '#f5efe6', opacity: 0.85, textTransform: 'uppercase'}}>{kicker}</div>
      ) : null}
      <div style={{position: 'absolute', left: 90, right: 90, top: 1290, display: 'flex', flexDirection: 'column', alignItems: 'center', textAlign: 'center'}}>
        <div style={{width: 120, height: 3, background: amber, opacity: 0.9, marginBottom: 44}} />
        <div style={{fontFamily: serif, fontSize: 104, lineHeight: 1.08, color: '#f5efe6', textShadow: '0 4px 30px rgba(0,0,0,0.8)'}}>
          {words.map((w, i) => {
            const on = hl && clean(w) === hl;
            return (
              <span key={i} style={on ? {color: amber, fontStyle: 'italic'} : undefined}>
                {w}{i < words.length - 1 ? ' ' : ''}
              </span>
            );
          })}
        </div>
        {subtitle ? (
          <div style={{marginTop: 34, fontFamily: small, fontSize: 40, fontStyle: 'italic', color: '#f5efe6', opacity: 0.75}}>{subtitle}</div>
        ) : null}
      </div>
      {wm?.enabled && wm.text ? (
        <div style={{position: 'absolute', left: 0, right: 0, bottom: 90, textAlign: 'center', fontFamily: small, fontSize: 30, color: '#fff', opacity: 0.5}}>
          {wm.text}
        </div>
      ) : null}
    </AbsoluteFill>
  );
};

const BoldThumb: React.FC<ThumbProps> = ({title, highlight, image, style}) => {
  const c = style?.captions ?? {};
  const f = font(c.font ?? 'Bebas Neue');
  const box = c.highlightBg ?? '#e11d48';
  const words = title.trim().split(/\s+/);
  const hl = highlight ? clean(highlight) : '';
  const wm = style?.watermark;
  return (
    <AbsoluteFill style={{backgroundColor: '#000'}}>
      {image ? <Img src={staticFile(image)} style={{width: '100%', height: '100%', objectFit: 'cover', transform: 'scale(1.08)'}} /> : null}
      <AbsoluteFill style={{background: 'linear-gradient(rgba(0,0,0,0.1), rgba(0,0,0,0.3) 50%, rgba(0,0,0,0.45))'}} />
      <AbsoluteFill
        style={{
          justifyContent: 'center',
          alignItems: 'center',
          padding: '0 80px',
          flexDirection: 'row',
          flexWrap: 'wrap',
          alignContent: 'center',
          columnGap: 34,
          rowGap: 10,
          fontFamily: f,
          fontSize: 190,
          lineHeight: 1,
          color: '#fff',
          textTransform: 'uppercase',
          textAlign: 'center',
        }}
      >
        {words.map((w, i) => {
          const on = hl && clean(w) === hl;
          return (
            <span
              key={i}
              style={{
                padding: on ? '0 24px' : 0,
                borderRadius: 18,
                background: on ? box : 'transparent',
                textShadow: on ? 'none' : '0 6px 0 rgba(0,0,0,0.6), 0 0 40px rgba(0,0,0,0.6)',
              }}
            >
              {w}
            </span>
          );
        })}
      </AbsoluteFill>
      {wm?.enabled && wm.text ? (
        <div style={{position: 'absolute', left: 0, right: 0, bottom: 260, textAlign: 'center', fontFamily: font(wm.font ?? 'Lora'), fontSize: 34, color: '#fff', opacity: 0.6}}>
          {wm.text}
        </div>
      ) : null}
    </AbsoluteFill>
  );
};

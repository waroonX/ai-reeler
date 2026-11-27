import React from 'react';
import {AbsoluteFill, Img, staticFile} from 'remotion';
import {font} from './fonts';
import type {ReelStyle} from './Reel';

export type ThumbProps = {
  title: string; // 2-5 punchy words
  highlight?: string; // the word that gets the colored box
  image: string | null; // path inside the public dir
  style?: ReelStyle;
};

const clean = (w: string) => w.toLowerCase().replace(/[^a-z0-9]/g, '');

/** The cover: scene image, dark shading, big title with one boxed word. Text sits in the middle 3:4 area. */
export const ThumbnailView: React.FC<ThumbProps> = ({title, highlight, image, style}) => {
  const c = style?.captions ?? {};
  const f = font(c.font ?? 'Bebas Neue');
  const box = c.highlightBg ?? '#e11d48';
  const words = title.trim().split(/\s+/);
  const hl = highlight ? clean(highlight) : '';
  const wm = style?.watermark;
  return (
    <AbsoluteFill style={{backgroundColor: '#000'}}>
      {image ? <Img src={staticFile(image)} style={{width: '100%', height: '100%', objectFit: 'cover', transform: 'scale(1.08)'}} /> : null}
      <AbsoluteFill style={{background: 'linear-gradient(rgba(0,0,0,0.35), rgba(0,0,0,0.55) 50%, rgba(0,0,0,0.75))'}} />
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

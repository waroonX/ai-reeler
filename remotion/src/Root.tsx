import React from 'react';
import {Composition} from 'remotion';
import {Reel, ReelProps} from './Reel';
import {Test} from './Test';

const defaultProps: ReelProps = {title: 'demo', totalFrames: 90, audio: 'voice.wav', scenes: [], captions: []};

export const Root: React.FC = () => (
  <>
    <Composition
      id="Reel"
      component={Reel}
      durationInFrames={90}
      fps={30}
      width={1080}
      height={1920}
      defaultProps={defaultProps}
      calculateMetadata={({props}) => ({durationInFrames: props.totalFrames})}
    />
    <Composition id="Test" component={Test} durationInFrames={90} fps={30} width={1080} height={1920} />
  </>
);

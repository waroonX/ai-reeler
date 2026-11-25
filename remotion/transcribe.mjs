// Usage: node transcribe.mjs <input16k.wav> <captions.json>
import {transcribe, toCaptions} from '@remotion/install-whisper-cpp';
import fs from 'fs';
import path from 'path';

const [input, output] = process.argv.slice(2);
const whisperPath = path.resolve('..', 'models', 'whisper');
const out = await transcribe({
  inputPath: path.resolve(input),
  whisperPath,
  whisperCppVersion: '1.5.5',
  model: 'base.en',
  tokenLevelTimestamps: true,
});
const {captions} = toCaptions({whisperCppOutput: out});
fs.writeFileSync(path.resolve(output), JSON.stringify(captions));
console.log(`captions: ${captions.length}`);

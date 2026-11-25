import {installWhisperCpp, downloadWhisperModel, transcribe, toCaptions} from '@remotion/install-whisper-cpp';
import path from 'path';
const to = path.resolve('..', 'models', 'whisper');
await installWhisperCpp({to, version: '1.5.5'});
await downloadWhisperModel({model: 'base.en', folder: to});
const out = await transcribe({inputPath: path.resolve('..', 'output', 'test_voice16k.wav'), whisperPath: to, whisperCppVersion: '1.5.5', model: 'base.en', tokenLevelTimestamps: true});
console.log(JSON.stringify(toCaptions({whisperCppOutput: out}).captions.slice(0, 6)));

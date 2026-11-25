import {Config} from '@remotion/cli/config';
Config.setVideoImageFormat('jpeg');
// webpack's persistent cache cannot snapshot files on exFAT (E:), so skip it
Config.setCachingEnabled(false);

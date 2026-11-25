// Fonts a template may name. Loaded once at module load (needs internet on first render; cached after).
import {loadFont as anton} from '@remotion/google-fonts/Anton';
import {loadFont as bangers} from '@remotion/google-fonts/Bangers';
import {loadFont as bebas} from '@remotion/google-fonts/BebasNeue';
import {loadFont as inter} from '@remotion/google-fonts/Inter';
import {loadFont as montserrat} from '@remotion/google-fonts/Montserrat';
import {loadFont as oswald} from '@remotion/google-fonts/Oswald';
import {loadFont as poppins} from '@remotion/google-fonts/Poppins';

const opts = {subsets: ['latin' as const]};
export const FONTS: Record<string, string> = {
  Anton: anton('normal', {...opts, weights: ['400']}).fontFamily,
  Bangers: bangers('normal', {...opts, weights: ['400']}).fontFamily,
  'Bebas Neue': bebas('normal', {...opts, weights: ['400']}).fontFamily,
  Inter: inter('normal', {...opts, weights: ['800']}).fontFamily,
  Montserrat: montserrat('normal', {...opts, weights: ['800']}).fontFamily,
  Oswald: oswald('normal', {...opts, weights: ['700']}).fontFamily,
  Poppins: poppins('normal', {...opts, weights: ['800']}).fontFamily,
  Impact: 'Impact, Arial Black, sans-serif',
};

export const font = (name?: string) => FONTS[name ?? 'Impact'] ?? FONTS.Impact;
export const FONT_NAMES = Object.keys(FONTS);

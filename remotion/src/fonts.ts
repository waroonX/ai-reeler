// Fonts a template may name. Loaded once at module load (needs internet on first render; cached after).
import {loadFont as anton} from '@remotion/google-fonts/Anton';
import {loadFont as bangers} from '@remotion/google-fonts/Bangers';
import {loadFont as bebas} from '@remotion/google-fonts/BebasNeue';
import {loadFont as inter} from '@remotion/google-fonts/Inter';
import {loadFont as montserrat} from '@remotion/google-fonts/Montserrat';
import {loadFont as oswald} from '@remotion/google-fonts/Oswald';
import {loadFont as poppins} from '@remotion/google-fonts/Poppins';
import {loadFont as playfair} from '@remotion/google-fonts/PlayfairDisplay';
import {loadFont as cormorant} from '@remotion/google-fonts/CormorantGaramond';
import {loadFont as lora} from '@remotion/google-fonts/Lora';
import {loadFont as ebgaramond} from '@remotion/google-fonts/EBGaramond';

const opts = {subsets: ['latin' as const]};
export const FONTS: Record<string, string> = {
  Anton: anton('normal', {...opts, weights: ['400']}).fontFamily,
  Bangers: bangers('normal', {...opts, weights: ['400']}).fontFamily,
  'Bebas Neue': bebas('normal', {...opts, weights: ['400']}).fontFamily,
  Inter: inter('normal', {...opts, weights: ['800']}).fontFamily,
  Montserrat: montserrat('normal', {...opts, weights: ['800']}).fontFamily,
  Oswald: oswald('normal', {...opts, weights: ['700']}).fontFamily,
  Poppins: poppins('normal', {...opts, weights: ['800']}).fontFamily,
  // serif fonts for calm / quote styles
  'Playfair Display': playfair('normal', {...opts, weights: ['400']}).fontFamily,
  'Cormorant Garamond': cormorant('normal', {...opts, weights: ['500']}).fontFamily,
  Lora: lora('normal', {...opts, weights: ['400']}).fontFamily,
  'EB Garamond': ebgaramond('normal', {...opts, weights: ['400']}).fontFamily,
  Impact: 'Impact, Arial Black, sans-serif',
};

cormorant('italic', {...opts, weights: ['500']}); // italic for highlighted words in spotlight thumbnails

export const font = (name?: string) => FONTS[name ?? 'Impact'] ?? FONTS.Impact;
export const FONT_NAMES = Object.keys(FONTS);

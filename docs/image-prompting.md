# Image prompting playbook (reel backgrounds)

Goal: every background must be instantly recognisable as THE thing being said in that moment, and look good as a 9:16 still.

## What worked vs what did not
Worked ("How to deploy an AI model" reel): ONE everyday, recognisable physical object per scene, centered, flat bold vector, dark navy background: a cloud with a plug, a server rack, a phone with a chip, a conveyor with documents, a signpost.
Did not work ("Best ways to manage context" first version): abstract metaphors the viewer has to decode (U-curve, glowing bars/slabs, compass needle, spotlights, "funnel of cubes"), vague mood images, objects that only make sense with a caption.

## Rules
1. **Concrete noun test.** Before writing a prompt, name the ONE physical object or simple scene that a stranger would name in 1 second. If you need a sentence to explain the picture, pick a simpler object.
2. **One scene per sentence/idea**, 3-5 s each (10-13 scenes for ~40 s). The image changes when the idea changes.
3. **Literal first, metaphor only if it is a common icon** (padlock = security, magnifier = search, checklist = decisions, stack of papers = lots of text, signpost = choose, lightbulb = idea, gear = process, shield = safety, clock = time, scale = trade-off, trash can = remove, battery = cost/energy).
4. **Composition survives the crop.** Cloudflare schnell makes a square image that is centre-cropped to 9:16 (about 56% of the width survives). Put ONE subject in the centre; never put anything important at the left/right edges; ask for "vertical stack" layouts instead of left-to-right ones.
5. **No text of any kind** (letters, numbers, logos, UI text, labels, signs): the model garbles them. Say "no text, no numbers, no letters" and avoid words like sign, label, chart with numbers, screen showing code.
6. **No people unless needed.** Faces/hands come out wrong. If a person is essential use ChatGPT in the same chat (see CLAUDE.md), or use a robot/hand icon.
7. **Style block is added by the template** (`images.style`); do not repeat colour/style words in every prompt beyond "bold illustration" and "dark background, centered".
8. **Cloudflare safety filter** rejects some innocent prompts (seen on "sleeping server waking", "bright at the very top and bottom"). If a prompt returns an NSFW error, reword it plainly instead of retrying the same text.
9. **Keep the series coherent**: same level of detail, same palette family, same camera distance (close-up, centered) across the reel.
10. **Prompt shape:** `A bold illustration of <ONE concrete subject + its one key detail>, <one key action/state>, centered, dark background` (<= 35 words). One idea per prompt; no lists of items.

## Mapping ideas to images (examples)
| Idea being said | Good image | Weak image |
|---|---|---|
| "lots of text overwhelms" | robot buried under papers | glowing brain with puzzle pieces |
| "summarize" | tall stack of papers, arrow down to one small note card | squeeze machine |
| "search your documents" | magnifier over a bookshelf | abstract network |
| "keep key decisions" | checklist with check marks | glowing orb |
| "start fresh" | new empty notebook and pencil | broom and rubble |
| "pay per use" | cloud with a coin meter... prefer: cloud with a plug | abstract coins |
| "private, works offline" | phone with a padlock | shield with swirls |

## Review checklist (every image, against its own narration line)
- Would someone watching with sound on see the thing being said? (yes/no)
- One clear subject, centred, nothing cut off at the edges?
- No fake text/numbers, no distorted faces/hands, not washed out?
- Same look as the other scenes?
Anything "no" -> rewrite the prompt (new subject idea, not just a new seed) and regenerate that scene only:
`uv run python pipeline/regen_images.py <slug> 3 7` then `uv run python pipeline/review_images.py <slug>` and look at `output/<slug>/image_review.png`.
Max 2 attempts per scene (the free quotas are limited), then pick the best existing image and report what is still weak.

## House style (decided by Varun, 2026-12-03)
Match the approved "Ways of deploying an AI model" reel: FLAT 2D vector, simple solid colors
(warm yellow/orange accents), dark muted teal-navy background, minimal soft glow only on small
details, one literal subject. NOT neon: no heavy glowing outlines, no rainbow gradients, no
glossy 3D look. Never choose or change the visual style without asking.
Prompt suffix for ChatGPT: "vertical 9:16, flat 2D vector illustration, simple solid colors with
yellow and orange accents, dark muted teal-navy background, minimal glow, no text, no letters, no numbers".

## Template 2 (calm-quote) style (decided by Varun, 2026-12-18)
Template 1 stays flat vector. Template 2 emotional quotes use SEMI-REALISTIC ANIME (cinematic painted
backgrounds, soft volumetric light, expressive faces). ChatGPT images may be used to refine weak scenes.
Prompt recipe, one prompt per spoken line:
1. WHO: one recurring character described word for word in every scene (age, hair, clothes).
2. DOING: what the line literally says, as a visible action or object (no generic mood shots).
3. WHERE + LIGHT: place, time of day, light direction and colour.
4. CAMERA: shot size and angle (wide from behind, close-up of hands, over-the-shoulder...).
5. EMOTION: expression and body language that match the feeling of the line.
6. COMPOSITION: subject in the lower two thirds, calm empty space in the upper third for the text.
Template suffix (images.style): "semi-realistic anime illustration, cinematic painted background, soft volumetric
light, detailed expressive face, gentle film grain, muted teal and warm amber palette, 9:16 vertical composition,
no text, no watermark". Review every image against its own line and check the character looks the same in all scenes.

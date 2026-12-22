# The look (cartoon 3D, "never do X")

A drawn cartoon that is real 3D: black ink outlines, flat two-tone paint, hand-drawn textures, pastel rooms, a camera that never stands still, one or two round words on screen, a red cross for the wrong way and a green check for the right one. It is the look of the bru3D shorts (contact sheet of public videos, Dec 2026), built by `scripts/toon.py`; `examples/pillow` ("Never charge your phone under your pillow") shows all of it. Use this instead of `style.md` for warnings, tips and "wrong way / right way" stories, with an animal, a person or an object as the hero.

It needs no downloads, no add-ons and no HDRI, and it renders several times faster than the other two looks (flat paint, no raytracing).

## Picture
- **Ink**: one dark brown-black (`#241a1c`) line around every shape and along the edges of boxes, about 6 px wide at 1080×1920 in every shot, thinner behind the hero, thicker in front. `toon.fit_ink()` does it.
- **Paint**: each surface is one colour plus one hard-edged shadow tone. No gradients, no reflections, no photo textures.
- **Textures** are drawn: boards with broken grain lines, tiles with doodles, wallpaper stars, a blanket with moons. Quiet on walls and floors, bolder on one or two pieces of cloth.
- **Palette**: 5–6 colours per story. Pale walls and floor, one saturated hero, one saturated cloth under or near it. The hero never has the colour of the thing it sits on. Red and green belong to the verdicts, so keep them off big props. No hot pink or magenta: `qa.py` reads it as a missing texture.
- **Set**: a real place with 8–15 simple objects (bed, window, lamp, picture), a floor, a wall. Nothing on a blank background.

## Shots
- A hard cut every 2–5 s, 3 frames before the word that needs the new picture. One idea per shot, the hero fills a third to half of the frame.
- The camera looks down (15–25° on faces, up to 45° on rooms) and always drifts: 15–25 % closer, or a slow slide around the hero. The first shot starts wide, later ones are close.
- Change the angle at every cut: wide → close → cut open → face → the other place → wide.
- Five steps carry the story: the wrong way + red cross → why it is bad (look inside: a cut-open object, arrows, colour) → what it leads to, with the funniest face of the short → the right way + green check → calm. Ending on the camera of frame 1 makes the short loop.

## toon.py
```python
import s3d, toon
toon.new_toon(seconds=25, backdrop="#cbc6ef")    # instead of s3d.new_short()
```
Colours are `"#rrggbb"` and come out exactly like that. Rotations are in **degrees**. Metres, Z up, the camera looks along +Y, as in s3d. All s3d animation works on these objects: `drop_in`, `pop_in`, `slide_in`, `shake`, `hide_at`, `marker`, `when`…

| Function | What it does |
|---|---|
| `mat(name, color, dark=.72)` | flat paint; `dark` = brightness of the shadow side (0.7 fur, 0.85 white things) |
| `tex(name, image, tile, rot)` | paint with a drawn texture, `tile` = metres per repeat; boards run along X, `rot=90` turns them |
| `tiles()`, `planks()`, `pattern(name, color, mark, kind, n, size)` | ready textures; `kind`: dot, star, heart, moon, paw, leaf, plus, square, curl |
| `Canvas(name, color)` `.line() .dot() .poly() .motif() .image()` | draw your own; repeats without a seam. A label, a rug, a poster: `tile` = the width of the object, and the drawing sits centred on it |
| `flat(name, color)`, `pen()` | no shading: screens, lamps, fire / the ink colour itself |
| `color_to(mat, color, frame, dur)` | something heats up, goes green, goes off |
| `blob(name, parts, m)` | soft body: ellipsoids melted into one skin; `melt=False` = a bunch of balls (smoke, bushes) |
| `ell`, `tube(name, pts, radii, m)` | ball or egg / tapered tube: tails, ears, cables, legs, cups, lampshades, flames |
| `box`, `slab(..., radius)`, `cushion`, `plane` | furniture / plates with round corners (phones, table tops) / pillows / walls and floors |
| `outline(o, line)` | ink for any other mesh |
| `pivot(name, parts, at)` | ties parts together around a point: a cat to its feet, a head to its neck, a phone to its back (`s3d.group()` takes the middle of the parts, which sinks things into the table) |
| `stroke(name, on, pts, ...)` | line drawn on a surface: mouth, toes, folds; with `m=` and `width=` a painted stripe |
| `snap(on, p)` | nearest point of a surface and its normal, to put things on skin |
| `Eyes(head, spots, size)` `.set(frame, "open" / "shut" / "wide" / "glad")` `.blink(...)` | eyes that swap instantly, like in drawn cartoons |
| `breathe(o, start, end, amount, period)`, `sway(o, start, end, deg, period, axis)` | breathing / tail, ear, hanging lamp |
| `shot(name, start, end, path)` | one camera per shot, `path` = `[(camera, look at), ...]` or `[(frame, camera, look at), ...]`; shots follow each other as hard cuts |
| `bump(cam, frame, amp, dur)` | short shake on a bang |
| `show(o, SPAN, SPAN...)` | an object exists only in these shots, `SPAN = (first frame, last frame)`; its cut-open twin in the others |
| `badge("no" / "yes", frame, at)` | the red cross / the green check, with its sound |
| `callout(text, frame, at, arrow)` | 1–2 fat words pinned to the frame, `arrow` = where they point |
| `pin(o, frame, at, size)` | anything else pinned to the frame |
| `fit_ink()`, `check()` | last two lines of the scene: line width for every shot / problems for `render_mp4(qa=...)` |

Order matters: objects → `shot()`s → `badge()` and `callout()` (they hang on the camera of their shot) → `fit_ink()` → `QA = toon.check()`. `at` and `arrow` are places in the picture, 0–1 from the top left; keep them between x 0.03–0.97 and y 0.06–0.67 (captions start below), `check()` complains otherwise. EEVEE only: this paint is black in Cycles.

## A character in 50 lines
Copy `build_cat()` from `examples/pillow` and change proportions. The recipe:
1. Build around the origin, feet on z = 0, facing −Y. One `blob` for the body, one for the head, one per paw; ears and tail are `tube`s. Few big shapes: the head almost as wide as the body, short legs.
2. Light `blob` for the muzzle, `ell` for the nose, `stroke` for the mouth and toes, painted `stroke`s for stripes or spots.
3. `Eyes` on the head: big, low and wide apart = cute (`size` = a tenth of the head's width).
4. Two `pivot`s: the neck (skull, muzzle, ears, whiskers turn around it) and the root at the feet (moves, breathes). Then put the root into the scene.
5. Look at it from the cameras of your shots, not only from the front.

People: the same recipe with a `blob` for the head and torso and `tube`s for arms and legs. Keep them simple or show only the hands.

## Acting
- One feeling per shot, readable from the eyes alone: asleep (`shut`), curious (`open`), panic (`wide` + open mouth + a hop), happy (`glad`).
- Always alive: `breathe()` on every character, `sway()` on a tail or an ear, a blink every 2–3 s.
- Changes are fast: eyes swap on one frame, a hop takes 14 frames, a prop lands in 10–20. The camera is the slow part.
- Danger is shown by things, not wounds: smoke puffs, small flames, a sweat drop, a prop turning red.

## Captions
`assemble.py --style toon`: one or two lowercase words, 14 characters at most, white Fredoka Bold with an ink outline at 72 % of the height, popping in on the spoken word. "Never", "don't", "stop", "always", "instead" and the like are yellow; add the words of your story with `--hot "pillow,fire"`. No vignette. Letters Fredoka doesn't have (Cyrillic, Polish, Turkish…) are drawn in Montserrat, and `callout()` uses Blender's own font for them.

## Sound
A calm narrator, a cartoon sound on every action (stamp for the cross, chime for the check, pop for a callout: `badge()` and `callout()` bring their own cues), one animal voice at the peak, light plucked music. Same loudness as `style.md`.

## Preview checklist
1. Frame 1 shows the mistake with no words: who, what, where.
2. Every shot has ink of the same weight; no line is broken, doubled or as thick as a finger.
3. The hero stands out from what it sits on, also at thumbnail size.
4. Cross and check are clean and don't cover the hero's face; arrows touch what they name.
5. Drawn lines lie on the skin: nothing floats beside a cheek, nothing is half sunk.
6. Set pieces that exist in one shot don't show up in the next (`show()`).
7. The camera moves in every shot, and no two neighbouring shots have the same angle.

## What makes it look cheap
Grey smooth shading (a material that isn't from `toon.py`), a photo texture among drawn ones, a frozen camera, empty walls, ten colours at once, long captions, a thin line on the hero and a thick one on the background, text over a face.

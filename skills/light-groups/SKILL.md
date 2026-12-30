---
name: light-groups
description: Render a still 3D scene as one picture per group of lights, then add the pictures on a web page so each light can be dimmed, colored or switched live at ray-traced quality. Use for a scene with working light switches, breathing lamps, or a product picture with changeable light.
---

# Light groups

Light adds up. A picture with lamp A plus a picture with lamp B is the picture with both. So render the still scene once for each group of lights, and let the page add them. Each light can then change by itself, with ray-traced quality.

This works when the camera and the objects stand still. It does not work when the thing itself moves.

If the folder `../living-diorama` is not there, stop and say that this skill needs it: both come from the same place and must be installed next to each other. Copy its `starter` folder into the project first, and work in the copy: `cp -R ../living-diorama/starter ./my-diorama`. Run `./diorama doctor` there. It says what is missing.

## Do it

1. Agree on the groups in the person's words: "the window", "the street lamps", "the sun". Join lights that never change separately. Four to eight are enough, twelve is the limit for phones.
2. Start a scene with `./diorama new <name>`, or use an existing Blender file: "Your own Blender file" in `../living-diorama/references/building.md`. There, each collection of lamps is a group.
3. Run `./diorama look <name>`. Open `scenes/<name>/build/draft.png`. The command also prints how bright each group is. *Good:* no peak far above 5, and each group has a bright value above 0.002.
4. Run `./diorama try <name>`. Each group is now a picture in `site/<name>`.
5. Set the color and level of each group in `plates` in `site/<name>/scene.js`. For a switch, change the level over about half a second. A real lamp does not jump.
6. Run `./diorama see <name>` and open the pictures it names. To judge one group, set the others to `[0, 0, 0]` for a moment.
7. For final quality, run `./diorama render <name>`, then `./diorama status <name> --wait` until it says `Finished.`

*If it fails:* `scenes/<name>/build/last.log` has the whole report.

## For your own page

Each picture is stored with a curve and its own brightness. Undo both before adding, or the sum is wrong. Both are in `site/<name>/scene.json`:

`light = (pixel / 255) ^ gamma * plates[name]`, then `sum = sum + light * color`, then turn the sum into screen colors once, at the end.

Do this in a shader, in floating point. Putting images on top of each other with page styles adds the stored values and not the light, so bright areas burn out.

## Rules

- Render a lamp white if the page gives it its color. White times a color is exact. Orange times blue is mud.
- If the camera or one object moves, render all groups again. Mixed pictures look like ghosts.
- A little noise is added when the pictures are stored. Without it, dark areas show bands.
- Keep the pictures as raw light until the end. A look or a contrast curve in Blender breaks the sum.
- Lamps that are visible as small dots should be drawn live. See `pointer-focus`.

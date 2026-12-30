---
name: frame-by-hand
description: Let a person choose the camera of a Blender scene by hand in the browser, on a computer or a phone, and send back one line of numbers. Use when someone who does not use Blender should decide the view, the angle or the crop before a long render.
---

# Framing by hand

People know the right view when they see it. They cannot describe it. So give them a light 3D copy of the scene in the browser, let them move the camera, and take the numbers.

If the folder `../living-diorama` is not there, stop and say that this skill needs it: both come from the same place and must be installed next to each other. Copy its `starter` folder into the project first, and work in the copy: `cp -R ../living-diorama/starter ./my-diorama`. Run `./diorama doctor` there. It says what is missing.

## Do it

1. The scene is built with the kit, or it is an existing Blender file: "Your own Blender file" in `../living-diorama/references/building.md`.
2. If something passes through the scene, run `./diorama visitor <name>` once.
3. Run `./diorama model <name>`, each time the scene changed. *Good:* the last line names the framing page.
4. Run `./diorama serve` in the background and give the person that address with `/frame.html?scene=<name>`. For a phone, add `--phone`, after you say that everyone on the same Wi-Fi can open it.
5. Tell them only this: drag to move, choose Turn to look from another side, scroll or pinch to go nearer, press "Copy coordinates", send me the line.
6. Put the numbers in the camera of the scene:

   `camera a, b, c | looks at d, e, f | lens g | movement h` becomes `"at": (a, b, c), "to": (d, e, f), "hfov": g, "movement": h`.

7. Run `./diorama look <name> --fast`, open `scenes/<name>/build/draft.png`, and fix what the new view uncovered: ends of the ground, things in the air. Then show it.

*If it fails:* `scenes/<name>/build/last.log` has the whole report. If the page is slow, set `studio.detail` as the building guide says.

## Rules

- Do not improve their view in silence. If something in it will not work, show them why.
- The lens number is the width of the view in degrees. Small numbers feel far away and flat, large numbers feel close and wide.
- The movement number is how far the finished page leans. Set it before the final render, because the pictures are made wider for it.
- The rough model has fewer leaves and softer edges. Tell them before they ask.
- The page remembers their view in that browser until the camera of the scene changes.

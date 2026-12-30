---
name: pointer-focus
description: Make the focus of a web scene follow the pointer or finger, with real-looking blur by distance, small lights that open into clean discs, and a slight lean of the view. Use for depth of field, bokeh, rack focus or parallax on a picture with a distance map.
---

# Focus that follows the pointer

The page knows how far away each point of the picture is. The place under the pointer sets the focus distance. The farther something is from that distance, the softer it gets.

If the folder `../living-diorama` is not there, stop and say that this skill needs it: both come from the same place and must be installed next to each other. Copy its `starter` folder into the project first, and work in the copy: `cp -R ../living-diorama/starter ./my-diorama`. Run `./diorama doctor` there. It says what is missing.

## Do it

1. See it work first: run `./diorama serve` in the background and open the address it prints.
2. Get a picture and a distance map from the same camera. `./diorama try <name>` makes both. For an existing Blender file, see "Your own Blender file" in `../living-diorama/references/building.md`.
3. If the person has only a photo, say that this kit does not make a distance map from a photo.
4. Agree on the feeling: how soft the rest becomes, and how slowly the focus travels. Two seconds is calm. Half a second is a tool.
5. Set the numbers in `look` in `site/<name>/scene.js`, for example `look: { lens: { strength: 0.05 }, focus: { pull: 1.2 } }`. `lens.strength` is how fast things get soft, `lens.limit` the largest disc, `focus.pull` the travel time in seconds. The usual values are in `site/code/treatment.js`.
6. Run `./diorama see <name>`. It takes one picture for each resting place of the focus. Open them. *Good:* one place is sharp in each, no hard outlines around soft things, small lights are round.

*If it fails:* a warning about a resting place gives a better place. If everything is soft, the resting place hangs in the air.

## Which part does what

All in `site/code`:

- `gaze.js` turns the pointer into a focus distance, moves there softly, and wanders when nobody points.
- `shaders.js` has the blur: shrink the picture, find how far soft things reach, gather the near and the far layer apart, fill small holes, and lay it over the sharp picture.
- `bulbs.js`, and the bulb part of `shaders.js`, draws each small light as a disc.
- `engine.js` connects them.

To use the blur on a live 3D scene, give the shrink step a texture with the color, and in the fourth channel one divided by the distance. It is built that way, but only the picture version has been run.

## Rules

- Work with one divided by the distance. Lenses blur that way, and near things get enough precision.
- Store the distance map without loss and never smooth it. A smoothed edge is a distance where nothing is.
- Do not blur small lights. A blurred dot becomes a gray smear. Draw it as a disc whose size grows with the blur and whose brightness falls.
- When something covers a light, dim it in step with the part that is covered. A light that switches off at once looks like a fault.
- For the lean, near things must slide more than far things. That shows places that were hidden, so a second picture set is needed for them. The kit renders it.
- With "reduce motion" on, keep the focus under the pointer and stop the wandering and the lean.
- When the focus is still, draw less often. Phones get warm.

---
name: sound-by-distance
description: Mix ambient sound on a web page by what the viewer looks at, so looking far sounds wide and looking near sounds small and close, without a loop that can be heard. Use for ambient scenes, interactive pictures, or any page with background sound that follows focus or scroll.
---

# Sound that follows the focus

Every scene has two sizes: the real place, and the small thing in front of you. Record or make both, and let the focus move the mix between them.

If the folder `../living-diorama` is not there, stop and say that this skill needs it: both come from the same place and must be installed next to each other. Copy its `starter` folder into the project first, and work in the copy: `cp -R ../living-diorama/starter ./my-diorama`. Run `./diorama doctor` there. It says what is missing.

## Do it

1. Ask the person what the place sounds like far away, and what the main thing sounds like in the hand. Write down the two answers.
2. Set `sound` in `site/<name>/scene.js`. In `site/code`, `sound.js` mixes, and `voices.js` makes simple sounds when there are no recordings. It needs no library. `../living-diorama/references/page.md` explains the settings.
3. On another page, call `createSound(folder, plan, homes)`, start it from a click, and call `update` often with `focus` (0 far, 1 near), `focusX` (left to right, -1 to 1), `visitorX` and `presence` (0 to 1, how much the passing thing is there). Any number can be the focus, for example the scroll position.
4. Run `./diorama serve` and open the page. *Good:* the sound button starts it, and no message about sound appears. *If it fails:* the message under the picture says so. Check the file names in `sound`.
5. Ask the person to listen with headphones and on a phone, with the focus far and near. You cannot hear it. Say so.

## Rules

- Off until someone asks. Browsers block it otherwise, and people dislike it.
- Never loop one file. Play long overlapping pieces from random places in it, each at a slightly different speed.
- Far means less treble in the thing itself, more echo, and wider air. Near means dry, brighter and a little to one side.
- Changes take two to three seconds. A sudden change sounds like a fault.
- What passes by should grow out of nothing and dissolve.
- Sound is slower than light. Delay a distant event by about three seconds for each kilometer.
- Deep sound disappears on phones and laptops. Put some of it above 200 Hz.
- Pause everything when the sound is turned off, and fade the visitor when the page is hidden.
- Use only recordings that the person made or may publish. Write down where each one came from.

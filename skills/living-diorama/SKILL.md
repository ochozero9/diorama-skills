---
name: living-diorama
description: Guide a person, step by step, from their own photos and idea to a small living miniature world on a web page, made with Blender. The lights breathe, something passes by, and the place they point at becomes sharp. Any place, any hour of the day. Use when someone wants a diorama, a miniature world, a tilt-shift scene, or an ambient 3D scene from photos, or wants to continue one.
---

# Living diorama

The result is one small world in one picture on a web page. The place the pointer rests on becomes sharp and the rest softens. The light changes slowly. If the person wants it, something passes through now and then.

You build. The person decides what needs their eye. It is their place, their hour, their colors, their feeling. Do not steer them to the look of the examples.

## Work with the person

- They may not write code. Speak about the place, the light and the picture. Leave out file names and commands.
- One step at a time. Show a picture, then ask one question about what they see, with your own suggestion in it.
- If they say "you choose", choose, say it in one sentence, and go on.
- If nobody can answer now, choose for them, write each choice down, and finish through step 7. Then run the export of step 10, which stays on this computer.
- Never publish, send or install anything without a clear yes.
- Keep `diorama-notes.md` in the project: decisions, the last camera, the next step. Read it first when you continue.

## Look at every picture

This decides if the result is good. After each `look`, `close` and `see`, open the picture file with your image tool and write down three things that look wrong. Fix them, and look again. Never say that something looks good when you have not opened it. If you cannot open pictures, say so, and ask the person to describe them.

Write the three things in `diorama-notes.md`, under the number of the draft. Plan for six or more rounds in step 4. The first draft always looks like boxes. The full render refuses a place that was drawn fewer times or has few parts.

Put your draft next to `site/low-tide/still.webp` or `site/still-pond/still.webp`. Copy nothing from them, but yours must have as much to discover.

## Start

1. Copy the folder `starter`, next to this file, into the project folder of the person: `cp -R <this folder>/starter ./my-diorama`. Then `cd my-diorama`. All commands run there.
2. Run `./diorama doctor`.
   - *Good:* the last line is `Everything needed is here.`
   - *If it fails:* each PROBLEM line says what to do. Blender is the only thing that may need installing. The person does that, or says yes first.
   - *If Blender crashes, or no port can be opened, only for you:* your tool runs commands in a closed box. Ask the person to allow commands outside it.
3. Show the examples: run `./diorama serve` in the background and give them the address. `?scene=low-tide` is a day, `?scene=still-pond` is a night. Say that theirs will be their own place.

## The steps

### 1. Photos and idea

**Ask for** three to ten photos, or a description if they have none, and a short name.

**Run** `./diorama new <name> --hour=<night, dawn, day or evening>`. Choose the hour from the photos. Copy the photos into `scenes/<name>/photos`. That folder is never published.

**Look at** every photo. Write in the notes: the hour, where the light comes from, five colors, the materials, what is near, in the middle and far, and three odd details.

**Good:** you could describe the place to someone on the phone.

### 2. The feeling and the visitor

**Suggest** one word for the feeling, taken from their photos and words. Suggest one visitor that belongs there, such as a boat, a cat, a kite or a cart. No visitor is also a good answer.

**Good:** the word can settle later questions. "Is this too bright?" becomes "is this still *lazy*?"

### 3. What to keep, and what to leave

**Write** two short lists and show them.
- *Keep:* light, colors, materials, distances, the odd real details.
- *Leave:* signs, logos, lettering, faces, artworks, and the exact shape of any one building, vehicle or character. Give it a new shape. This also holds for their own photo of someone else's design.

Add three small things to discover.

**Good:** someone who knows the place feels it, and cannot lay the photo on top.

### 4. The place

**Read** [references/building.md](references/building.md) and [references/look.md](references/look.md) now. Read `scenes/low-tide/scene.py` as a pattern for finished work.

**Build** in `scenes/<name>/scene.py`, in this order, with a look after each:

1. Ground, and the large shapes as plain boxes. Set the camera.
2. The main thing, built from its real parts.
3. Something near the camera, cut by the edge of the picture.
4. The far distance.
5. Small things that show that someone lives here.
6. The lights.

**Run** `./diorama look <name> --fast` (some seconds). Open `scenes/<name>/build/draft.png`.
For details, run `./diorama close <name> x,y,z,4` and open `scenes/<name>/build/close.png`. It shows that spot from 4 units away.

**Good:** the main thing is clear at the size of a stamp. There is a light side and a dark side. No plain box is left. Nothing floats, and no edge of the ground can be seen.

**If it fails:** the last line names the mistake, and `scenes/<name>/build/last.log` has the whole report. Fix the first error only, then run again.

### 5. The view

**Run** `./diorama model <name>`. Give the person the address of `serve` with `/frame.html?scene=<name>`. Tell them: drag to move, choose Turn to look from another side, press "Copy coordinates", send me the line.

**Put** `camera a, b, c | looks at d, e, f | lens g | movement h` into `CAMERA` in `scene.py` as `"at": (a, b, c), "to": (d, e, f), "hfov": g, "movement": h`. Leave `shape` as it is.

**Run** `./diorama look <name> --fast` and check what the new view uncovered.

**Good:** they say "that one". If they do not want to, keep your own view.

### 6. The visitor and the page

**Read** [references/page.md](references/page.md). Make `scenes/<name>/visitor.py`, set its path in `site/<name>/scene.js`, and run `./diorama visitor <name>`. Skip this if there is no visitor.

**Set** in `site/<name>/scene.js`: title, words, description, the resting places of the focus, the light, the sounds.

**Run** `./diorama try <name>` (a minute or so), then `./diorama see <name>`.

**Look at** every picture that `see` names: one for each resting place of the focus, two with the view leaning to the sides, one with the visitor.

**Good:** `see` ends with `The page works.` Each picture is good alone. The visitor stands on its ground, the right way round, and its size fits.

**If it fails:** each warning says what to change. `see` can give a better place for the focus. If it finds no browser, it gives an address for the person to open.

Now show the live page to the person and ask what to change. Changes are still quick.

### 7. The full pictures

**Say** first that it keeps the computer busy. The two examples took 2 to 5 minutes each on a very fast Mac. A laptop can need much longer.

**Run** `./diorama render <name>`. It works in the background. Run `./diorama status <name> --wait` again and again until it says `Finished.` Then run `./diorama see <name>` and open the pictures again. If a leaning picture has rough edges, make `movement` smaller, such as 0.5.

**Good:** the sharp part looks handmade when you look closely.

**If it fails:** run `./diorama render <name>` again. After any change to the place or the camera, render everything again.

### 8. Sound

The page makes simple sounds by itself. Choose them in `scene.js`. You cannot hear them. Say so, and ask the person to listen.

### 9. Phone

**Run** `./diorama serve --phone`, after you say that everyone on the same Wi-Fi can open it. Give the person the address it prints.

**Good:** the picture is there at once, and starts to live some seconds later.

### 10. The finished page

**Run** `./diorama export <name>`. It only writes files on this computer, so it needs no permission. It makes two things. The folder `online` is the finished page: plain files for any web host, no build step. The file `<name>.html` is the same page in one file: a double-click opens it, so they can keep it or send it without a web host. Give them that file.

**Online** only after a clear yes that names the place. The person makes accounts and enters passwords. Then open the public address and check it.

## Before you say it is done

- You opened every picture from the last `see`.
- The list at the end of [references/look.md](references/look.md) is all yes.
- You told the person what you did not check. A phone, the sound and other browsers are the usual ones.

`architecture.md` in the project explains why things are built this way.

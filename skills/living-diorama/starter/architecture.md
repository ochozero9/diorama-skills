# How this works

You will not find comments in the code. This file says why things are the way they are. Read it before you change the kit or the page.

## Three parts

1. **Blender makes the place.** It renders the same view several times. Each time, only one group of lights is on.
2. **The page mixes the light.** Light adds up, so the page can sum those renders and give every group its own strength and tint. You get real bounced light, and you can still dim one lamp. The phone does almost no work for it.
3. **A depth picture knows how far each point is.** The blur uses it, and so do live parts that pass behind a post or a tree.

### Leaning

When the pointer moves, the view leans a little. To draw a leaning view, the page follows a ray for every point and stops where the ray meets the depth picture.

A lean shows things that a near object covered before. For this the kit renders a "behind" set, at half size. In that set the front surface of the world is see-through, so the camera records what comes next. Two kinds of holes remain:

- Nothing at all is behind a surface. This is normal for the ground. If sky shows while you look down, this is the cause.
- The next surface is closer than 0.8, for example the wall behind an open door. The set skips it.

In both cases the page borrows the background next to the edge. Take the color and the depth from one and the same point there. A difference of a few pixels gives near things a thin bright outline.

The renders are a bit wider than the window. That margin is what the lean uses up.

### Time of day

A scene picks its hour. The colors of that hour are in `site/code/hours.json`, which the drafts read too. The lamps and the sun of that hour are in `kit/hours.py`. A scene may bring its own lamps and keep the colors.

### Live parts

A boat or a van is drawn while the page runs, so it has no rendered light. The kit notes the four strongest lamps, and the page shines them on the live part. It works in the other direction too: one render holds only the paint of the place, so a lantern that floats past can light a wall in the right color.

Bulbs are live too. A lens turns a tiny bright bulb into a crisp round disc. If you blur a finished picture you only get a smudge. So the kit saves where each bulb is, and the page draws the discs.

## Where things are

| Folder | What it holds |
|---|---|
| `kit` | The Blender side, and the small tools that `./diorama` calls |
| `scenes/<name>` | One place: `scene.py` for the world, `visitor.py` for the live parts, plus your `photos` and the `build` folder, which are never uploaded |
| `site` | The page. Plain files, no install, any host. Nothing outside this folder is served, so your photos stay private |
| `site/code` | What all scenes share |
| `site/<name>` | The packed files of one scene |
| `online` | The result of `./diorama export`. It is replaced on every export, so keep nothing there |

## What breaks easily

### After you change the scene

- Did you move an object or the camera? Render every light group again. Old and new renders do not line up, and you see double shapes. Packing refuses a render that is older than the last such change. `--only` is for changes to light alone.
- More lean needs more margin around the renders. That is why the amount of lean is saved together with the camera.
- Browsers keep old pictures. Every packed picture has a stamp in its address, so an update is always loaded whole.
- The behind set needs the depth of the first set. Render the first set first.

### The packed pictures

- Depth is saved as 1 / distance and split over two color channels, which gives 10 bits. Any lossy format, any smoothing and any normal resize destroys it.
- Dark tones get most of the available steps, and some grain. An evening sky without grain turns into stripes.
- Render a lamp in white when the page will tint it.
- Phones allow 16 pictures in one drawing step. Depth uses two, the behind set uses one because it is stacked into a single file, and paint uses one. So a scene can have 12 light groups.
- In the behind set, a ray that starts inside a solid thing passes through all of it. A leaf has two visible sides and needs other treatment. Mark it with `look.foliage`.

### Building

- Somebody will move the camera by hand and look past your edges. Let every border run down below the ground, and let nothing hang in the air.
- Grain and wear are tied to where a thing stands. Move the thing and its pattern changes.
- Live parts keep their shadow in their corner points. Add some cuts to a wide plain side, or the dark of its rim spreads over all of it.
- The rough model for framing has its light painted on, without shine. Shine belongs to one viewpoint only and looked like stains on the water.

### Drawing

- The ray that finds the depth takes 56 steps at most. We tried fewer: thin ropes and posts got pale twins. After a change, put the pointer in all four corners and look at thin things.
- The live camera and the render camera agree on width. Do not compare their heights.
- The camera decides the shape of the picture. Full screen is the only place that crops.
- A light group's name turns into a file name and a shader name. The kit reduces it to small letters and digits.
- `see` suggests resting places for the focus. It finds the distance by following the line of sight through the depth picture.
- When something passes in front of a bulb, dim the bulb bit by bit, in step with how much is covered. On or off looks like a fault.
- Blur has a near layer and a far layer. With one layer, a soft post in front has a hard rim. The near layer uses the biggest disc close by, so that softness can spill over a sharp neighbor.
- A bigger disc spreads the same light thinner. Skip this and blurred areas glow.
- One light smoothing pass comes last. It removes the gaps between samples, which show as double window bars.
- With no pointer, the view wanders very slowly. `gaze.js` has a threshold for "moving". Keep it higher than this wander, or a quiet page never rests.
- A quiet page draws 30 pictures a second. Below 25 it makes the picture smaller, and later it tries the larger size again, two times and no more. It judges this only when people can see the window, because browsers slow hidden ones.
- A resized canvas is empty. Draw at once, or it blinks.
- The last focus stop in the scene file is also the farthest the focus can go. Pointing at open sky would otherwise blur the whole place.

### Phones

- The first thing on screen is a still picture. The live one appears on top. `see` makes the still, and `export` will not run without it.
- There is a second set of pictures in `small`, half as wide and half as high. The full set can fill a phone's memory.
- Pictures are unpacked in a line, one by one. All together is the moment that needs the most memory.
- A phone can take the graphics memory away. The still picture then shows. When the memory returns and somebody is looking, the page loads again with the small set. It does this two times. The third time it stays with the still, because a weak phone would never stop loading.

### Full screen

- Where a browser says no to full screen, the scene covers the page and all else is equal.
- With the buttons hidden, the first tap brings them back and does nothing more. Nobody should close the scene with a button they cannot see.
- Hold a phone upright and the scene is shown on its side. `gaze.js` has to turn the finger's position in the same way.

### Sound

- All sound is made by the page. There is nothing to license. You can name your own files in the scene.
- Build the echo at the sound card's own rate. It is the one part where a browser accepts nothing else.
- Sound is planned 90 seconds ahead. A hidden page wakes up too seldom for less.

### The commands

- `serve` joins a server that already runs, or takes a free port. It leaves other programs alone. The first port it tries is 5410, and `PORT` changes that. It tells the browser to keep nothing, so you always see the newest render.
- `doctor` renders one tiny picture. Some computers can start Blender and still not render.
- `render` works in the background and answers at once. Many agents end a command that takes minutes. If the graphics card gives up, it tries again, three times in all, and only for what is missing.
- `see` uses a browser without a window. The page itself hands its pictures to the server on this computer. No extra package is needed, and the server accepts pictures from this computer only, while `see`, `film` or `serve` runs.
- `film` uses the same hidden browser. It draws one picture for each moment, so a slow computer gives the same smooth video as a fast one. The sound is also made without playing it. It starts 8 seconds early and that part is cut off, because the sounds need time to swell. Blender joins pictures and sound, so nobody has to install a video program.
- The video begins and ends soft, and the visitor is in the middle of it. If the graphics memory is lost while it draws, the command stops, because all later pictures would be black.
- A new scene is last in the list until it is packed. An empty scene would open with an error. After that, the scene you packed last opens first.
- Settings: `BLENDER` for the place of Blender, `DIORAMA_BROWSER` for the browser that `see` uses, `DIORAMA_DEVICE=CPU` to render without a graphics card.

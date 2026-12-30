# Building the place

`scenes/<name>/scene.py` holds the place. Keep its form: paints in `M`, small `build_` steps, then the light, the camera and `studio.finish()`. Replace the box in the template. `scenes/low-tide/scene.py` and `scenes/still-pond/scene.py` are finished examples to learn from, not to copy.

One unit is about one meter. X goes right, Y goes away from the camera, Z goes up. The main thing stands near (0, 0, 0). The camera is about 20 units away at a negative Y. `turn` is in radians.

## Parts

`g = Geo()` collects shapes. `g.obj("name", [M["wood"], M["roof"]], bevel=0.01)` makes the object. `mat` is the number of the paint in that list. Give each object its own name.

| Need | Use |
|---|---|
| Box: center, full size, paint, turn, tilt | `g.box((x, y, z), (wide, deep, tall), mat, turn, tilt)` |
| Pipe, post, branch | `g.tube([p1, p2, ...], radius, sides, mat)` |
| Ball | `g.ball(center, radius, mat, 16, (1, 1, 0.8))` |
| Any shape | `g.add(corners, faces, mat)` |
| Pot, lamp, tower: anything round | `parts.lathe(g, at, [(radius, height), ...], mat)` |
| A stone | `parts.stone(g, at, size, rng, mat)` |
| Hanging rope or wire | `parts.rope(g, start, end, sag, radius, mat)` |
| A turned building | `spot = parts.Spot(x, y, z, turn)`, then `spot.box(g, ...)` in its own space, `spot(x, y, z)` for a place |
| Wall of boards | `parts.plank_wall(g, spot, (x1, y1), (x2, y2), bottom, top, rng, mat)` |
| Roof of shingles | `parts.shingle_roof(g, spot, wide, deep, eave, peak, rng, mat)` |
| Window with bars and lit glass | `parts.window(g, lit, spot, center, wide, tall, frame, glass, across, down)`. `lit` is a second `Geo` for the glass |
| Door of boards, with frame and knob | `parts.door(g, spot, (x, y, floor), wide, tall, frame, panel, metal)`. `y` is the `y` of the wall, here and for the window |
| Steps down to the front | `parts.steps(g, spot, (x, y, ground), wide, high, count, mat)` |
| Stacked wood, cut ends to the front | `parts.logs(g, spot, (x, y, ground), wide, rows, rng, bark, cut)` |
| Something that leans on a wall: ski, board, ladder side, broom | `parts.leaning(g, spot, (x, y, ground), tall, back, wide, thick, mat)`. `back` is how far the top goes toward the wall |
| Fence | `parts.fence(g, [p1, p2, ...], height, rng, mat)` |
| Ground, hills, water, cloth | `grid_mesh("name", xs, ys, heights, M["ground"])` with `fbm(x, y, seed, size, layers)`, soft noise from 0 to 1 |

Plants: `plants.tuft`, `plants.reed_clump`, `plants.flower` and `plants.sprig` make one plant as a `Geo`. Turn 3 or 4 of them into a `.mesh(name, [paints])` and spread them with `plants.scatter(name, meshes, [(plants.standing(at, rng, size), number), ...])`. `plants.tree` and `plants.conifer` place a whole tree.

`import parts` at the top if you use it. Nothing here fits? Look at the real thing, name its parts, and build those.

## A small building, as a pattern

This is about 600 parts. Change its size, colors and what stands around it, or it will be everyone's hut. The front looks at the camera, which is the side of negative Y.

```python
def build_house(rng):
    spot, g, lit = parts.Spot(0, 0, 0.4, 0.3), Geo(), Geo()
    paints = [M["wall"], M["trim"], M["roof"], M["metal"], M["door"], M["stone"]]
    gable = lambda t: 2.3 + 1.3 * (1 - abs(2 * t - 1))
    spot.box(g, (0, 0, -0.35), (3.9, 2.9, 0.7), 5)
    for y in (-1.5, 1.5):
        parts.plank_wall(g, spot, (-2, y), (2, y), 0, 2.3, rng, 0)
    for x in (-2, 2):
        parts.plank_wall(g, spot, (x, -1.5), (x, 1.5), 0, gable, rng, 0)
        for y in (-1.5, 1.5):
            spot.box(g, (x, y, 1.15), (0.14, 0.14, 2.3), 1)
    parts.shingle_roof(g, spot, 4.7, 3.8, 2.2, 3.7, rng, 2)
    parts.door(g, spot, (-0.9, -1.5, 0), 0.85, 1.9, 1, 4, 3)
    parts.window(g, lit, spot, (0.85, -1.5, 1.25), 1.2, 0.95, 1)
    parts.steps(g, spot, (-0.9, -1.6, -0.4), 1.1, 0.4, 2, 1)
    parts.logs(g, spot, (1.2, -1.95, -0.4), 1.3, 5, rng, 0, 1)
    parts.leaning(g, spot, (-1.75, -1.95, -0.4), 1.9, 0.38, 0.12, 0.03, 4)
    g.obj("house", paints, bevel=0.008)
    lit.obj("house glass", [M["glass"]])
```

Give the glass a warm color and a low strength, such as `look.glow("glass", "window", (1, 0.55, 0.2), 1.1)`. A white window looks like a hole in the picture.

## Paints

- `look.surface(name, color, rough, noise, scale, bump=, metal=)`: paint, wood, cloth, metal, sand. `noise` 0.2 to 0.5 makes it uneven.
- `look.covered_rock(name, cover)`: rock with moss, snow or dust on top.
- `look.water(name, color, rough, ripple, scale)`, `look.lace(name, color)` for foam and torn cloth.
- `look.foliage(name, [three colors], translucency=)`: every leaf and blade needs this.
- `look.glow(name, group, color, strength, uneven=)`: lit glass and lamps.

Paint in one color looks like plastic. Give every large surface some `noise`, and put snow, moss, dust or rust where it would gather.

Colors are light values from 0 to 1, not screen values. A mid gray is 0.2, not 0.5. White paint is about 0.8.

## Light

`studio.light("day", "left")` sets sun, sky and fill for that hour, with the sun on that side. The hour also sets the look of the page. For your own light, set `studio.hour` and use:

- `studio.sun(group, toward, color, strength, wide)`: `toward` points to the sun.
- `studio.sky(group, color, strength, top=, clouds=)`.
- `studio.point(group, at, color, watts, size)` and `studio.area(group, at, to, size, color, watts)`.
- `studio.bulb(at, color, group, light=, size=)`: a small visible light, such as a firefly or a street lamp far away. The page draws it as a clean disc when it is soft.

Each group becomes its own picture, so the page can change it alone. The names must also be in `plates` in `scene.js`. Four to eight are enough, twelve is the limit. Lights that change color on the page are white here, with their usual color in `studio.tint`.

`look` without `--fast` shows each group alone in numbers. A peak far above 5 becomes a white hole. A bright value under 0.002 will hardly show.

## The camera

`CAMERA` has `at`, `to`, `hfov` (width of the view in degrees), `movement` (how far the page leans) and `shape` (width divided by height: 1.5 is wide, 1 is square, 0.8 is tall). A small `hfov`, from 25 to 40, looks like a model.

## Things that go wrong

- *Something hangs or leans on nothing:* look from near. A cabin needs an arm up to its cable, a shelf needs brackets.
- *An edge of the ground shows:* make it larger, or let the border drop.
- *Something stands in the air or in the ground:* ask the height function for that place, as `ground_at` in the template does.
- *A surface is black or missing:* its faces point inward. Turn the order of the corners around.
- *The framing page is slow:* set `studio.detail = {"object": 5000}`, the most triangles for that object there.
- *Everything changed after a small edit:* random numbers come in order. Add new steps at the end.
- *It takes long:* spread copies with `scatter`, and do not build each plant.

## Your own Blender file

If the world exists as a Blender file, `scene.py` is only this:

```python
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "kit"))

from studio import Studio

studio = Studio(HERE)
studio.open(HERE / "world.blend")
studio.hour = "day"
studio.camera(**studio.camera_in_file(distance=20))
studio.finish()
```

- Each collection that holds lights is a group, with the name of the collection.
- Lights in a collection whose name starts with "bulb" are also drawn live as discs.
- Glowing materials form the group `glow`, and the sky forms the group `sky`.
- `distance` is how far the camera is from the thing that should stay still when the view leans.
- After framing, replace the camera line with `studio.camera(at=..., to=..., hfov=..., movement=..., shape=...)`.
- Z is up, and one unit is about one meter. The file is read and never changed.

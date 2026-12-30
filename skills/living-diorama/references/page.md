# The live page

`site/<name>/scene.js` tells the page about one scene. Places are the same numbers as in `scene.py`.

| Name | What it is |
|---|---|
| `title`, `words`, `date`, `alt` | The text under the picture, and a description for people who cannot see it. Empty text is fine, but not for `alt` |
| `stops` | Places where the focus rests by itself: the main thing first, then something near, then something far. Put them on the surface of a thing, not in the air |
| `keep` | The side to protect when full screen crops: 0 for left, 1 for right |
| `plates(time)` | Color and brightness of each light group. Each group from `scene.py` needs a line |
| `visitor` | What passes by, or `null` |
| `turning` | Live parts that turn in one place: `{ part, at, turn, lap }`. `lap` is seconds for one turn. Or `[]` |
| `bulbs` | For each group of small lights: `level`, `pace` and `depth` of its breathing. Or `{}` |
| `homes`, `sound` | Where sounds come from, and what they are. No sound: `sound: null` |
| `look` | Changes to the look of the hour. Usually `{}` |

`breathe(color, time, period, phase, depth)` lets a light swell. Give each group its own period, from 5 to 40 seconds. `between(colors, time, dwell)` changes color slowly.

`look` can hold `print: { exposure, contrast, color, haze, glow }`, `lens: { strength }` (how fast things get soft), `focus: { pull }` (seconds to travel) and `page: { paper, ink, quiet, beyond }` (page colors). The usual values are in `site/code/hours.json` and `site/code/treatment.js`. Change one at a time.

`?scene=<name>` opens a certain scene. `&t=30` starts at second 30, and `&hold` stops the time there.

## The visitor

`scenes/<name>/visitor.py` builds the parts. This is a whole one:

```python
from geo import Geo

COLORS = {"wood": (0.4, 0.2, 0.1), "lamp": (1.0, 0.8, 0.5)}
GLOW = {"lamp": 1.0}
GLOSS = {"wood": 0.3}


def cart(c):
    g = Geo()
    g.box((0, 0, 0.5), (1.6, 0.8, 0.5), c["wood"])
    g.ball((0.9, 0, 0.6), 0.08, c["lamp"])
    return g


PARTS = {"cart": cart}
GROUND = {"cart": 0.0}
BEVEL = {"cart": 0.01}
```

The front points to +X. Z = 0 is the ground or the water. `GROUND` is the height of the ground under a part, for its shadow. In `scene.js`:

```js
visitor: {
  path: [[-24, -3, 0], [0, -3, 0], [24, -3, 0]],
  first: 12, rest: 45, speed: 1, length: 1.8, tall: 1, wide: 0.5,
  parts: [{ part: "cart", back: 0.9, reach: 0.5, body: true }],
},
```

- `path` starts and ends outside the picture, and follows the ground.
- `first`, `rest` and `speed`: when it first comes, the pause after it, and units per second.
- `length`, `tall` and `wide`: its size, for shadow and light.
- In `parts`, `back` is the distance behind the front, `reach` lets long things follow a curve, `lift` raises a part, `side` moves it sideways, `rock` sways it like a boat, and `roll` is the radius of a wheel. `body: true` lets the focus follow it. A wheel is built around its own center.
- `lamp`: `{ back, height, color, spill, beam }`. `beam: true` points forward, `false` shines around. Leave it out by day.

`scenes/low-tide/visitor.py` has a van with wheels, `scenes/still-pond/visitor.py` a boat with a lamp.

## Sound

- `air` and `deep` are always there, and `glow` is a soft chord. `far` and `near` are the visitor, heard as the real thing far away and as a model on a table. Focus far or near to hear more of one or the other.
- The page makes `wind`, `surf`, `hum`, `chord`, `wash`, `paddle` and `wheels`. Any other word is a file in `site/<name>/sound`. Such a file should last 30 seconds or more, and does not need to loop.
- `details` are rare small sounds with a home from `homes`: `drop`, `knock`, `rustle`, `bird`, `gull`, `cricket`.
- `gap` is the shortest, usual and longest pause between them in seconds. `levels` is the mix.
- Only use recordings that the person made or may publish.

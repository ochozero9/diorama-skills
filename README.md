# Diorama Skills

Turn your own photos and idea into a small living world on a web page. Your coding agent builds it. You choose the place, the hour, the feeling and the view.

![A small wooden house on a pond at night. The focus moves from the house to the water lilies and the hills while a rowing boat passes.](examples/still-pond.webp)

It is one picture with depth. The place you point at becomes sharp, and the rest goes soft. The light changes slowly. Now and then something passes by, if you want that. Sound is optional.

## The two examples

Both come with this folder, finished and ready to open. The moving pictures are recordings of the real pages.

**Still Pond** is the one above. Night, a warm house, and a boat now and then.

**Low Tide** is a sunny morning at the beach, with a small ice cream van that rolls past.

![Four painted beach huts on a sunny morning. The focus moves from the huts to a lighthouse and then to the grass in front while an ice cream van rolls past.](examples/low-tide.webp)

To open them yourself, see [Use](#use). Yours should not look like them.

## What you need

- [Blender](https://www.blender.org/download/) 5 or newer. It is free. This is the only thing you may have to install.
- Python 3. Most computers with developer tools have it.
- A coding agent that can run commands and open pictures.
- A graphics card, if you do not want to wait long.

## Install

Get this folder and run one of these inside it:

```bash
./install.sh claude     # Claude Code
./install.sh agents     # agents that read ~/.agents/skills
./install.sh <folder>   # any other skills folder
```

It never replaces a skill you already have. Keep the five skills together, because the small ones use the starter in `living-diorama`.

No skills folder? Tell your agent: "Read `skills/living-diorama/SKILL.md` and follow it."

## Use

Start your agent in an empty folder, put some photos in it, and say:

> Make a living diorama from my photos.

To see the examples first, without an agent and without Blender:

```bash
cd skills/living-diorama/starter
./diorama serve
```

Open the address it prints. Add `?scene=low-tide` for the beach.

To check your computer, run `./diorama doctor` in the same place. It says what is missing and what to do.

## How it goes

1. You give a few photos, or describe a place, and choose the time of day.
2. You agree on one word for the feeling, and on what passes by.
3. You agree on what to keep from the photos, and what not to copy.
4. The agent builds the place and shows you fast drafts.
5. You choose the view in the browser and send back one line.
6. You give it a title and a sentence, and change what you want while it is still quick.
7. The agent makes the full pictures.
8. You get one file that opens with a double click. It works without internet.
9. If you want, you also get a short video for social media: tall, square or wide, with or without sound. You post it yourself.
10. You choose if it goes online. If not, it stays on your computer. If yes, you choose the web host and sign in yourself. The agent is told never to look for your passwords or keys.

## Is it any good?

These two came from test runs. Each time a new agent got only the five skills, three test pictures and one short request. Nobody helped. Each was done in under ten minutes on a very fast Mac.

![Two test runs: laundry on a roof with a toy duck, and a red hut in the snow](examples/trials.jpg)

- **Left:** a strong agent, second run. The toy duck that steals a sock was its own idea.
- **Right:** a small, fast agent, third run. The first two huts were plainer, and the guide was improved after each one.
- **Not shown:** a model that ran on the computer itself. It cannot see pictures, it ran no commands, and it made nothing.

The result depends on your agent and on you. Tell it what looks wrong.

## The five skills

| Skill | What it does |
|---|---|
| `living-diorama` | The whole way, from photos to a finished page |
| `light-groups` | Dim, color or switch each light of a finished 3D picture, live on a page |
| `pointer-focus` | The focus of a picture follows the pointer or finger |
| `frame-by-hand` | Anyone chooses the camera of a Blender scene in the browser |
| `sound-by-distance` | The sound changes with what you look at |

## What was checked, and what was not

**Checked,** on one Mac with an M2 Ultra, macOS 27.0, Blender 5.2.2 and Python 3.15.3:

- Both examples at full quality, up to the finished page. The full pictures took 2 to 5 minutes each.
- The page in Chromium without a window, at the size of a desktop and of a phone. A phone gets a still picture first and loads about 0.5 MB.
- The page after the graphics memory is lost. It comes back.
- The single file, opened with the internet turned off.
- The video: tall from the beach, wide and square from the pond.
- A draft without a graphics card.

**Not checked:**

- Linux and Windows. Windows cannot run the commands as they are.
- Safari, Firefox, and any real phone.
- Other graphics cards, and how long a laptop needs for the full pictures.
- The sounds. The page makes them itself, and nobody has listened to them with care. Your own recordings will be better.
- Other ways to install than the one above.

**Good to know:**

- The place and the camera stand still. The view leans a little. Only the visitor, the lights and small turning parts move by themselves.
- When the view leans far, you can see small specks at the edge of grass and leaves.
- Your photos stay out of the finished page. Your agent looks at them, which can send them to the company behind it.
- The guide tells the agent to give every shape a new form. Check that it did.

## License

MIT, see [LICENSE](LICENSE). Work by others is in [CREDITS.md](skills/living-diorama/starter/CREDITS.md).

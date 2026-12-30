# How this repository is built

- `skills/living-diorama` is the guide. It also holds `starter`, the working project that every person copies.
- The four small skills hold no code. They point at `../living-diorama/starter`, because two copies of the same engine would drift apart. That is why all skills are installed side by side.
- The reasons behind the engine are in `skills/living-diorama/starter/architecture.md`. They travel with the copy, because the person never sees this repository again after they start.
- The starter has no packages and no build step. The person who uses it may not code, and an install that breaks is where such a person stops. The price is that the files are not made smaller for the web. The code is about 105 KB.
- The two examples are packed at full quality and are in the repository, so the page runs before anything is rendered. One is a night and one is a day, because an agent copies what it sees, and one example would become the style of everybody.
- The main skill stops only where a person must decide with their eyes: the feeling, what to keep, the view, the final yes. Everything else is done and shown.
- The installer never replaces a folder that exists. Someone may have changed their copy.
- The guide tells the agent to open every picture and to name what is wrong. Without that, agents stop at the first draft that runs.
- Commands check the work and answer with the next step, because a small model follows an answer better than a long text.

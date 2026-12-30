import { light, onLoss } from "./device.js";
import { createEngine } from "./engine.js";
import { createGaze } from "./gaze.js";
import { loadLive } from "./load.js";
import { address, file, isLocal, openScene } from "./scene.js";
import { createScreen } from "./screen.js";
import { createSound } from "./sound.js";
import { dress, treatmentOf } from "./treatment.js";
import { createVisitor } from "./visitor.js";

const $ = (id) => document.getElementById(id);
const canvas = $("view");
const query = new URLSearchParams(location.search);
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
const limited = (v, low, high) => Math.min(high, Math.max(low, v));
const say = (words) => ($("trouble").textContent = words);
let clock = Number(query.get("t")) || 0;
let sound = null;

function write(scene) {
  for (const part of ["title", "date", "words"]) $(part).textContent = scene[part] ?? "";
  canvas.setAttribute("aria-label", scene.alt);
  document.title = scene.title;
}

function showStill(base, stamp, keep) {
  canvas.style.background = `url("${address(`${base}/still.webp`, stamp)}") ${keep * 100}% 50% / cover no-repeat`;
}

function homesOf(engine, scene) {
  const places = Object.entries(scene.homes ?? {}).map(([kind, at]) => {
    const { x, d } = engine.project(at);
    return [kind, { x: engine.across(x) * 2 - 1, far: limited((1 - d) / 0.6, 0, 1) }];
  });
  return Object.fromEntries(places);
}

function setupSound(engine, base, scene) {
  const button = $("sound");
  button.hidden = !scene.sound;
  button.disabled = false;
  const label = () => {
    const words = sound?.playing ? "Turn the sound off" : "Turn the sound on";
    button.classList.toggle("playing", Boolean(sound?.playing));
    button.setAttribute("aria-label", words);
    button.title = words;
  };
  const begin = async () => {
    button.classList.add("loading");
    sound ??= createSound(`${base}/sound`, scene.sound, () => homesOf(engine, scene));
    await sound.start().catch((error) => {
      console.error(error);
      say("The sound did not load. Try again.");
    });
    button.classList.remove("loading");
  };
  button.addEventListener("click", async () => {
    say("");
    if (sound?.playing) sound.stop();
    else await begin();
    label();
  });
}

function sizer(engine, { widest, widestLight }, redraw) {
  const most = light ? widestLight : widest;
  let quality = 1;
  let slow = 0;
  let fast = 0;
  let chances = 2;
  const apply = () => {
    const [wide, tall] = [canvas.clientWidth, canvas.clientHeight];
    const scale = Math.min(devicePixelRatio || 1, 3, most / Math.max(wide, tall)) * quality;
    const [w, h] = [Math.max(2, Math.round(wide * scale)), Math.max(2, Math.round(tall * scale))];
    if (engine.gl.isContextLost() || (w === canvas.width && h === canvas.height)) return;
    engine.resize(w, h);
    redraw();
  };
  const change = (factor) => {
    slow = 0;
    fast = 0;
    quality = Math.min(1, quality * factor);
    apply();
  };
  new ResizeObserver(apply).observe(canvas);
  apply();
  return (gap) => {
    const late = gap > 0.04 && document.hasFocus();
    slow = late ? slow + 1 : Math.max(0, slow - 0.5);
    fast = late ? 0 : fast + 1;
    if (slow >= 45 && quality >= 0.5) change(0.82);
    if (fast < 900 || quality === 1 || !chances) return;
    chances--;
    change(1 / 0.82);
  };
}

const covers = () => canvas.clientWidth >= canvas.parentElement.clientWidth && canvas.clientHeight >= canvas.parentElement.clientHeight;

function painter(scene, { opening }) {
  return (time, look, visitor) => {
    const born = calm ? 1 : limited(performance.now() / 1000 / opening - 0.1, 0, 1);
    return {
      time,
      still: calm ? 0 : 1,
      focus: look.depth,
      sway: look.sway,
      plates: scene.plates?.(calm ? 0 : time) ?? {},
      window: document.body.classList.contains("full") && covers() ? 0 : 1,
      visitor,
      reveal: born * born * (3 - 2 * born),
    };
  };
}

function hear(visitor, look, engine) {
  if (!sound?.playing) return;
  const { bodies, running, progress } = visitor;
  const middle = bodies.length ? bodies.map((b) => engine.across(engine.project(b.at).x)).reduce((a, b) => a + b) / bodies.length : 0.5;
  sound.update({
    focus: limited((look.depth - 0.4) / 0.6, 0, 1),
    focusX: look.across,
    visitorX: limited(middle * 2 - 1, -1, 1),
    presence: running ? Math.sin(Math.PI * progress) ** 0.8 : 0,
  });
}

function run({ engine, scene, traveller, treatment, frameOf, opened }) {
  const gaze = createGaze(engine, scene, treatment, calm);
  const hold = query.has("hold");
  let frame = null;
  const measure = sizer(engine, treatment, () => frame && engine.render(frame));
  let last = performance.now();
  let resting = false;
  let seen = true;
  gaze.watch(canvas, () => clock);
  new IntersectionObserver(([e]) => (seen = e.isIntersecting)).observe(canvas);

  function tick(now) {
    requestAnimationFrame(tick);
    const gap = (now - last) / 1000;
    if (!seen || canvas.classList.contains("lost") || engine.gl.isContextLost() || gap < (resting ? 0.0305 : 0.004)) return;
    last = now;
    const dt = Math.min(gap, 0.1);
    clock += hold ? 0 : dt;
    const visitor = traveller.state(clock);
    const look = gaze.step(clock, dt, visitor);
    frame = frameOf(clock, look, visitor);
    engine.render(frame);
    if (frame.reveal === 1) opened();
    hear(visitor, look, engine);
    resting = !visitor.running && !look.busy;
    if (resting) measure(gap);
  }
  requestAnimationFrame(tick);
}

function guard(still) {
  const lost = () => {
    canvas.classList.add("lost");
    still();
  };
  onLoss(canvas, { lost, back: () => location.reload() });
  return lost;
}

async function open() {
  createScreen($("full"));
  const { name, base, scene, hours } = await openScene();
  write(scene);
  const meta = await file(`${base}/scene.json`, "json");
  const treatment = treatmentOf(hours[meta.hour], scene.look);
  dress(treatment, meta.aspect);
  const still = () => showStill(base, meta.stamp, scene.keep ?? 0.5);
  still();
  const lost = guard(still);
  try {
    const live = await loadLive(base, scene);
    const traveller = createVisitor(scene);
    const engine = await createEngine(canvas, { base, scene, meta, live, path: traveller.path, treatment });
    if (!engine) throw new Error("This browser cannot draw the live scene, so this is a still picture of it.");
    const all = { engine, canvas, name, scene, traveller, treatment, frameOf: painter(scene, treatment), opened: () => (canvas.style.background = "") };
    if (isLocal) window.diorama = { ...all, sound: () => sound };
    if (isLocal && query.has("see")) return (await import("./see.js")).see(all);
    setupSound(engine, base, scene);
    run(all);
  } catch (error) {
    lost();
    throw error;
  }
}

open().catch((error) => {
  console.error(error);
  document.body.classList.add("broken");
  say(error.message.startsWith("This browser") ? error.message : "The live scene did not load. Reload the page to try again.");
  if (isLocal && query.has("see")) fetch("./done", { method: "POST", body: JSON.stringify({ notes: [], error: error.message }) });
});

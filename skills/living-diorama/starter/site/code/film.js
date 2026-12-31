import { heard, homesOf } from "./ears.js";
import { buildGraph } from "./sound.js";
import { loadVoices } from "./voices.js";

const RATE = 30;
const TONE = 48000;
const WARM = 8;
const SHEET = 6;
const SIZES = { tall: [1080, 1920], square: [1080, 1080], wide: [1920, 1080] };

const limited = (v, low, high) => Math.min(high, Math.max(low, v));
const inside = (v) => v > 0.06 && v < 0.94;
const blobOf = (canvas, kind, quality) => new Promise((done) => canvas.toBlob(done, kind, quality));
const post = (path, body) => fetch(path, { method: "POST", body }).then((r) => r.ok || Promise.reject(new Error(`${r.status} ${path}`)));

function sideOf(engine, scene, [w, h], asked) {
  if (asked !== null) return limited(Number(asked) || 0, 0, 1);
  const { aspect, overscan } = engine.meta;
  const wide = Math.min(1, w / h / aspect);
  if (wide === 1) return 0.5;
  const x = (engine.project(scene.stops[0]).x - 0.5) * overscan + 0.5;
  return limited((x - wide / 2) / (1 - wide), 0, 1);
}

function crossing(engine, traveller, plan) {
  let best = { off: 0.5, at: null };
  for (let t = 0; plan && t < traveller.passing; t += 0.1) {
    const [body] = traveller.state(plan.first + t).bodies;
    const { x, d } = body ? engine.project(body.at) : { x: 9, d: 0 };
    const off = Math.abs(engine.across(x) - 0.5);
    if (d > 0 && off < best.off) best = { off, at: plan.first + t };
  }
  return best.at;
}

function planOf({ engine, scene, traveller, treatment }, seconds, start) {
  const shown = (p) => inside(engine.across(p.x)) && inside(engine.down(p.y));
  const all = scene.stops.map((s) => engine.project(s));
  const [main, ...others] = all.filter(shown).length ? all.filter(shown) : all;
  const dream = { d: treatment.focus.dream, x: main.x };
  return (t) => {
    const part = t / seconds;
    if (t < 0.4 || t > seconds - 1.1) return dream;
    if (part < 0.28 || part >= 0.8) return main;
    const guest = part > 0.5 && traveller.state(start + t).bodies.map((b) => engine.project(b.at)).find(shown);
    return guest || others[Math.floor(((part - 0.28) / 0.52) * others.length)] || main;
  };
}

function scoreOf(all, seconds, start) {
  const { engine, traveller, treatment } = all;
  const want = planOf(all, seconds, start);
  const pull = treatment.focus.pull;
  const side = engine.meta.movement * 2;
  let [depth, speed, across] = [want(0).d, 0, 0];
  return Array.from({ length: Math.round(seconds * RATE) }, (_, i) => {
    const goal = want(i / RATE);
    speed += (pull * pull * (goal.d - depth) - 2 * pull * speed) / RATE;
    depth += speed / RATE;
    across += ((goal.x * 2 - 1 - across) * 0.8) / RATE;
    const lap = (i / RATE / seconds) * Math.PI * 2;
    const look = { depth, across, sway: [Math.sin(lap) * 0.26 * side, Math.sin(lap * 2) * 0.1 * side * treatment.sway.rise] };
    const time = start + i / RATE;
    const visitor = traveller.state(time);
    return { time, look, visitor, sound: heard(visitor, look, engine) };
  });
}

async function draw({ engine, canvas, name, frameOf }, score) {
  const [w, h] = [canvas.width, canvas.height];
  const small = 1500 / Math.max(w * SHEET, h);
  const sheet = Object.assign(document.createElement("canvas"), { width: Math.round(w * small) * SHEET, height: Math.round(h * small) });
  const pen = sheet.getContext("2d");
  const every = (score.length - 1) / (SHEET - 1);
  const kept = Array.from({ length: SHEET }, (_, i) => Math.round(i * every));
  for (const [i, { time, look, visitor }] of score.entries()) {
    engine.render({ ...frameOf(time, look, visitor), reveal: 1, window: 0 });
    if (engine.gl.isContextLost()) throw new Error("The graphics memory was lost. Try again, or make the video shorter.");
    const picture = blobOf(canvas, "image/jpeg", 0.96);
    if (kept.includes(i)) pen.drawImage(canvas, (kept.indexOf(i) * sheet.width) / SHEET, 0, sheet.width / SHEET, sheet.height);
    await post(`./save?scene=${name}&name=film-${String(i + 1).padStart(4, "0")}`, await picture);
  }
  await post(`./save?scene=${name}&name=film-sheet`, await blobOf(sheet, "image/png"));
}

function waveOf(sides) {
  const count = sides[0].length;
  const view = new DataView(new ArrayBuffer(44 + count * 4));
  const word = (at, text) => [...text].forEach((c, i) => view.setUint8(at + i, c.charCodeAt(0)));
  word(0, "RIFF");
  word(8, "WAVEfmt ");
  word(36, "data");
  [[4, 36 + count * 4], [16, 16], [24, TONE], [28, TONE * 4], [40, count * 4]].forEach(([at, v]) => view.setUint32(at, v, true));
  [[20, 1], [22, 2], [32, 4], [34, 16]].forEach(([at, v]) => view.setUint16(at, v, true));
  for (let i = 0; i < count; i++) sides.forEach((side, k) => view.setInt16(44 + i * 4 + k * 2, side[i] * 32767, true));
  return view.buffer;
}

function finished(buffer, seconds) {
  const sides = [0, 1].map((k) => buffer.getChannelData(k).slice(WARM * TONE, (WARM + seconds) * TONE));
  const top = sides.reduce((most, side) => side.reduce((a, v) => Math.max(a, Math.abs(v)), most), 0);
  const gain = Math.min(4, 0.6 / Math.max(top, 0.001));
  const edge = (i) => Math.min(1, i / TONE / 0.6, (seconds - i / TONE) / 1.2);
  return sides.map((side) => side.map((v, i) => v * gain * edge(i)));
}

async function listen({ engine, scene, name }, score, seconds) {
  const context = new OfflineAudioContext(2, (WARM + seconds) * TONE, TONE);
  const voices = await loadVoices(context, `./${name}/sound`, scene.sound);
  const graph = buildGraph(context, voices, scene.sound, () => homesOf(engine, scene));
  const apply = (t) => {
    const { focus, focusX, visitorX, presence } = score[limited(Math.round((t - WARM) * RATE), 0, score.length - 1)].sound;
    graph.lean(focus, focusX);
    graph.pass(presence, visitorX, focus);
  };
  graph.fill();
  graph.fade(1, 0.3);
  apply(0);
  for (let t = 0.128; t < WARM + seconds; t += 0.128) context.suspend(t).then(() => (apply(t), context.resume()));
  await post(`./save?scene=${name}&name=film-sound`, waveOf(finished(await context.startRendering(), seconds)));
}

export async function film(all) {
  const { engine, scene, traveller } = all;
  const asked = new URLSearchParams(location.search);
  const seconds = Number(asked.get("seconds"));
  const size = SIZES[asked.get("film")];
  scene.keep = sideOf(engine, scene, size, asked.get("side"));
  engine.resize(...size);
  const middle = crossing(engine, traveller, scene.visitor);
  const score = scoreOf(all, seconds, middle === null ? 0 : Math.max(0, middle - 0.65 * seconds));
  await draw(all, score);
  if (scene.sound && !asked.has("silent")) await listen(all, score, seconds);
  await post("./done", JSON.stringify({ notes: [], side: scene.keep }));
}

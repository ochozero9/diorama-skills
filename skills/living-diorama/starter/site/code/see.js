const WIDE = 1500;
const inside = (v) => v > 0.02 && v < 0.98;

const post = (path, body) => fetch(path, { method: "POST", body }).then((r) => r.ok || Promise.reject(new Error(`${r.status} ${path}`)));
const blobOf = (canvas, kind, quality) => new Promise((done) => canvas.toBlob(done, kind, quality));

function shares(canvas) {
  const small = document.createElement("canvas");
  Object.assign(small, { width: 96, height: 64 });
  const pen = small.getContext("2d");
  pen.drawImage(canvas, 0, 0, 96, 64);
  const { data } = pen.getImageData(0, 0, 96, 64);
  let [dark, white] = [0, 0];
  for (let i = 0; i < data.length; i += 4) {
    const top = Math.max(data[i], data[i + 1], data[i + 2]);
    dark += top < 14;
    white += Math.min(data[i], data[i + 1], data[i + 2]) > 247;
  }
  return { dark: dark / 6144, white: white / 6144 };
}

function windowOf(engine, point) {
  const { x, y, d } = engine.project(point);
  return { across: engine.across(x), down: engine.down(y), d };
}

function stopNotes(engine, stop, i) {
  const { across, down, d } = windowOf(engine, stop);
  if (!inside(across) || !inside(down)) return [`Resting place ${i + 1} is outside the picture. Move it, or remove it.`];
  const seen = engine.depthAt(across, down);
  const wrong = seen > d * 1.25 ? "is hidden behind something nearer" : seen < d * 0.72 ? "hangs in the air in front of what is there" : "";
  if (!wrong) return [];
  const eye = engine.meta.camera.at;
  const there = stop.map((v, k) => (eye[k] + ((v - eye[k]) * d) / seen).toFixed(1));
  const better = seen > 0.004 ? ` The nearest thing at that spot is at [${there.join(", ")}].` : "";
  return [`Resting place ${i + 1} ${wrong}, so nothing becomes sharp.${better}`];
}

function pathNotes(engine, plan) {
  const ends = plan ? [["starts", plan.path[0]], ["ends", plan.path.at(-1)]] : [];
  return ends.flatMap(([word, point]) => {
    const { across, down, d } = windowOf(engine, point);
    return d > 0 && inside(across) && inside(down) ? [`The visitor ${word} inside the picture. It will ${word === "starts" ? "appear out of" : "vanish into"} nothing.`] : [];
  });
}

function groupNotes(engine, scene) {
  const real = Object.keys(engine.meta.plates);
  return Object.keys(scene.plates?.(0) ?? {})
    .filter((name) => !real.includes(name))
    .map((name) => `"plates" in scene.js names a light "${name}", and the scene has no such group. Its groups are: ${real.join(", ")}.`);
}

function tintNotes(engine, scene) {
  const plates = scene.plates?.(0) ?? {};
  const pale = (c) => Math.min(...c) > 0.75 * Math.max(...c);
  return Object.entries(engine.meta.tint)
    .filter(([name, tint]) => !pale(tint) && pale(plates[name] ?? [1, 1, 1]))
    .map(([name, tint]) => `The light "${name}" has a color in the drafts and is white on the page. Give it that color in "plates" in scene.js: [${tint.map((v) => +v.toFixed(2)).join(", ")}].`);
}

function lightNotes(name, { dark, white }) {
  const percent = (share) => `${name}: ${Math.round(share * 100)}% of the picture is`;
  const notes = [];
  if (dark > 0.35) notes.push(`${percent(dark)} almost black.`);
  if (white > 0.02) notes.push(`${percent(white)} pure white.`);
  return notes;
}

export async function see({ engine, canvas, name, scene, traveller, frameOf }) {
  const notes = [...scene.stops.flatMap((s, i) => stopNotes(engine, s, i)), ...pathNotes(engine, scene.visitor), ...groupNotes(engine, scene), ...tintNotes(engine, scene)];
  engine.resize(WIDE, Math.round(WIDE / engine.meta.aspect));
  const draw = (time, depth, sway = [0, 0]) => engine.render({ ...frameOf(time, { depth, sway }, traveller.state(time)), reveal: 1 });
  const shoot = async (title, time, depth, sway) => {
    draw(time, depth, sway);
    const picture = blobOf(canvas, "image/png");
    notes.push(...lightNotes(title, shares(canvas)));
    await post(`./save?scene=${name}&name=${title}`, await picture);
  };
  for (const [i, stop] of scene.stops.entries()) await shoot(`focus-${i + 1}`, 0, engine.project(stop).d);
  const lean = engine.meta.movement * 0.9;
  for (const [title, side] of [["lean-left", lean], ["lean-right", -lean]]) await shoot(title, 0, engine.project(scene.stops[0]).d, [side, 0]);
  if (scene.visitor) {
    const time = scene.visitor.first + traveller.passing / 2;
    const [body] = traveller.state(time).bodies;
    await shoot("visitor", time, engine.project(body?.at ?? scene.stops[0]).d);
  }
  draw(0, engine.project(scene.stops[0]).d);
  await post(`./save?scene=${name}&name=still`, await blobOf(canvas, "image/webp", 0.86));
  await post(`./done?scene=${name}`, JSON.stringify({ notes }));
}

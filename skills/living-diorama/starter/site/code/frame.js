import { basisOf, halfWidth, shiftOf } from "./camera.js";
import { DOTS, DOTS_COLOR, FRAME_MOVER, MODEL, MODEL_COLOR } from "./framelook.js";
import { context, program } from "./gl.js";
import { watchHands } from "./hands.js";
import { createFleet } from "./movers.js";
import { loadLive } from "./load.js";
import { file, openScene } from "./scene.js";
import { MOVER } from "./shaders.js";
import { dress, treatmentOf } from "./treatment.js";
import { createView, limitsOf, viewOf } from "./view.js";
import { createVisitor } from "./visitor.js";

const $ = (id) => document.getElementById(id);
const canvas = $("view");
const LEAN = { lasts: 5200, turn: 2600 };

function buffers(gl, info, bytes) {
  const { bulbs } = info.scene;
  const model = gl.createVertexArray();
  gl.bindVertexArray(model);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Uint8Array(bytes, 0, info.vertices * 12), gl.STATIC_DRAW);
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint8Array(bytes, info.vertices * 12), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0);
  gl.enableVertexAttribArray(1);
  gl.vertexAttribPointer(0, 3, gl.SHORT, true, 12, 0);
  gl.vertexAttribPointer(1, 3, gl.UNSIGNED_BYTE, true, 12, 8);
  const dots = gl.createVertexArray();
  gl.bindVertexArray(dots);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(bulbs.flatMap((b) => [...b.p, ...b.c])), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0);
  gl.enableVertexAttribArray(1);
  gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 24, 0);
  gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 24, 12);
  return { model, dots };
}

function createLean(amount, upward) {
  let from = 0;
  const wobble = () => {
    const t = performance.now() - from;
    if (t > LEAN.lasts) from = 0;
    const fade = from ? Math.sin((Math.PI * t) / LEAN.lasts) ** 0.5 : 0;
    const angle = (2 * Math.PI * t) / LEAN.turn;
    const reach = amount() * fade;
    return [reach * Math.sin(angle), 0.5 * upward * reach * Math.sin(angle * 2)];
  };
  return { start: () => (from ||= performance.now()), stop: () => (from = 0), wobble, active: () => from > 0 };
}

function inView({ at, to, hfov }, aspect, point) {
  const basis = basisOf({ at, to });
  const v = point.map((x, i) => x - at[i]);
  const dot = (k) => v[0] * basis[k] + v[1] * basis[k + 1] + v[2] * basis[k + 2];
  const wide = -dot(6) * halfWidth(hfov);
  return wide > 0 && Math.abs(dot(0)) < wide && Math.abs(dot(3)) < wide / aspect;
}

function graded({ exposure, deep, warmth }, color) {
  return color.map((v, i) => Math.max(0, deep[i] + (1 - Math.exp(-v * exposure)) * (warmth[i] - deep[i])) ** (1 / 2.2));
}

function createPainter(gl, { info, bytes, scene, live, print }, eye, lean) {
  const meta = info.scene;
  const visitor = createVisitor(scene);
  const halfway = (scene.visitor?.first ?? 0) + visitor.passing / 2;
  const backdrop = graded(print, info.scene.sky?.beside ?? [0.1, 0.12, 0.16]);
  const programs = { model: program(gl, MODEL, MODEL_COLOR), dots: program(gl, DOTS, DOTS_COLOR), mover: program(gl, MOVER, FRAME_MOVER) };
  const { model, dots } = buffers(gl, info, bytes);
  const fleet = live && createFleet(gl, meta, live, visitor.path);
  const shown = { visitor: true };
  let waiting = 0;

  function lens(prog, sway) {
    const camera = eye.camera();
    const tanX = halfWidth(camera.hfov);
    const nearest = 4 / eye.view.distance;
    gl.useProgram(prog.p);
    gl.uniformMatrix3fv(prog.at.basis, false, basisOf(camera));
    gl.uniform3fv(prog.at.eye, camera.at);
    gl.uniform4f(prog.at.crop, 0, 0, 1, 1);
    gl.uniform2fv(prog.at.sway, shiftOf(sway, tanX, nearest, meta.aspect));
    gl.uniform1f(prog.at.aspect, meta.aspect);
    gl.uniform1f(prog.at.tanX, tanX);
    gl.uniform1f(prog.at.nearest, nearest);
    gl.uniform1f(prog.at.home, 1 / (eye.view.distance * 0.93 * nearest));
    gl.uniform1f(prog.at.exposure, print.exposure);
    gl.uniform3fv(prog.at.deep, print.deep);
    gl.uniform3fv(prog.at.warmth, print.warmth);
    return prog.at;
  }

  function draw() {
    waiting = 0;
    const sway = lean.wobble();
    gl.viewport(0, 0, canvas.width, canvas.height);
    gl.clearColor(...backdrop, 1);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.enable(gl.DEPTH_TEST);
    gl.depthFunc(gl.LESS);
    const at = lens(programs.model, sway);
    gl.uniform1f(at.span, info.span);
    gl.uniform1f(at.gain, info.gain);
    gl.uniform1f(at.gammaIn, info.gamma);
    gl.bindVertexArray(model);
    gl.drawElements(gl.TRIANGLES, info.indices, gl.UNSIGNED_INT, 0);
    fleet?.draw(lens(programs.mover, sway), { time: 0, plates: scene.plates?.(0) ?? {}, visitor: visitor.state(shown.visitor ? halfway : -1) });
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE);
    gl.depthMask(false);
    gl.uniform1f(lens(programs.dots, sway).dot_, canvas.width * eye.view.distance * 0.0045);
    gl.bindVertexArray(dots);
    gl.drawArrays(gl.POINTS, 0, meta.bulbs.length);
    gl.depthMask(true);
    gl.disable(gl.BLEND);
    if (lean.active()) refresh();
  }

  const refresh = () => (waiting ||= requestAnimationFrame(draw));
  const caught = () => (scene.visitor?.path ?? []).filter((p, i, all) => (i === 0 || i === all.length - 1) && inView(eye.camera(), meta.aspect, p)).length;
  return { refresh, shown, caught };
}

function createMemory(key, first) {
  const from = JSON.stringify(first);
  return {
    read() {
      try {
        const kept = JSON.parse(localStorage.getItem(key));
        return kept?.from === from ? kept.view : {};
      } catch {
        return {};
      }
    },
    write(view) {
      try {
        localStorage.setItem(key, JSON.stringify({ view, from }));
      } catch {
        return;
      }
    },
  };
}

function setupDials(eye, lean, show) {
  for (const [id, dial] of Object.entries(eye.dials)) {
    Object.assign($(id), { min: dial.from, max: dial.to, step: "any" });
    $(id).addEventListener("input", (e) => {
      dial.write(+e.target.value);
      if (id === "amount") lean.start();
      show();
    });
  }
}

function setupSwitches(painter, hands) {
  for (const way of ["move", "turning"])
    $(way).addEventListener("click", () => {
      hands.turning = way === "turning";
      $("move").setAttribute("aria-pressed", !hands.turning);
      $("turning").setAttribute("aria-pressed", hands.turning);
    });
  const flip = (id, on, off, change) =>
    $(id).addEventListener("click", () => {
      const now = $(id).getAttribute("aria-pressed") !== "true";
      $(id).setAttribute("aria-pressed", now);
      $(id).textContent = now ? on : off;
      change(now);
      painter.refresh();
    });
  flip("passing", "Hide the visitor", "Show the visitor", (now) => (painter.shown.visitor = now));
  flip("lines", "Hide thirds", "Show thirds", (now) => ($("thirds").hidden = !now));
}

async function copy() {
  try {
    await navigator.clipboard.writeText($("readout").textContent);
    $("copy").textContent = "Copied";
  } catch {
    getSelection().selectAllChildren($("readout"));
    $("copy").textContent = "Selected. Copy it by hand.";
  }
  setTimeout(() => ($("copy").textContent = "Copy coordinates"), 2600);
}

function start(gl, name, things) {
  const { camera, overscan, movement, aspect } = things.info.scene;
  const first = viewOf(camera, overscan, movement);
  const eye = createView(first, limitsOf(first));
  const memory = createMemory(`${name}-frame`, first);
  Object.assign(eye.view, memory.read());
  const lean = createLean(() => eye.view.amount, things.upward);
  const painter = createPainter(gl, things, eye, lean);

  function show() {
    eye.shift(0, 0);
    for (const [id, dial] of Object.entries(eye.dials)) {
      $(id).value = dial.read();
      $(id).nextElementSibling.textContent = dial.say(dial.read()).replace(/^-(0(\.0+)?°?)$/, "$1");
    }
    $("readout").textContent = eye.words();
    $("warning").textContent = painter.caught() ? "The path of the visitor starts or ends inside this picture. It may appear out of nothing." : "";
    memory.write(eye.view);
    painter.refresh();
  }

  const then = (act) => (...given) => (act(...given), show());
  const wide = () => 2 * halfWidth(eye.view.hfov) * eye.view.distance;
  const hands = watchHands(canvas, {
    turn: then((dx, dy) => eye.rotate(-dx * 92, dy * 69)),
    move: then((dx, dy) => eye.shift(-dx * wide(), (dy / aspect) * wide())),
    nearer: then(eye.nearer),
  });
  new ResizeObserver(() => {
    const dense = Math.min(2, devicePixelRatio);
    canvas.width = Math.round(canvas.clientWidth * dense);
    canvas.height = Math.round(canvas.clientHeight * dense);
    painter.refresh();
  }).observe(canvas);
  setupDials(eye, lean, show);
  setupSwitches(painter, hands);
  $("reset").addEventListener("click", then(() => (eye.reset(), lean.stop())));
  $("copy").addEventListener("click", copy);
  $("note").hidden = true;
  show();
}

async function open() {
  const gl = context(canvas, { antialias: true, alpha: false });
  if (!gl) throw new Error("no WebGL2");
  const { name, base, scene, hours } = await openScene();
  const [info, bytes, live] = await Promise.all([file(`${base}/model.json`, "json"), file(`${base}/model.bin`, "arrayBuffer"), loadLive(base, scene)]);
  const treatment = treatmentOf(hours[info.scene.hour], scene.look);
  dress(treatment, info.scene.aspect);
  document.title = `Frame ${scene.title}`;
  $("passing").hidden = !scene.visitor;
  start(gl, name, { info, bytes, scene, live, print: treatment.print, upward: treatment.sway.rise });
}

open().catch((e) => {
  console.error(e);
  $("note").textContent = "There is no model of this scene yet, or it did not load. Make it with ./diorama model, then reload the page.";
});

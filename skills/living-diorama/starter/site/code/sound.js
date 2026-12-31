import { loadVoices } from "./voices.js";

const HORIZON = 90;
const PUMP_MS = 4000;
const APPLY_MS = 120;
const STALE_MS = 1500;
const FADE_IN = 1.5;
const FADE_OUT = 0.42;
const SLEEP_MS = 2800;
const CEILING = 0.33;

const mixBetween = (far, near, amount) => far + (near - far) * amount;
const clamp = (value, low, high) => Math.min(high, Math.max(low, Number.isFinite(value) ? value : 0));

function glide(param, value, time, constant) {
  if (Math.abs((param.goal ?? Infinity) - value) < Math.max(1e-4, Math.abs(value) * 0.004)) return;
  param.goal = value;
  param.setTargetAtTime(value, time, constant);
}

function makeGain(context, level, output) {
  const node = context.createGain();
  node.gain.value = level;
  node.connect(output);
  return node;
}

function makeLowpass(context, frequency, output) {
  const node = context.createBiquadFilter();
  node.type = "lowpass";
  node.Q.value = -3;
  node.frequency.value = frequency;
  node.connect(output);
  return node;
}

function makePanner(context, output) {
  const node = context.createStereoPanner();
  node.connect(output);
  return node;
}

function makeCeiling(context) {
  const size = 4097;
  const knee = CEILING * 0.6;
  const curve = new Float32Array(size);
  for (let index = 0; index < size; index += 1) {
    const input = (index / (size - 1)) * 2 - 1;
    const over = Math.max(0, Math.abs(input) - knee);
    const room = CEILING - knee;
    curve[index] = Math.sign(input) * (Math.min(Math.abs(input), knee) + room * Math.tanh(over / room));
  }
  const node = context.createWaveShaper();
  node.curve = curve;
  node.connect(context.destination);
  return node;
}

function fadeCurves() {
  const size = 129;
  const rise = Float32Array.from({ length: size }, (_, index) => Math.sin((index / (size - 1)) * Math.PI * 0.5));
  return { rise, fall: Float32Array.from(rise).reverse() };
}

const CURVES = fadeCurves();

function createWanderingLoop(context, buffer, output) {
  const whole = Math.min(buffer.duration, 60);
  const overlap = whole * 0.2;
  let next = 0;

  function lay(at) {
    const source = context.createBufferSource();
    const fade = makeGain(context, 0, output);
    const rate = 1 + (Math.random() - 0.5) * 0.02;
    const stay = whole * mixBetween(0.55, 0.85, Math.random());
    const offset = Math.random() * (buffer.duration - stay) * 0.98;
    const length = stay / rate;
    source.buffer = buffer;
    source.playbackRate.value = rate;
    source.connect(fade);
    fade.gain.setValueCurveAtTime(CURVES.rise, at, overlap);
    fade.gain.setValueCurveAtTime(CURVES.fall, at + length - overlap, overlap);
    source.start(at + 0.01, offset);
    source.stop(at + length + 0.05);
    source.onended = () => fade.disconnect();
    return at + length - overlap - 0.02;
  }

  return function fill(until) {
    while (next < until) next = lay(Math.max(next, context.currentTime + 0.05));
  };
}

function shuffled(count) {
  const order = Array.from({ length: count }, (_, index) => index);
  for (let index = count - 1; index > 0; index -= 1) {
    const other = Math.floor(Math.random() * (index + 1));
    [order[index], order[other]] = [order[other], order[index]];
  }
  return order;
}

function createDetails(context, details, gap, homes, dry, wet) {
  const [shortest, usual, longest] = gap;
  let next = context.currentTime + shortest;
  let bag = [];

  function place(at) {
    if (!bag.length) bag = shuffled(details.length);
    const { buffer, home: kind } = details[bag.pop()];
    const source = context.createBufferSource();
    const home = homes()[kind] ?? { x: 0, far: 0.5 };
    const distance = clamp(home.far + (Math.random() - 0.5) * 0.3, 0, 1);
    const loud = 0.4 + 0.6 * Math.random();
    const near = makeGain(context, loud * (1 - 0.75 * distance), dry);
    const far = makeGain(context, loud * (0.35 + 0.65 * distance), wet);
    const side = context.createStereoPanner();
    side.pan.value = clamp(home.x * 0.8 + (Math.random() - 0.5) * 0.3, -0.9, 0.9);
    side.connect(near);
    side.connect(far);
    source.buffer = buffer;
    source.playbackRate.value = 0.84 + Math.random() * 0.24;
    source.connect(side);
    source.start(at);
    source.onended = () => {
      near.disconnect();
      far.disconnect();
    };
  }

  return function fill(until) {
    while (details.length && next < until) {
      place(Math.max(next, context.currentTime + 0.05));
      next += Math.min(longest, shortest - Math.log(1 - Math.random()) * usual);
    }
  };
}

export function buildGraph(context, { voices, details }, plan, homes) {
  const { levels } = plan;
  const settle = makeGain(context, 0, makeCeiling(context));
  const master = makeGain(context, 0, settle);

  const room = context.createConvolver();
  room.buffer = voices.room;
  room.connect(makeGain(context, levels.echo, master));

  const air = makeGain(context, 0, master);
  const airTone = makeLowpass(context, 3000, air);
  const deep = makeGain(context, 0, master);
  const glow = makeGain(context, 0, master);
  const glowSide = makePanner(context, glow);
  const glowTone = makeLowpass(context, 1600, glowSide);
  const detailSide = makePanner(context, master);
  const detailDry = makeGain(context, 0, detailSide);
  const detailWet = makeGain(context, 0, room);
  const farSide = makePanner(context, master);
  const farEcho = makeGain(context, 0, room);
  const far = makeGain(context, 0, farSide);
  farSide.connect(farEcho);
  const farTone = makeLowpass(context, 180, far);
  const nearSide = makePanner(context, master);
  const near = makeGain(context, 0, nearSide);

  const loops = { air: airTone, deep, glow: glowTone, far: farTone, near };
  const fills = Object.entries(loops).filter(([name]) => voices[name]).map(([name, output]) => createWanderingLoop(context, voices[name], output));
  fills.push(createDetails(context, details, plan.gap, homes, detailDry, detailWet));

  function lean(focus, focusX) {
    const now = context.currentTime;
    glide(air.gain, levels.air * mixBetween(1.12, 0.62, focus), now, 2.6);
    glide(airTone.frequency, mixBetween(5200, 1300, focus), now, 2.6);
    glide(deep.gain, levels.deep * mixBetween(1.1, 0.75, focus), now, 3.2);
    glide(glow.gain, levels.glow * mixBetween(0.62, 1.3, focus), now, 2.4);
    glide(glowTone.frequency, mixBetween(850, 3600, focus), now, 2.4);
    glide(glowSide.pan, focusX * focus * 0.3, now, 2.8);
    glide(detailDry.gain, levels.detail * mixBetween(0.12, 1, focus), now, 1.8);
    glide(detailWet.gain, levels.detail * mixBetween(0.9, 0.4, focus), now, 1.8);
    glide(detailSide.pan, focusX * focus * 0.45, now, 2.2);
  }

  let lastBody = 0;

  function pass(presence, side, focus) {
    const now = context.currentTime;
    const body = presence * presence * (3 - 2 * presence);
    const patience = body < lastBody ? 2.6 : 1.4;
    lastBody = body;
    glide(far.gain, levels.far * body * mixBetween(1.1, 0.6, focus), now, patience);
    glide(farTone.frequency, 160 * Math.pow(mixBetween(13, 8, focus), body), now, patience);
    glide(near.gain, levels.near * body * body * mixBetween(0.1, 1, focus), now, patience);
    glide(farEcho.gain, mixBetween(1.1, 0.45, body), now, patience);
    glide(farSide.pan, side * 0.72, now, 0.5);
    glide(nearSide.pan, side * 0.72, now, 0.5);
  }

  function fade(level, constant) {
    const now = context.currentTime;
    master.gain.setTargetAtTime(level, now, constant);
    settle.gain.setTargetAtTime(level, now, constant);
  }

  function fill() {
    fills.forEach((each) => each(context.currentTime + HORIZON));
  }

  return { lean, pass, fade, fill };
}

export function createSound(baseUrl, plan, homes) {
  const scene = { focus: 0.35, focusX: 0, visitorX: 0, presence: 0 };
  let context = null;
  let graph = null;
  let loading = null;
  let wanted = false;
  let pumpTimer = 0;
  let sleepTimer = 0;
  let appliedAt = 0;
  let updatedAt = 0;

  function wake() {
    if (wanted && context && context.state !== "running") context.resume().catch(() => {});
  }

  function quietVisitor() {
    scene.presence = 0;
    if (graph) graph.pass(0, scene.visitorX, scene.focus);
  }

  function pump() {
    if (!graph || !wanted) return;
    graph.fill();
    if (performance.now() - updatedAt > STALE_MS) quietVisitor();
  }

  function onVisibility() {
    if (document.hidden) quietVisitor();
    else wake();
  }

  async function prepare() {
    graph = buildGraph(context, await loadVoices(context, baseUrl, plan), plan, homes);
    graph.lean(scene.focus, scene.focusX);
  }

  async function start() {
    wanted = true;
    clearTimeout(sleepTimer);
    if (!context) {
      context = new AudioContext({ latencyHint: "playback" });
      document.addEventListener("visibilitychange", onVisibility);
      document.addEventListener("pointerdown", wake);
    }
    wake();
    loading ??= prepare();
    try {
      await loading;
    } catch (error) {
      loading = null;
      stop();
      throw error;
    }
    if (!wanted) return;
    wake();
    clearInterval(pumpTimer);
    pumpTimer = setInterval(pump, PUMP_MS);
    pump();
    graph.fade(1, FADE_IN);
  }

  function stop() {
    wanted = false;
    clearInterval(pumpTimer);
    clearTimeout(sleepTimer);
    if (!context) return;
    if (graph) graph.fade(0, FADE_OUT);
    sleepTimer = setTimeout(() => {
      if (wanted) return;
      context.suspend().catch(() => {});
    }, SLEEP_MS);
  }

  function update({ focus, focusX, visitorX, presence }) {
    scene.focus = clamp(focus, 0, 1);
    scene.focusX = clamp(focusX, -1, 1);
    scene.visitorX = clamp(visitorX, -1, 1);
    scene.presence = clamp(presence, 0, 1);
    const now = performance.now();
    updatedAt = now;
    if (!graph || !wanted || now - appliedAt < APPLY_MS) return;
    appliedAt = now;
    graph.lean(scene.focus, scene.focusX);
    graph.pass(scene.presence, scene.visitorX, scene.focus);
  }

  return {
    start,
    stop,
    update,
    get playing() {
      return wanted;
    },
  };
}

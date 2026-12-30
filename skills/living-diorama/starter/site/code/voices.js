const RATE = 24000;
const LASTS = 36;
const TAU = Math.PI * 2;
const LOUDNESS = 0.12;

const blank = (seconds) => new Float32Array(Math.round(seconds * RATE));
const hiss = () => Math.random() * 2 - 1;
const slow = (t, period, phase) => 0.5 + 0.5 * Math.sin((t / period + phase) * TAU);
const rest = () => new Promise((done) => setTimeout(done));

function leveled(data) {
  let sum = 0;
  for (const v of data) sum += v * v;
  const gain = LOUDNESS / (Math.sqrt(sum / data.length) || 1);
  return data.map((v) => Math.max(-0.95, Math.min(0.95, v * gain)));
}

function wind() {
  const data = blank(LASTS);
  let [low, soft] = [0, 0];
  const phase = Math.random();
  for (let i = 0; i < data.length; i++) {
    const t = i / RATE;
    const gust = 0.35 + 0.45 * slow(t, 11.3, phase) + 0.2 * slow(t, 4.7, phase * 3);
    low += (hiss() - low) * (0.02 + 0.09 * gust);
    soft += (low - soft) * 0.35;
    data[i] = soft * gust;
  }
  return data;
}

function hum() {
  const data = blank(LASTS);
  let brown = 0;
  for (let i = 0; i < data.length; i++) {
    const t = i / RATE;
    brown += (hiss() - brown) * 0.012;
    const tone = Math.sin(TAU * 55 * t) * slow(t, 13, 0) + 0.6 * Math.sin(TAU * 82.6 * t) * slow(t, 17, 0.3) + 0.35 * Math.sin(TAU * 110.3 * t) * slow(t, 9, 0.6);
    data[i] = tone * 0.12 + brown * 1.6;
  }
  return data;
}

function chord() {
  const data = blank(LASTS);
  [220, 329.6, 440, 493.9, 659.3].forEach((pitch, k) => {
    for (let i = 0; i < data.length; i++) {
      const t = i / RATE;
      const swell = slow(t, 11 + k * 3.1, k * 0.37) ** 2;
      data[i] += (swell / (k + 1.5)) * (Math.sin(TAU * pitch * t) + 0.5 * Math.sin(TAU * pitch * 1.0023 * t));
    }
  });
  return data;
}

function wash() {
  const data = blank(LASTS);
  let [low, soft] = [0, 0];
  for (let i = 0; i < data.length; i++) {
    const t = i / RATE;
    const swell = 0.25 + 0.75 * slow(t, 3.4, 0) ** 3 * (0.6 + 0.4 * slow(t, 9.1, 0.2));
    low += (hiss() - low) * (0.05 + 0.2 * swell);
    soft += (low - soft) * 0.12;
    data[i] = soft * swell;
  }
  return data;
}

function ring(data, at, pitches, fade, loud) {
  const from = Math.round(at * RATE);
  const until = Math.min(data.length, from + Math.round(fade * 7 * RATE));
  for (let i = from; i < until; i++) {
    const t = (i - from) / RATE;
    const shape = Math.exp(-t / fade) * Math.min(1, t * 400) * loud;
    pitches.forEach((p, k) => (data[i] += (shape / (k + 1)) * Math.sin(TAU * p * t)));
  }
}

function splash(data, at, lasts, loud) {
  const from = Math.round(at * RATE);
  const until = Math.min(data.length, from + Math.round(lasts * RATE));
  let [low, high] = [0, 0];
  for (let i = from; i < until; i++) {
    const u = (i - from) / (lasts * RATE);
    low += (hiss() - low) * 0.3;
    high += (low - high) * 0.04;
    data[i] += (low - high) * Math.sin(Math.PI * u) ** 2 * (1 - u) * loud;
  }
}

function paddle() {
  const data = blank(LASTS);
  for (let at = 0.4; at < LASTS - 1; at += 2.1 + Math.random() * 0.5) {
    splash(data, at, 0.7, 0.9);
    ring(data, at + 0.75, [310 + Math.random() * 40, 517], 0.035, 0.22);
    for (let k = 0; k < 4; k++) ring(data, at + 0.9 + Math.random() * 0.7, [900 + Math.random() * 900], 0.018, 0.12);
  }
  return data;
}

function drop() {
  const data = blank(1.2);
  const pitch = 760 + Math.random() * 500;
  ring(data, 0.02, [pitch, pitch * 1.5], 0.05, 0.6);
  ring(data, 0.16, [pitch * 1.32], 0.035, 0.3);
  return data;
}

function knock() {
  const data = blank(1.2);
  ring(data, 0.02, [186, 402, 655], 0.045, 0.7);
  ring(data, 0.31, [179, 388], 0.05, 0.35);
  return data;
}

function rustle() {
  const data = blank(2.4);
  for (let k = 0; k < 9; k++) splash(data, Math.random() * 1.8, 0.12 + Math.random() * 0.4, 0.3 + Math.random() * 0.5);
  return data;
}

function surf() {
  const data = blank(LASTS);
  let [low, soft] = [0, 0];
  for (let i = 0; i < data.length; i++) {
    const t = i / RATE;
    const u = (t / 9) % 1;
    const swell = 0.12 + (u < 0.3 ? (u / 0.3) ** 2 : ((1 - u) / 0.7) ** 1.6) * (0.7 + 0.3 * slow(t, 23, 0.1));
    low += (hiss() - low) * (0.04 + 0.5 * swell);
    soft += (low - soft) * (0.1 + 0.4 * swell);
    data[i] = soft * swell;
  }
  return data;
}

function wheels() {
  const data = blank(LASTS);
  let low = 0;
  for (let i = 0; i < data.length; i++) {
    const t = i / RATE;
    low += (hiss() - low) * 0.06;
    data[i] = low * 0.9 * (0.7 + 0.3 * slow(t, 0.37, 0)) + 0.05 * Math.sin(TAU * 118 * t) * (0.6 + 0.4 * slow(t, 0.11, 0));
  }
  for (let at = 0.5; at < LASTS - 1; at += 0.5 + Math.random() * 1.3) ring(data, at, [1300 + Math.random() * 500, 2210], 0.012, 0.09);
  return data;
}

function sweep(data, at, from, to, lasts, loud) {
  const start = Math.round(at * RATE);
  let phase = 0;
  for (let i = 0; i < lasts * RATE; i++) {
    const u = i / (lasts * RATE);
    phase += (TAU * (from + (to - from) * u + 160 * Math.sin(u * 19))) / RATE;
    data[start + i] += Math.sin(phase) * Math.sin(Math.PI * u) ** 2 * loud;
  }
}

function bird() {
  const data = blank(1.6);
  const pitch = 2300 + Math.random() * 900;
  const notes = 2 + Math.floor(Math.random() * 3);
  for (let k = 0; k < notes; k++) sweep(data, 0.05 + k * 0.24, pitch * (1.1 - k * 0.05), pitch * (0.82 + Math.random() * 0.3), 0.13, 0.5);
  return data;
}

function gull() {
  const data = blank(2.2);
  for (let k = 0; k < 3; k++) sweep(data, 0.05 + k * 0.55, 1250 - k * 60, 820 - k * 40, 0.4, 0.35);
  return data;
}

function cricket() {
  const data = blank(1.8);
  for (let k = 0; k < 5; k++) for (let n = 0; n < 3; n++) ring(data, 0.05 + k * 0.32 + n * 0.035, [4300], 0.008, 0.4);
  return data;
}

function room(rate) {
  const sides = [0, 1].map(() => new Float32Array(Math.round(4.2 * rate)));
  for (const data of sides) {
    let low = 0;
    for (let i = 0; i < data.length; i++) {
      const t = i / rate;
      low += (hiss() - low) * (0.6 * Math.exp(-t * 0.9) + 0.06);
      data[i] = low * Math.exp(-t * 1.5) * Math.min(1, t * 60);
    }
  }
  return sides;
}

const MAKERS = { wind, hum, chord, wash, surf, paddle, wheels, drop, knock, rustle, bird, gull, cricket };

function bufferOf(context, sides, rate = RATE) {
  const buffer = context.createBuffer(sides.length, sides[0].length, rate);
  sides.forEach((data, i) => buffer.copyToChannel(data, i));
  return buffer;
}

async function voice(context, base, source) {
  if (source in MAKERS) {
    await rest();
    return bufferOf(context, [leveled(MAKERS[source]())]);
  }
  const path = `${base}/${source}`;
  const reply = await fetch(globalThis.packed?.[path] ?? path);
  if (!reply.ok) throw new Error(`${reply.status} ${source}`);
  return context.decodeAudioData(await reply.arrayBuffer());
}

export async function loadVoices(context, base, plan) {
  const voices = { room: plan.room ? await voice(context, base, plan.room) : bufferOf(context, room(context.sampleRate), context.sampleRate) };
  for (const name of ["air", "deep", "glow", "far", "near"].filter((n) => plan[n])) voices[name] = await voice(context, base, plan[name]);
  const details = [];
  for (const [source, home] of plan.details ?? []) details.push({ home, buffer: await voice(context, base, source) });
  return { voices, details };
}

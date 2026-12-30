import { basisOf, halfWidth } from "./camera.js";

const DEGREE = Math.PI / 180;
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));

export function limitsOf({ distance, turn, tilt, to }) {
  const height = to[2] + Math.sin(tilt * DEGREE) * distance;
  return { left: turn - 75, right: turn + 75, low: Math.min(1, tilt), high: Math.max(60, tilt), slide: distance * 0.45, rise: distance * 0.25, near: distance * 0.4, far: distance * 2, floor: Math.min(0.3, height) };
}

export function viewOf({ at, to, hfov }, overscan, movement) {
  const d = at.map((v, i) => v - to[i]);
  const distance = Math.hypot(...d);
  return { to: [...to], distance, turn: Math.atan2(d[0], -d[1]) / DEGREE, tilt: Math.asin(d[2] / distance) / DEGREE, hfov: (Math.atan(halfWidth(hfov) / overscan) * 360) / Math.PI, amount: movement };
}

export function createView(first, limits) {
  const view = structuredClone(first);

  function camera() {
    const [turn, tilt] = [view.turn * DEGREE, view.tilt * DEGREE];
    const lowest = limits.floor - Math.sin(tilt) * view.distance;
    const to = [view.to[0], view.to[1], Math.max(view.to[2], lowest)];
    const flat = Math.cos(tilt) * view.distance;
    return { at: [to[0] + Math.sin(turn) * flat, to[1] - Math.cos(turn) * flat, to[2] + Math.sin(tilt) * view.distance], to, hfov: view.hfov };
  }

  const right = () => basisOf(camera()).slice(0, 3);
  const aside = () => right().reduce((sum, v, i) => sum + v * (view.to[i] - first.to[i]), 0);
  const risen = () => camera().to[2] - first.to[2];

  function shift(side, rise) {
    const now = aside();
    const by = clamp(now + side, -limits.slide, limits.slide) - now;
    const along = right();
    view.to[0] += along[0] * by;
    view.to[1] += along[1] * by;
    view.to[2] = first.to[2] + clamp(risen() + rise, -limits.rise, limits.rise);
  }

  function rotate(turn, tilt) {
    view.turn = clamp(view.turn + turn, limits.left, limits.right);
    view.tilt = clamp(view.tilt + tilt, limits.low, limits.high);
  }

  const nearer = (factor) => (view.distance = clamp(view.distance * factor, limits.near, limits.far));
  const reset = () => Object.assign(view, structuredClone(first));

  function words() {
    const { at, to, hfov } = camera();
    const say = (v) => v.map((x) => x.toFixed(2)).join(", ");
    return `camera ${say(at)} | looks at ${say(to)} | lens ${hfov.toFixed(1)} | movement ${view.amount.toFixed(2)}`;
  }

  const dials = {
    side: { read: aside, write: (v) => shift(v - aside(), 0), say: (v) => v.toFixed(1), from: -limits.slide, to: limits.slide },
    rise: { read: risen, write: (v) => shift(0, v - risen()), say: (v) => v.toFixed(1), from: -limits.rise, to: limits.rise },
    turn: { read: () => view.turn, write: (v) => (view.turn = v), say: (v) => `${v.toFixed(0)}°`, from: limits.left, to: limits.right },
    tilt: { read: () => view.tilt, write: (v) => (view.tilt = v), say: (v) => `${v.toFixed(0)}°`, from: limits.low, to: limits.high },
    distance: { read: () => view.distance, write: (v) => (view.distance = v), say: (v) => v.toFixed(1), from: limits.near, to: limits.far },
    lens: { read: () => view.hfov, write: (v) => (view.hfov = v), say: (v) => `${v.toFixed(1)}°`, from: 14, to: 75 },
    amount: { read: () => view.amount, write: (v) => (view.amount = v), say: (v) => v.toFixed(2), from: 0, to: 3 },
  };

  return { view, camera, shift, rotate, nearer, reset, words, dials };
}

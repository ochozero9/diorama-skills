import { createPath } from "./path.js";

const TAU = Math.PI * 2;
const NOWHERE = [0, 0, -99];
const DARK = { on: 0, near: 0, at: NOWHERE, color: [0, 0, 0], dir: [0, 0, 0], glowAt: NOWHERE, glow: [0, 0, 0] };
const turned = (turning, time) => turning.map((p) => ({ ...p, spin: (time / p.lap) * TAU }));

function createStillness(turning) {
  const state = (time) => ({ running: false, progress: 0, bodies: [], movers: turned(turning, time), light: DARK, under: [], height: [], tall: 1, wide: 0.5 });
  return { state, passing: 0, path: null };
}

export function createVisitor({ visitor: plan, turning = [] }) {
  if (!plan) return createStillness(turning);
  const path = createPath(plan.path);
  const run = path.length - plan.length;
  const passing = run / plan.speed;
  const cycle = passing + plan.rest;

  function moment(time) {
    const t = time - plan.first;
    const at = t < 0 ? -1 : t % cycle;
    const running = at >= 0 && at < passing;
    return { running, front: plan.length + Math.max(at, 0) * plan.speed, progress: running ? at / passing : 0, edge: running ? Math.min(at, passing - at) : 0 };
  }

  function placed(part, front, time) {
    const middle = front - part.back;
    const reach = part.reach ?? 0.2;
    const [a, b] = [path.at(middle + reach), path.at(middle - reach)];
    const at = a.map((v, i) => (v + b[i]) / 2);
    const rock = part.rock ?? 0;
    const turn = Math.atan2(a[1] - b[1], a[0] - b[0]);
    at[0] -= Math.sin(turn) * (part.side ?? 0);
    at[1] += Math.cos(turn) * (part.side ?? 0);
    at[2] += (part.lift ?? 0) + rock * 0.4 * Math.sin(time * 1.3 + part.back);
    return { part: part.part, at, ends: [a, b], turn, swing: rock * Math.sin(time * 0.9 + part.back), spin: part.roll ? (-middle / part.roll) % TAU : 0 };
  }

  function lamp(front, near) {
    if (!plan.lamp) return { ...DARK, near };
    const at = path.at(front - plan.lamp.back);
    const ahead = path.at(front - plan.lamp.back + 0.4);
    const flat = [ahead[0] - at[0], ahead[1] - at[1]].map((v) => v / 0.4);
    return {
      on: near,
      near,
      at: [at[0], at[1], at[2] + plan.lamp.height],
      color: plan.lamp.color,
      dir: plan.lamp.beam ? [...flat, -0.12] : [0, 0, 0],
      glowAt: [at[0], at[1], at[2] + plan.lamp.height * 0.6],
      glow: plan.lamp.color.map((v) => v * plan.lamp.spill),
    };
  }

  function state(time) {
    const now = moment(time);
    const parts = now.running ? plan.parts.map((p) => placed(p, now.front, time)) : [];
    const bodies = parts.filter((_, i) => plan.parts[i].body);
    return {
      ...now,
      bodies,
      tall: plan.tall,
      movers: [...parts, ...turned(turning, time)],
      light: now.running ? lamp(now.front, Math.min(1, now.edge / 3)) : DARK,
      under: bodies.flatMap((b) => [...b.ends[0].slice(0, 2), ...b.ends[1].slice(0, 2)]).slice(0, 32),
      height: bodies.flatMap((b) => [(b.ends[0][2] + b.ends[1][2]) / 2, plan.tall]).slice(0, 16),
      wide: plan.wide,
    };
  }

  return { state, passing, path };
}

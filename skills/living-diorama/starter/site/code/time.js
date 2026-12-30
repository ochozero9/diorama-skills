const mix = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t);
const wave = (time, period, phase = 0) => 0.5 + 0.5 * Math.sin((time / period + phase) * Math.PI * 2);

export const breathe = (color, time, period, phase, depth) => color.map((v) => v * (1 - depth * wave(time, period, phase)));

export function between(colors, time, dwell) {
  const at = (time / dwell) % colors.length;
  const i = Math.floor(at);
  const f = Math.max(0, (at - i - 0.62) / 0.38);
  return mix(colors[i], colors[(i + 1) % colors.length], f * f * (3 - 2 * f));
}

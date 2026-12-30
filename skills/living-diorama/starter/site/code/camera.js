const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const unit = (v) => v.map((x) => x / Math.hypot(...v));

export function basisOf({ at, to }) {
  const back = unit(at.map((v, i) => v - to[i]));
  const right = unit(cross([0, 0, 1], back));
  return new Float32Array([...right, ...cross(back, right), ...back]);
}

export const halfWidth = (hfov) => Math.tan((hfov * Math.PI) / 360);

export function shiftOf([side, rise], tanX, nearest, aspect) {
  const reach = nearest / (2 * tanX);
  return [side * reach, rise * reach * aspect];
}

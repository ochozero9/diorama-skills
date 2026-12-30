const STEP = 0.02;

function curve([a, b, c, d], f) {
  return a.map((_, i) => 0.5 * (2 * b[i] + (c[i] - a[i]) * f + (2 * a[i] - 5 * b[i] + 4 * c[i] - d[i]) * f * f + (3 * b[i] - a[i] - 3 * c[i] + d[i]) * f ** 3));
}

export function createPath(points) {
  const beyond = (a, b) => a.map((v, i) => 2 * v - b[i]);
  const all = [beyond(points[0], points[1]), ...points, beyond(points.at(-1), points.at(-2))];
  const spots = [];
  for (let i = 0; i < points.length - 1; i++) {
    for (let f = 0; f < 1; f += STEP) spots.push(curve(all.slice(i, i + 4), f));
  }
  spots.push([...points.at(-1)]);
  const far = [0];
  for (let i = 1; i < spots.length; i++) far.push(far[i - 1] + Math.hypot(...spots[i].map((v, k) => v - spots[i - 1][k])));
  const length = far.at(-1);

  function at(distance) {
    const d = Math.min(length, Math.max(0, distance));
    let [low, high] = [0, far.length - 1];
    while (high - low > 1) {
      const mid = (low + high) >> 1;
      if (far[mid] > d) high = mid;
      else low = mid;
    }
    const f = (d - far[low]) / (far[high] - far[low] || 1);
    return spots[low].map((v, k) => v + (spots[high][k] - v) * f);
  }

  const awayFrom = (p) => Math.min(...spots.map((s) => Math.hypot(...s.map((v, k) => v - p[k]))));
  return { at, length, awayFrom };
}

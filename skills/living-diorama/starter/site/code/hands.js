const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const STEPS = { ArrowLeft: [-0.02, 0], ArrowRight: [0.02, 0], ArrowUp: [0, -0.02], ArrowDown: [0, 0.02] };

export function watchHands(canvas, { turn, move, nearer }) {
  const held = new Map();
  const mode = { turning: false };
  const middle = () => [...held.values()].reduce((s, p) => [s[0] + p[0] / held.size, s[1] + p[1] / held.size], [0, 0]);
  const apart = () => {
    const [a, b] = [...held.values()];
    return b ? Math.hypot(a[0] - b[0], a[1] - b[1]) : 0;
  };
  const spot = (e) => {
    const box = canvas.getBoundingClientRect();
    return [(e.clientX - box.left) / box.width, (e.clientY - box.top) / box.height];
  };

  function drag(e) {
    if (!held.has(e.pointerId)) return;
    const [m, gap] = [middle(), apart()];
    held.set(e.pointerId, spot(e));
    const now = middle();
    const other = Boolean(e.shiftKey || e.buttons & 2);
    const act = held.size < 2 && mode.turning !== other ? turn : move;
    act(now[0] - m[0], now[1] - m[1]);
    if (gap && apart()) nearer(gap / apart());
  }

  canvas.addEventListener("pointerdown", (e) => {
    canvas.setPointerCapture(e.pointerId);
    held.set(e.pointerId, spot(e));
  });
  canvas.addEventListener("pointermove", drag);
  for (const end of ["pointerup", "pointercancel"]) canvas.addEventListener(end, (e) => held.delete(e.pointerId));
  canvas.addEventListener("contextmenu", (e) => e.preventDefault());
  canvas.addEventListener("wheel", (e) => (e.preventDefault(), nearer(Math.exp(clamp(e.deltaY, -80, 80) * 0.0015))), { passive: false });
  canvas.addEventListener("keydown", (e) => {
    const step = STEPS[e.key];
    if (!step) return;
    e.preventDefault();
    (mode.turning !== e.shiftKey ? turn : move)(...step);
  });
  return mode;
}

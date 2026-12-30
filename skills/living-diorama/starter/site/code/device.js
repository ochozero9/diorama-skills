const NOTE = "diorama-lost";
const TRIES = 2;
const small = matchMedia("(pointer: coarse)").matches && Math.min(screen.width, screen.height) <= 600;

function losses() {
  try {
    return Number(sessionStorage.getItem(NOTE)) || 0;
  } catch {
    return 0;
  }
}

function note() {
  const count = losses() + 1;
  try {
    sessionStorage.setItem(NOTE, String(count));
  } catch {
    return false;
  }
  return losses() === count && count <= TRIES;
}

export const light = small || losses() > 0;

export function onLoss(canvas, { lost, back }) {
  let again = false;
  let restored = false;
  const retry = () => {
    if (again && restored && !document.hidden) back();
  };
  canvas.addEventListener("webglcontextlost", (e) => {
    e.preventDefault();
    again = note();
    lost();
  });
  canvas.addEventListener("webglcontextrestored", () => {
    restored = true;
    retry();
  });
  document.addEventListener("visibilitychange", retry);
}

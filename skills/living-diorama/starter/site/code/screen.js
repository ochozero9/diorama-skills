const IDLE_MS = 2600;

export function createScreen(button, body = document.body) {
  let resting = 0;
  let asleep = false;

  const full = () => body.classList.contains("full");

  function wake() {
    body.classList.remove("idle");
    clearTimeout(resting);
    if (full()) resting = setTimeout(() => body.classList.add("idle"), IDLE_MS);
  }

  function show(on) {
    if (on === full()) return;
    body.classList.toggle("full", on);
    const label = on ? "Close full screen" : "Full screen";
    button.setAttribute("aria-label", label);
    button.title = label;
    wake();
  }

  function leave() {
    if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
  }

  function open() {
    show(true);
    const asked = document.documentElement.requestFullscreen?.({ navigationUI: "hide" });
    asked?.then(() => full() || leave()).catch(() => {});
  }

  function close() {
    show(false);
    leave();
  }

  function keyed(e) {
    if (e.repeat || document.querySelector("dialog[open]")) return;
    if (e.key === "Escape") close();
    if (e.key === "f" && !e.metaKey && !e.ctrlKey) toggle();
  }

  function pressed() {
    asleep = body.classList.contains("idle");
    wake();
  }

  function clicked(e) {
    if (!asleep || !e.detail) return;
    asleep = false;
    e.stopPropagation();
    e.preventDefault();
  }

  const toggle = () => (full() ? close() : open());
  button.addEventListener("click", toggle);
  document.addEventListener("fullscreenchange", () => document.fullscreenElement || show(false));
  addEventListener("pointerdown", pressed, true);
  addEventListener("click", clicked, true);
  addEventListener("pointermove", (e) => e.pointerType === "touch" || wake());
  addEventListener("keydown", wake);
  addEventListener("keydown", keyed);
}

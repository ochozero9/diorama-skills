import names from "../scenes.js";

export const isLocal = ["localhost", "127.0.0.1"].includes(location.hostname);

const inside = (path) => globalThis.packed?.[path];
export const address = (path, stamp) => inside(path) ?? `${path}?v=${stamp}`;

function opened(data) {
  const [head, body] = data.split(",");
  const bytes = Uint8Array.from(atob(body), (letter) => letter.charCodeAt(0));
  return new Response(bytes, { headers: { "content-type": head.slice(5, -7) } });
}

export async function file(url, kind) {
  const kept = inside(url.split("?")[0]);
  const reply = kept ? opened(kept) : await fetch(url, { cache: "no-cache" });
  if (!reply.ok) throw new Error(`${reply.status} ${url}`);
  return reply[kind]();
}

export async function openScene() {
  const wanted = new URLSearchParams(location.search).get("scene");
  const name = names.includes(wanted) ? wanted : names[0];
  const base = `./${name}`;
  const [{ scene }, hours] = await Promise.all([import(`../${name}/scene.js`), file("./code/hours.json", "json")]);
  return { name, base, scene, hours };
}

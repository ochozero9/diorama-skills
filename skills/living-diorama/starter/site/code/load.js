import { light } from "./device.js";
import { file } from "./scene.js";

async function opened(blob) {
  const url = URL.createObjectURL(blob);
  const img = new Image();
  img.src = url;
  try {
    await img.decode();
    return await createImageBitmap(img, { premultiplyAlpha: "none", colorSpaceConversion: "none" });
  } finally {
    URL.revokeObjectURL(url);
  }
}

export async function loadLive(base, scene) {
  if (!scene.visitor && !scene.turning?.length) return null;
  const [movers, bytes] = await Promise.all([file(`${base}/visitor.json`, "json"), file(`${base}/visitor.bin`, "arrayBuffer")]);
  return { movers, bytes };
}

export async function loadPictures(base, meta, use) {
  const names = Object.keys(meta.plates);
  const front = light && meta.small ? `${base}/small` : base;
  const fetched = (path) => file(`${path}?v=${meta.stamp}`, "blob");
  const waiting = [
    ...names.map((n) => ["plate", n, fetched(`${front}/${n}.webp`)]),
    ["plate", "paint", fetched(`${front}/paint.webp`)],
    ...[...names, "paint"].map((n, i) => ["hidden", i, fetched(`${base}/behind-${n}.webp`)]),
    ["map", "depth", fetched(`${front}/depth.png`)],
    ["map", "depth2", fetched(`${base}/behind-depth.png`)],
  ];
  const all = Promise.all(waiting.map(([, , blob]) => blob));
  all.catch(() => {});
  for (const [kind, name, blob] of waiting) {
    const picture = await opened(await blob);
    use(kind, name, picture);
    picture.close();
  }
}

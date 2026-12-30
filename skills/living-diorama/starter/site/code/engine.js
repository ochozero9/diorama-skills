import { basisOf, halfWidth, shiftOf } from "./camera.js";
import { bind, context, layer, program, release, stack, target, texture } from "./gl.js";
import { createBulbs } from "./bulbs.js";
import { createFleet } from "./movers.js";
import { loadPictures } from "./load.js";
import * as code from "./shaders.js";

function buildPrograms(gl, names, cast) {
  const pairs = {
    compose: [code.FULL, code.compose(names, cast)],
    mover: [code.MOVER, code.MOVER_COLOR],
    shrink: [code.FULL, code.SHRINK],
    tile: [code.FULL, code.TILE],
    reach: [code.FULL, code.REACH],
    blur: [code.FULL, code.BLUR],
    fill: [code.FULL, code.FILL],
    merge: [code.FULL, code.MERGE],
    bulb: [code.BULB, code.BULB_COLOR],
    copy: [code.FULL, code.COPY],
    finish: [code.FULL, code.FINISH],
  };
  return Object.fromEntries(Object.entries(pairs).map(([name, pair]) => [name, program(gl, ...pair)]));
}

async function upload(gl, base, meta) {
  const maps = {};
  let behind = null;
  const uses = {
    plate: (name, data) => (maps[name === "paint" ? name : `p_${name}`] = texture(gl, 0, 0, { data })),
    map: (name, data) => (maps[name] = texture(gl, 0, 0, { data, filter: gl.NEAREST })),
    hidden: (i, data) => {
      behind ??= stack(gl, data, Object.keys(meta.plates).length + 1);
      layer(gl, behind, i, data);
    },
  };
  await loadPictures(base, meta, (kind, name, picture) => uses[kind](name, picture));
  return { ...maps, behind: { layers: behind } };
}

const strongest = (lamps = []) => [...lamps].sort((a, b) => Math.max(...b.c) / (b.at[3] ? 400 : 1) - Math.max(...a.c) / (a.at[3] ? 400 : 1))[0];

export async function createEngine(canvas, { base, scene, meta, live, path, treatment }) {
  const gl = context(canvas);
  if (!gl) return null;
  gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
  const names = Object.keys(meta.plates);
  const maps = await upload(gl, base, meta);
  const cast = strongest(meta.lamps);
  const programs = buildPrograms(gl, names, cast?.g);
  const empty = gl.createVertexArray();
  const bulbs = createBulbs(gl, meta.bulbs, scene.bulbs);
  const eye = meta.camera.at;
  const basis = basisOf(meta.camera);
  const tanX = halfWidth(meta.camera.hfov);
  const fleet = live && createFleet(gl, meta, live, path);
  const home = 1 / (meta.pivot * meta.nearest);
  let rt = {};
  let sway = [0, 0];
  let crop = [0, 0, 1, 1];

  function resize(w, h) {
    canvas.width = w;
    canvas.height = h;
    Object.values(rt).forEach((t) => release(gl, t));
    const [hw, hh] = [Math.ceil(w / 2), Math.ceil(h / 2)];
    rt = {
      scene: target(gl, w, h, { depth: true }),
      small: target(gl, hw, hh, { mips: true }),
      tiles: target(gl, Math.ceil(hw / 8), Math.ceil(hh / 8)),
      reach: target(gl, Math.ceil(hw / 8), Math.ceil(hh / 8)),
      blurred: target(gl, hw, hh, { pair: true }),
      filled: target(gl, hw, hh, { pair: true }),
      merged: target(gl, w, h),
      haze: target(gl, Math.ceil(w / 4), Math.ceil(h / 4), { mips: true }),
    };
    const shape = w / h;
    const wide = Math.min(1, shape / meta.aspect);
    const tall = Math.min(1, meta.aspect / shape);
    const inner = 1 / meta.overscan;
    const edge = (1 - inner) / 2;
    crop = [edge + (1 - wide) * inner * (scene.keep ?? 0.5), edge + (1 - tall) * inner * 0.6, wide * inner, tall * inner];
  }

  function use(prog, fbo, w, h) {
    gl.bindFramebuffer(gl.FRAMEBUFFER, fbo);
    gl.viewport(0, 0, w, h);
    gl.useProgram(prog.p);
    return prog.at;
  }

  function lens(at) {
    gl.uniformMatrix3fv(at.basis, false, basis);
    gl.uniform3fv(at.eye, eye);
    gl.uniform4fv(at.crop, crop);
    gl.uniform2fv(at.sway, sway);
    gl.uniform1f(at.aspect, meta.aspect);
    gl.uniform1f(at.tanX, tanX);
    gl.uniform1f(at.nearest, meta.nearest);
    gl.uniform1f(at.home, home);
  }

  function full() {
    gl.bindVertexArray(empty);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }

  function drawVisitor(at, visitor) {
    gl.uniform1f(at.bodyOn, visitor?.light.near ?? 0);
    if (!visitor?.running) return;
    const { light, under, height, wide } = visitor;
    gl.uniform4fv(at.castFrom, cast?.at ?? [0, 0, 1, 0]);
    gl.uniform3fv(at.lampAt, light.at);
    gl.uniform3fv(at.lampDir, light.dir);
    gl.uniform3fv(at.lampColor, light.color);
    gl.uniform1f(at.lampOn, light.on);
    gl.uniform3fv(at.glowAt, light.glowAt);
    gl.uniform3fv(at.glowColor, light.glow);
    gl.uniform1i(at.unders, under.length / 4);
    gl.uniform1f(at.wide, wide);
    if (!under.length) return;
    gl.uniform4fv(at.under, under);
    gl.uniform2fv(at.height, height);
  }

  function drawPlate(f) {
    const at = use(programs.compose, rt.scene.draw, rt.scene.w, rt.scene.h);
    gl.enable(gl.DEPTH_TEST);
    gl.depthFunc(gl.ALWAYS);
    lens(at);
    bind(gl, programs.compose, maps);
    names.forEach((n) => gl.uniform3fv(at[`k_${n}`], (f.plates[n] ?? [1, 1, 1]).map((v) => v * meta.plates[n])));
    gl.uniform1f(at.gammaOut, meta.gamma);
    drawVisitor(at, f.visitor);
    full();
  }

  function drawMovers(f) {
    const at = use(programs.mover, rt.scene.draw, rt.scene.w, rt.scene.h);
    gl.depthFunc(gl.LESS);
    lens(at);
    fleet?.draw(at, f);
    gl.disable(gl.DEPTH_TEST);
    gl.bindFramebuffer(gl.READ_FRAMEBUFFER, rt.scene.draw);
    gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, rt.scene.fbo);
    gl.blitFramebuffer(0, 0, rt.scene.w, rt.scene.h, 0, 0, rt.scene.w, rt.scene.h, gl.COLOR_BUFFER_BIT, gl.NEAREST);
  }

  function drawFocus(f) {
    const power = (treatment.lens.strength * rt.scene.w) / 2;
    const limit = (treatment.lens.limit * rt.scene.w) / 2;
    const passes = [["shrink", rt.small, { scene: rt.scene.tex }], ["tile", rt.tiles, { small: rt.small.tex }], ["reach", rt.reach, { tiles: rt.tiles.tex }], ["blur", rt.blurred, { small: rt.small.tex, reach: rt.reach.tex }], ["fill", rt.filled, { first: rt.blurred.tex, second: rt.blurred.second, reach: rt.reach.tex }], ["merge", rt.merged, { scene: rt.scene.tex, base: rt.filled.tex, front: rt.filled.second }]];
    for (const [name, out, inputs] of passes) {
      const at = use(programs[name], out.fbo, out.w, out.h);
      bind(gl, programs[name], inputs);
      gl.uniform1f(at.focus ?? null, f.focus);
      gl.uniform1f(at.power ?? null, power);
      gl.uniform1f(at.limit ?? null, limit);
      gl.uniform1f(at.calm ?? null, treatment.lens.calm);
      full();
      if (name === "shrink") {
        gl.bindTexture(gl.TEXTURE_2D, out.tex);
        gl.generateMipmap(gl.TEXTURE_2D);
      }
    }
    return { power, limit };
  }

  function drawBulbs(f, { power, limit }) {
    const at = use(programs.bulb, rt.merged.fbo, rt.merged.w, rt.merged.h);
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE);
    lens(at);
    bind(gl, programs.bulb, { scene: rt.scene.tex });
    gl.uniform2f(at.size, rt.merged.w, rt.merged.h);
    gl.uniform1f(at.focus, f.focus);
    gl.uniform1f(at.power, power);
    gl.uniform1f(at.limit, limit);
    gl.uniform1f(at.time, f.time);
    gl.uniform1f(at.still, f.still);
    gl.uniform1f(at.calm, treatment.lens.calm);
    gl.bindVertexArray(bulbs.vao);
    gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, bulbs.count);
    gl.disable(gl.BLEND);
  }

  function drawPrint(f) {
    use(programs.copy, rt.haze.fbo, rt.haze.w, rt.haze.h);
    bind(gl, programs.copy, { scene: rt.merged.tex });
    full();
    gl.bindTexture(gl.TEXTURE_2D, rt.haze.tex);
    gl.generateMipmap(gl.TEXTURE_2D);
    const at = use(programs.finish, null, canvas.width, canvas.height);
    const { print, edge } = treatment;
    bind(gl, programs.finish, { scene: rt.merged.tex, haze: rt.haze.tex });
    gl.uniform2f(at.size, canvas.width, canvas.height);
    gl.uniform2f(at.edge, edge.round, edge.soft);
    const numbers = { time: f.time, reveal: f.reveal, window: f.window, dense: print.haze, tint: print.color, drift: print.drift, glow: print.glow, exposure: print.exposure, contrast: print.contrast, grain: print.grain };
    for (const [name, value] of Object.entries(numbers)) gl.uniform1f(at[name], value);
    gl.uniform3fv(at.deep, print.deep);
    gl.uniform3fv(at.mist, print.mist);
    gl.uniform3fv(at.warmth, print.warmth);
    full();
  }

  function render(f) {
    sway = shiftOf(f.sway, tanX, meta.nearest, meta.aspect);
    drawPlate(f);
    drawMovers(f);
    drawBulbs(f, drawFocus(f));
    drawPrint(f);
  }

  function project([x, y, z]) {
    const v = [x - eye[0], y - eye[1], z - eye[2]];
    const dot = (k) => v[0] * basis[k] + v[1] * basis[k + 1] + v[2] * basis[k + 2];
    const far = -dot(6);
    const d = 1 / (far * meta.nearest);
    return { x: (dot(0) / (far * tanX)) * 0.5 + 0.5 + sway[0] * (d - home), y: 0.5 - (dot(3) / (far * tanX)) * meta.aspect * 0.5 + sway[1] * (d - home), d };
  }

  function depthAt(u, v) {
    const [x, y] = toPlate(u, v);
    let d = home;
    for (let i = 0; i < 4; i++) d = depthNear(x - sway[0] * (d - home), y - sway[1] * (d - home));
    return d;
  }

  function depthNear(x, y) {
    const { w, h, v: map } = meta.focusMap;
    const [cx, cy] = [Math.round(x * (w - 1)), Math.round(y * (h - 1))];
    const near = [];
    for (let oy = -1; oy <= 1; oy++) {
      for (let ox = -1; ox <= 1; ox++) near.push(map[Math.min(h - 1, Math.max(0, cy + oy)) * w + Math.min(w - 1, Math.max(0, cx + ox))]);
    }
    return near.sort((a, b) => a - b)[6];
  }

  const across = (x) => (x - crop[0]) / crop[2];
  const down = (y) => (y - crop[1]) / crop[3];
  const toPlate = (u, v) => [crop[0] + u * crop[2], crop[1] + v * crop[3]];
  return { meta, render, resize, project, depthAt, toPlate, across, down, gl };
}
